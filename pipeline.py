import argparse
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import pdfplumber

from company_resolver import enrich_meta_with_company
from config import DATA_DIR
from db import save_report
from models import ReportMeta
from pdf_parser import extract_target_tables
from report_router import parse_report_filename
from validator import validate_all


SSE_DIR = DATA_DIR / "reports" / "sse"
SZSE_DIR = DATA_DIR / "reports" / "szse"

SHORT_CIRCUIT_SKIP_KEYWORDS = [
    "摘要",
    "英文",
    "english",
    "取消",
    "提示性公告",
]

SOFT_NEGATIVE_KEYWORDS = [
    "修订说明",
    "更正公告",
    "补充公告",
    "提示公告",
    "公告",
]

POSITIVE_REVISION_KEYWORDS = [
    "修订版",
    "更新后",
    "修订后",
    "更正版",
]

SUMMARY_TEXT_KEYWORDS = [
    "年度报告摘要",
    "半年度报告摘要",
    "季度报告摘要",
    "摘要",
]

MAIN_TABLE_KEYWORDS = [
    "合并资产负债表",
    "合并利润表",
    "合并现金流量表",
]

GENERIC_REPORT_KEYWORDS = [
    "年度报告",
    "半年度报告",
    "第一季度报告",
    "第三季度报告",
    "一季报",
    "三季报",
    "年报",
    "半年报",
]


@dataclass
class CandidateFile:
    path: Path
    meta: ReportMeta
    size_bytes: int = 0
    page_count: int = 0
    preview_text: str = ""
    score: int = 0
    hard_skip: bool = False
    skip_reason: str = ""
    signals: List[str] = field(default_factory=list)

    @property
    def size_mb(self) -> float:
        return round(self.size_bytes / (1024 * 1024), 3) if self.size_bytes else 0.0

    @property
    def group_key(self) -> Tuple[str, str, str]:
        code_or_name = self.meta.stock_code or self.meta.stock_abbr or self.path.stem
        period = self.meta.report_period or self.meta.report_date or "UNK"
        exch = self.meta.exchange or "UNK"
        return exch, code_or_name, period


def normalize_text(text: str) -> str:
    return (text or "").replace(" ", "").replace("\u3000", "").replace("\n", "")


def contains_any(text: str, keywords: List[str]) -> bool:
    return any(k in text for k in keywords)


def validate_meta_for_processing(meta: ReportMeta):
    missing = []
    if not meta.stock_code:
        missing.append("stock_code")
    if not meta.stock_abbr:
        missing.append("stock_abbr")
    if not meta.report_period:
        missing.append("report_period")
    if not meta.report_type:
        missing.append("report_type")
    if not meta.exchange:
        missing.append("exchange")
    if missing:
        raise ValueError(f"元数据缺失: {', '.join(missing)}")


def inspect_pdf_quick(pdf_path: Path, max_preview_pages: int = 5) -> Tuple[int, str]:
    page_count = 0
    texts: List[str] = []
    with pdfplumber.open(str(pdf_path)) as pdf:
        page_count = len(pdf.pages)
        for page in pdf.pages[:max_preview_pages]:
            try:
                texts.append(page.extract_text() or "")
            except Exception:
                continue
    return page_count, normalize_text("\n".join(texts))


def classify_candidate(pdf_path: Path, meta: ReportMeta) -> CandidateFile:
    cand = CandidateFile(path=pdf_path, meta=meta)
    cand.size_bytes = pdf_path.stat().st_size if pdf_path.exists() else 0

    file_name = pdf_path.name
    lower_name = file_name.lower()

    has_positive_revision_name = contains_any(file_name, POSITIVE_REVISION_KEYWORDS)

    # 短路：明显不应进入主财报解析链路的文件
    if any(k in lower_name for k in ["english"]):
        cand.hard_skip = True
        cand.skip_reason = "文件名命中 English"
        cand.score = -9999
        cand.signals.append("英文版")
        return cand

    if any(k in file_name for k in ["英文", "取消", "提示性公告"]):
        cand.hard_skip = True
        cand.skip_reason = "文件名命中强负向关键词"
        cand.score = -9999
        cand.signals.append("文件名强负向")
        return cand

    if meta.is_summary or ("摘要" in file_name and not has_positive_revision_name):
        cand.hard_skip = True
        cand.skip_reason = "文件名/元数据表明为摘要"
        cand.score = -9999
        cand.signals.append("摘要")
        return cand

    # 快速读取页数与前几页文本
    try:
        cand.page_count, cand.preview_text = inspect_pdf_quick(pdf_path)
    except Exception as e:
        cand.page_count = 0
        cand.preview_text = ""
        cand.signals.append(f"预读失败:{e}")

    text = cand.preview_text

    # 文本级短路
    if contains_any(text, ["年度报告摘要", "半年度报告摘要", "季度报告摘要"]):
        cand.hard_skip = True
        cand.skip_reason = "前几页命中摘要文本"
        cand.score = -9999
        cand.signals.append("正文含摘要")
        return cand

    score = 0

    # 正向：修订版应优先于旧版正文
    if has_positive_revision_name or contains_any(text, POSITIVE_REVISION_KEYWORDS):
        score += 150
        cand.signals.append("修订版/更新后")

    # 负向：修订说明/补充公告等说明类文件，不是主正文
    if contains_any(file_name, SOFT_NEGATIVE_KEYWORDS) or contains_any(text, SOFT_NEGATIVE_KEYWORDS):
        score -= 180
        cand.signals.append("公告/修订说明类")

    # 主表标题是最强正向信号
    main_table_hits = 0
    for kw in MAIN_TABLE_KEYWORDS:
        if kw in text:
            main_table_hits += 1
            score += 90
            cand.signals.append(kw)

    # 一般财报标题
    for kw in GENERIC_REPORT_KEYWORDS:
        if kw in text:
            score += 18
            cand.signals.append(kw)
            break

    # 页数：正式年报/半年报通常页数远高于摘要/公告
    if cand.page_count >= 120:
        score += 70
        cand.signals.append("页数>=120")
    elif cand.page_count >= 80:
        score += 50
        cand.signals.append("页数>=80")
    elif cand.page_count >= 40:
        score += 25
        cand.signals.append("页数>=40")
    elif cand.page_count < 15:
        score -= 160
        cand.signals.append("页数<15")
    elif cand.page_count < 30:
        score -= 80
        cand.signals.append("页数<30")

    # 体积：摘要/公告通常更小
    if cand.size_mb >= 8:
        score += 35
        cand.signals.append("体积>=8MB")
    elif cand.size_mb >= 3:
        score += 20
        cand.signals.append("体积>=3MB")
    elif cand.size_mb < 0.5:
        score -= 60
        cand.signals.append("体积<0.5MB")
    elif cand.size_mb < 1.0:
        score -= 25
        cand.signals.append("体积<1MB")

    # 兜底：如果一个文件既没有主表标题，页数又很短，基本不是主财报正文
    if main_table_hits == 0 and cand.page_count < 30:
        score -= 120
        cand.signals.append("无主表且页数短")

    cand.score = score
    return cand


def select_primary_candidates(candidates: List[CandidateFile]) -> Dict[Tuple[str, str, str], CandidateFile]:
    grouped: Dict[Tuple[str, str, str], List[CandidateFile]] = {}
    for cand in candidates:
        grouped.setdefault(cand.group_key, []).append(cand)

    winners: Dict[Tuple[str, str, str], CandidateFile] = {}
    for key, group in grouped.items():
        valid = [c for c in group if not c.hard_skip]
        if not valid:
            continue
        valid.sort(
            key=lambda c: (
                c.score,
                c.page_count,
                c.size_bytes,
                1 if contains_any(c.path.name, POSITIVE_REVISION_KEYWORDS) else 0,
            ),
            reverse=True,
        )
        winners[key] = valid[0]
    return winners


def process_one_meta(meta: ReportMeta):
    validate_meta_for_processing(meta)

    extracted = extract_target_tables(meta)
    validation_map = validate_all(extracted)
    final_result = validation_map.get("final")

    if final_result is not None and not final_result.passed:
        print(f"[WARN] {meta.file_name} 校验失败，将作为脏数据入库: {' | '.join(final_result.errors)}")

    save_report(meta, extracted, validation_map)
    return meta


def discover_candidates(directory: Path, exchange_name: str, verbose: bool = False) -> Tuple[List[CandidateFile], int]:
    pdf_files = sorted(directory.glob("*.pdf"))
    candidates: List[CandidateFile] = []
    fail_count = 0

    for pdf in pdf_files:
        try:
            meta = parse_report_filename(str(pdf))
            meta = enrich_meta_with_company(meta)
            cand = classify_candidate(pdf, meta)
            candidates.append(cand)

            if verbose:
                print(
                    f"[SCAN] {pdf.name} -> group={cand.group_key} score={cand.score} "
                    f"pages={cand.page_count} size={cand.size_mb}MB signals={','.join(cand.signals) or '-'}"
                )
        except Exception as e:
            print(f"[FAIL] {pdf.name}: {e}")
            fail_count += 1
    return candidates, fail_count


def process_dir(directory: Path, exchange_name: str, verbose: bool = False):
    if not directory.exists():
        print(f"[INFO] {exchange_name} 目录不存在，跳过: {directory}")
        return

    pdf_files = sorted(directory.glob("*.pdf"))
    if not pdf_files:
        print(f"[INFO] {exchange_name} 目录没有 PDF 文件: {directory}")
        return

    print(f"[INFO] 开始处理 {exchange_name} 财报目录: {directory}")
    print(f"[INFO] 共发现 {len(pdf_files)} 个 PDF 文件")

    candidates, fail_count = discover_candidates(directory, exchange_name, verbose=verbose)
    winners = select_primary_candidates(candidates)

    success_count = 0
    skip_count = 0
    routed_groups = len({c.group_key for c in candidates})

    for cand in candidates:
        winner = winners.get(cand.group_key)

        if cand.hard_skip:
            print(f"[SKIP] {cand.path.name}: {cand.skip_reason}")
            skip_count += 1
            continue

        if winner is None:
            print(f"[SKIP] {cand.path.name}: 该组未选出主文件")
            skip_count += 1
            continue

        if cand.path != winner.path:
            print(
                f"[SKIP] {cand.path.name}: 同组主文件为 {winner.path.name} "
                f"(group={cand.group_key}, score={cand.score}<{winner.score})"
            )
            skip_count += 1
            continue

        try:
            meta = process_one_meta(cand.meta)
            print(f"[OK] {meta.file_name} -> {meta.stock_code} {meta.stock_abbr} {meta.report_period}")
            success_count += 1
        except Exception as e:
            print(f"[FAIL] {cand.path.name}: {e}")
            fail_count += 1

    print(
        f"[INFO] {exchange_name} 处理完成: 分组 {routed_groups} 组，"
        f"成功 {success_count} 份，跳过 {skip_count} 份，失败 {fail_count} 份"
    )


def process_single_pdf(pdf_path: str, verbose: bool = False):
    path = Path(pdf_path)
    if not path.exists():
        raise FileNotFoundError(f"文件不存在: {pdf_path}")

    meta = parse_report_filename(str(path))
    meta = enrich_meta_with_company(meta)
    cand = classify_candidate(path, meta)

    if verbose:
        print(
            f"[SCAN] {path.name} -> group={cand.group_key} score={cand.score} pages={cand.page_count} "
            f"size={cand.size_mb}MB signals={','.join(cand.signals) or '-'}"
        )

    if cand.hard_skip:
        print(f"[SKIP] {path.name}: {cand.skip_reason}")
        return

    meta = process_one_meta(meta)
    print(f"[OK] {meta.file_name} -> {meta.stock_code} {meta.stock_abbr} {meta.report_period}")


def main():
    parser = argparse.ArgumentParser(description="财报解析主流程（含主文件分流）")
    parser.add_argument("--pdf", type=str, help="仅处理单个 PDF 文件")
    parser.add_argument("--exchange", choices=["SSE", "SZSE"], help="仅处理单个交易所目录")
    parser.add_argument("--verbose", action="store_true", help="打印分流打分明细")
    args = parser.parse_args()

    if args.pdf:
        process_single_pdf(args.pdf, verbose=args.verbose)
        return

    if args.exchange in (None, "SSE"):
        print("=" * 60)
        print("开始处理上交所（SSE）财报")
        print("=" * 60)
        process_dir(SSE_DIR, "SSE", verbose=args.verbose)

    if args.exchange is None:
        print("\n" + "=" * 60)

    if args.exchange in (None, "SZSE"):
        print("开始处理深交所（SZSE）财报")
        print("=" * 60)
        process_dir(SZSE_DIR, "SZSE", verbose=args.verbose)

    print("\n全部处理完成。")


if __name__ == "__main__":
    main()
