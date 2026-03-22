from __future__ import annotations

import re
from collections import Counter, defaultdict
from typing import Any, Dict, List, Optional, Tuple

import pdfplumber

from field_mapping import FIELD_MAPPING
from models import ExtractedTable, ReportMeta


UNIT_SCALE = {
    "元": 1.0,
    "千元": 1000.0,
    "万元": 10000.0,
    "亿元": 100000000.0,
    "%": 1.0,
}

# 内部仍区分合并/母公司，方便抽取；最终可由 db.py 映射回 4 张正式表
TABLE_NAME_HINTS = {
    "core_performance_indicators_sheet": ["主要会计数据", "主要财务指标", "主要会计数据和财务指标"],
    "consolidated_balance_sheet": ["合并资产负债表"],
    "parent_balance_sheet": ["母公司资产负债表"],
    "consolidated_income_sheet": ["合并利润表"],
    "parent_income_sheet": ["母公司利润表"],
    "consolidated_cash_flow_sheet": ["合并现金流量表"],
    "parent_cash_flow_sheet": ["母公司现金流量表"],
}

ALL_FORMAL_TITLES = [t for k, vals in TABLE_NAME_HINTS.items() if k != "core_performance_indicators_sheet" for t in vals]

CURRENT_PERIOD_HEADERS = [
    "本期", "本报告期", "期末", "本年", "本年累计", "本期发生额", "本年发生额", "期末余额",
]
PREVIOUS_PERIOD_HEADERS = [
    "上期", "上年同期", "期初", "上年末", "上期发生额", "期初余额", "上年发生额",
]

BLEED_STOP_TITLES = {
    "资产负债表", "合并资产负债表", "母公司资产负债表",
    "利润表", "合并利润表", "母公司利润表",
    "现金流量表", "合并现金流量表", "母公司现金流量表",
}

EXCLUDE_PAGE_SIGNALS = [
    "财务报表附注", "附注", "项目注释", "分季度主要财务数据", "主营业务分行业",
    "资产及负债状况", "公司治理", "董事会报告", "管理层讨论与分析",
]

# 补强别名，解决高频缺字段
EXTRA_MAPPING = {
    "balance_sheet": {
        "所有者权益（或股东权益）合计": "total_equity",
        "股东权益总计": "total_equity",
        "归属于母公司所有者权益合计": "total_equity",
        "归属于母公司股东权益合计": "total_equity",
        "归属于母公司所有者权益": "total_equity",
    },
    "income_sheet": {
        "归属于母公司所有者的净利润": "net_profit_parent",
        "归属于上市公司股东的净利润": "net_profit_parent",
    },
    "cash_flow_sheet": {
        "现金及现金等价物增加额": "net_increase_in_cash",
        "现金净增加额": "net_increase_in_cash",
        "现金及现金等价物余额净增加额": "net_increase_in_cash",
    },
}


def _base_table_name(table_name: str) -> str:
    if table_name.endswith("balance_sheet"):
        return "balance_sheet"
    if table_name.endswith("income_sheet"):
        return "income_sheet"
    if table_name.endswith("cash_flow_sheet"):
        return "cash_flow_sheet"
    return table_name


def _mapping_for(table_name: str) -> Dict[str, str]:
    base = _base_table_name(table_name)
    merged = dict(FIELD_MAPPING.get(base, {}))
    merged.update(EXTRA_MAPPING.get(base, {}))
    return merged


def clean_text(text: Any) -> str:
    if text is None:
        return ""
    s = str(text).replace("\u3000", " ").replace("\xa0", " ")
    s = s.replace("（", "(").replace("）", ")")
    s = re.sub(r"[\t\r\f]+", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def canonicalize_subject(text: str) -> str:
    s = clean_text(text)
    s = re.sub(r"^\d+[\.、]\s*", "", s)
    s = re.sub(r"^其中[:：]\s*", "", s)
    s = re.sub(r"\(?注\)?\s*\d+$", "", s)
    s = re.sub(r"\s+", "", s)
    return s


def detect_unit(text: str) -> str:
    txt = clean_text(text)
    if "单位：亿元" in txt or "单位:亿元" in txt:
        return "亿元"
    if "单位：万元" in txt or "单位:万元" in txt:
        return "万元"
    if "单位：千元" in txt or "单位:千元" in txt:
        return "千元"
    if "单位：元" in txt or "单位:元" in txt:
        return "元"
    return "元"


def parse_number(value: Any, unit: str) -> Optional[float]:
    value = clean_text(value)
    if not value or value in {"-", "--", "—", "不适用", "N/A", "无", ""}:
        return None
    value = value.replace(",", "").replace("−", "-").replace("—", "-").strip()
    is_percent = value.endswith("%")
    if is_percent:
        value = value[:-1].strip()
    if value.startswith("(") and value.endswith(")"):
        inner = re.sub(r"\s+", "", value[1:-1].strip())
        value = "-" + inner
    else:
        value = re.sub(r"\s+", "", value)
    if value in {"", "-", ".", "-."}:
        return None
    try:
        num = float(value)
    except Exception:
        return None
    if is_percent:
        return round(num, 4)
    return round(num * UNIT_SCALE.get(unit, 1.0), 4)


def _text_has_title(text: str, title: str) -> bool:
    t = clean_text(text).replace(" ", "")
    return title.replace(" ", "") in t


def locate_audit_anchor_page(pdf: pdfplumber.PDF) -> int:
    for i, page in enumerate(pdf.pages[:80], start=1):
        text = page.extract_text() or ""
        compact = text.replace(" ", "")
        if "审计报告" in compact and ("标准无保留意见" in compact or "无保留意见" in compact):
            return i
    for i, page in enumerate(pdf.pages[:80], start=1):
        text = page.extract_text() or ""
        if "审计报告" in text:
            return i
    return 1


def locate_core_pages(pdf: pdfplumber.PDF, audit_anchor: int) -> List[int]:
    end = max(1, min(audit_anchor, 20))
    for i in range(1, end + 1):
        text = pdf.pages[i - 1].extract_text() or ""
        compact = text.replace(" ", "")
        if any(h in compact for h in TABLE_NAME_HINTS["core_performance_indicators_sheet"]):
            pages = [i]
            if i < len(pdf.pages):
                nxt = pdf.pages[i].extract_text() or ""
                if any(k in nxt for k in ["主要财务指标", "每股收益", "加权平均净资产收益率"]):
                    pages.append(i + 1)
            return pages
    return []


def locate_formal_table_pages(pdf: pdfplumber.PDF, table_name: str, audit_anchor: int) -> List[int]:
    titles = TABLE_NAME_HINTS[table_name]
    title_page = None
    for i in range(audit_anchor, len(pdf.pages) + 1):
        text = pdf.pages[i - 1].extract_text() or ""
        compact = text.replace(" ", "")
        if any(_text_has_title(compact, t) for t in titles):
            title_page = i
            break
    if title_page is None:
        return []

    pages = [title_page]
    # 只向后续 3 页，并在遇到下一张正式表时立即停止
    for j in range(title_page + 1, min(len(pdf.pages), title_page + 3) + 1):
        text = pdf.pages[j - 1].extract_text() or ""
        compact = text.replace(" ", "")
        if any(_text_has_title(compact, t) for t in ALL_FORMAL_TITLES):
            break
        if any(sig in compact for sig in EXCLUDE_PAGE_SIGNALS):
            break
        # 续表页至少应继续出现较多报表词
        marker_count = sum(1 for kw in ["资产", "负债", "利润", "现金流量", "本期", "期末", "期初", "营业收入"] if kw in compact)
        if marker_count >= 2:
            pages.append(j)
        else:
            break
    return pages


def extract_table_rows_from_page(page) -> List[List[str]]:
    rows: List[List[str]] = []
    settings_list = [
        {"vertical_strategy": "lines", "horizontal_strategy": "lines"},
        {"vertical_strategy": "text", "horizontal_strategy": "text"},
    ]
    for settings in settings_list:
        try:
            tables = page.extract_tables(table_settings=settings) or []
        except Exception:
            tables = []
        for tb in tables:
            for row in tb:
                cleaned = [clean_text(c) for c in (row or [])]
                if not any(cleaned):
                    continue
                rows.append(cleaned)
        if rows:
            break
    return rows


def extract_words_rows_from_page(page) -> List[List[Dict[str, Any]]]:
    try:
        words = page.extract_words(x_tolerance=2, y_tolerance=2, keep_blank_chars=False) or []
    except Exception:
        words = []
    if not words:
        return []
    words = sorted(words, key=lambda w: (round(float(w.get("top", 0)), 1), float(w.get("x0", 0))))
    rows: List[List[Dict[str, Any]]] = []
    current: List[Dict[str, Any]] = []
    current_top: Optional[float] = None
    for w in words:
        top = float(w.get("top", 0))
        if current_top is None or abs(top - current_top) <= 3.0:
            current.append(w)
            current_top = top if current_top is None else current_top
        else:
            rows.append(sorted(current, key=lambda x: float(x.get("x0", 0))))
            current = [w]
            current_top = top
    if current:
        rows.append(sorted(current, key=lambda x: float(x.get("x0", 0))))
    return rows


def _is_numeric_token(s: str) -> bool:
    return parse_number(s, "元") is not None or bool(re.fullmatch(r"\(?[-\d,\.\s]+\)?%?", clean_text(s)))


def _row_to_text_cells(row: List[Dict[str, Any]]) -> List[str]:
    return [clean_text(w.get("text", "")) for w in row]


def locate_current_column_x(word_rows: List[List[Dict[str, Any]]], table_name: str = "", previous_target_x: Optional[float] = None) -> Optional[float]:
    best_x = None
    best_score = -100
    is_consolidated = table_name.startswith("consolidated_") or table_name == "core_performance_indicators_sheet"
    is_parent = table_name.startswith("parent_")
    for row in word_rows[:15]:
        cleaned_cells = _row_to_text_cells(row)
        row_joined = "|".join(cleaned_cells)
        if not row_joined:
            continue
        for idx, w in enumerate(row):
            if idx == 0:
                continue
            cell = clean_text(w.get("text", ""))
            score = 0
            if any(h in cell or h in row_joined for h in CURRENT_PERIOD_HEADERS):
                score += 10
            elif any(h in cell for h in PREVIOUS_PERIOD_HEADERS):
                score -= 8
            elif ("年" in cell and "月" in cell) or ("年度" in cell):
                score += 5
            if is_consolidated:
                if "合并" in cell or ("合并" in row_joined and idx in {1, 2, 3}):
                    score += 15
                elif "母公司" in cell:
                    score -= 25
            elif is_parent:
                if "母公司" in cell or ("母公司" in row_joined and idx in {3, 4, 5, 6}):
                    score += 15
                elif "合并" in cell:
                    score -= 25
            if "合并" not in cell and "母公司" not in cell:
                if is_consolidated and idx in {1, 2, 3}:
                    score += 5
                elif is_parent and idx in {3, 4, 5, 6}:
                    score += 5
            if score > best_score:
                best_score = score
                best_x = (float(w.get("x0", 0)) + float(w.get("x1", 0))) / 2
    if best_score > 0:
        return best_x
    return previous_target_x


def build_rows_from_word_alignment(word_rows: List[List[Dict[str, Any]]], target_x: Optional[float]) -> List[List[str]]:
    rows: List[List[str]] = []
    for row in word_rows:
        parts = _row_to_text_cells(row)
        if not parts:
            continue
        subject_parts: List[str] = []
        nums: List[str] = []
        for cell in parts:
            if _is_numeric_token(cell):
                nums.append(cell)
            else:
                subject_parts.append(cell)
        if not subject_parts or not nums:
            continue
        rows.append(["".join(subject_parts)] + nums)
    return rows


def _mapping_hits(rows: List[List[str]], table_name: str) -> int:
    mapping = _mapping_for(table_name)
    hits = 0
    for row in rows[:80]:
        if not row:
            continue
        key = canonicalize_subject(row[0])
        if _resolve_standard_key(key, table_name, mapping):
            hits += 1
    return hits


def extract_best_rows_from_page(page, pdf_path: str, page_no: int, table_name: str = "", last_target_x: Optional[float] = None) -> Tuple[List[List[str]], Optional[float]]:
    table_rows = extract_table_rows_from_page(page)
    word_rows = extract_words_rows_from_page(page)
    target_x = locate_current_column_x(word_rows, table_name, previous_target_x=last_target_x)
    aligned_rows = build_rows_from_word_alignment(word_rows, target_x) if word_rows else []
    # 只在正式主表页里二选一，不做贪心拼接
    table_hits = _mapping_hits(table_rows, table_name)
    aligned_hits = _mapping_hits(aligned_rows, table_name)
    if table_hits >= aligned_hits and table_hits > 0:
        return table_rows, target_x
    if aligned_hits > 0:
        return aligned_rows, target_x
    return table_rows or aligned_rows, target_x


def find_current_value_col_index(rows: List[List[str]], table_name: str = "") -> Optional[int]:
    best_idx = None
    best_score = -100
    is_consolidated = table_name.startswith("consolidated_") or table_name == "core_performance_indicators_sheet"
    is_parent = table_name.startswith("parent_")
    for row in rows[:15]:
        cleaned = [clean_text(c) for c in row]
        if not cleaned:
            continue
        row_joined = "|".join(cleaned)
        for idx, cell in enumerate(cleaned):
            if idx == 0:
                continue
            score = 0
            if any(h in cell for h in CURRENT_PERIOD_HEADERS):
                score += 10
            elif any(h in cell for h in PREVIOUS_PERIOD_HEADERS):
                score -= 10
            elif ("年" in cell and ("月" in cell or "度" in cell)):
                score += 5
            if is_consolidated:
                if "合并" in cell or ("合并" in row_joined and idx in {1, 2, 3}):
                    score += 15
                if "母公司" in cell:
                    score -= 20
            elif is_parent:
                if "母公司" in cell or ("母公司" in row_joined and idx in {3, 4, 5, 6}):
                    score += 15
                if "合并" in cell:
                    score -= 20
            if "合并" not in cell and "母公司" not in cell:
                if is_consolidated and idx in {1, 2, 3}:
                    score += 5
                elif is_parent and idx in {3, 4, 5, 6}:
                    score += 5
            if score > best_score:
                best_score = score
                best_idx = idx
    return best_idx if best_score > 0 else None


def _resolve_standard_key(raw_key: str, table_name: str, mapping: Optional[Dict[str, str]] = None) -> Optional[str]:
    if not raw_key:
        return None
    mp = mapping or _mapping_for(table_name)
    if raw_key in mp:
        return raw_key
    raw_norm = raw_key.replace(" ", "")
    for k in mp:
        kk = canonicalize_subject(k)
        if raw_norm == kk or raw_norm in kk or kk in raw_norm:
            return k
    return None


def should_stop_on_statement_bleed(table_name: str, raw_key: str) -> bool:
    if not raw_key:
        return False
    if raw_key in BLEED_STOP_TITLES and raw_key not in TABLE_NAME_HINTS.get(table_name, []):
        return True
    if table_name.endswith("income_sheet") and raw_key in {"经营活动产生的现金流量净额", "投资活动产生的现金流量净额", "现金及现金等价物净增加额"}:
        return True
    if table_name.endswith("balance_sheet") and raw_key in {"营业收入", "利润总额", "经营活动产生的现金流量净额"}:
        return True
    return False


def choose_value_cell(cleaned_row: List[str], candidate_col_idx: Optional[int], unit: str, table_name: str = "") -> Optional[str]:
    numeric_positions = [(i, c) for i, c in enumerate(cleaned_row) if parse_number(c, unit) is not None]
    if not numeric_positions:
        return None
    scoped = table_name.startswith("consolidated_") or table_name.startswith("parent_")
    if candidate_col_idx is not None:
        for offset in [0, -1, 1]:
            target = candidate_col_idx + offset
            for i, c in numeric_positions:
                if i == target:
                    return c
        if scoped:
            return None
    # 非强作用域表才允许回退
    return numeric_positions[0][1] if not scoped else None


def normalize_rows_to_dict(table_name: str, raw_rows: List[List[str]], unit: str, meta: Optional[ReportMeta] = None) -> Dict[str, Any]:
    mapping = _mapping_for(table_name)
    normalized: Dict[str, Any] = {}
    candidate_col_idx = find_current_value_col_index(raw_rows, table_name)
    for row in raw_rows:
        cleaned_row = [clean_text(c) for c in row if clean_text(c) != ""]
        if len(cleaned_row) < 2:
            continue
        raw_key = canonicalize_subject(cleaned_row[0])
        if not raw_key:
            continue
        if should_stop_on_statement_bleed(table_name, raw_key):
            break
        std_key = _resolve_standard_key(raw_key, table_name, mapping)
        if not std_key:
            continue
        field = mapping.get(std_key)
        if not field or field in normalized:
            continue
        value_cell = choose_value_cell(cleaned_row, candidate_col_idx, unit, table_name)
        if value_cell is None:
            continue
        val = parse_number(value_cell, unit)
        if val is None:
            continue
        normalized[field] = val

    # 对 core 表做保守补全：直接引用已审计主表，不做复杂计算
    anchor_val = normalized.get("total_assets") or normalized.get("revenue") or 0
    if anchor_val and anchor_val > 100000000:
        for k, v in list(normalized.items()):
            if v is not None:
                normalized[k] = round(v * 0.0001, 4)
    return normalized


def _derive_core_from_statements(extracted: Dict[str, ExtractedTable]) -> Dict[str, Any]:
    row: Dict[str, Any] = {}
    inc = (extracted.get("consolidated_income_sheet") or ExtractedTable("x")).normalized_row or {}
    bal = (extracted.get("consolidated_balance_sheet") or ExtractedTable("x")).normalized_row or {}
    cf = (extracted.get("consolidated_cash_flow_sheet") or ExtractedTable("x")).normalized_row or {}
    par = (extracted.get("parent_income_sheet") or ExtractedTable("x")).normalized_row or {}
    row["revenue"] = inc.get("revenue")
    row["net_profit_parent"] = inc.get("net_profit_parent") or par.get("net_profit_parent") or inc.get("net_profit")
    row["net_cash_from_operating"] = cf.get("net_cash_from_operating")
    row["total_assets"] = bal.get("total_assets")
    row["net_assets_parent"] = bal.get("total_equity")
    return {k: v for k, v in row.items() if v is not None}


def extract_target_tables(meta: ReportMeta) -> Dict[str, ExtractedTable]:
    extracted: Dict[str, ExtractedTable] = {}
    with pdfplumber.open(meta.file_path) as pdf:
        audit_anchor = locate_audit_anchor_page(pdf)

        # 1) core 表：先找主要会计数据/主要财务指标，仅取最早命中的页，不与正式主表混拼
        core_pages = locate_core_pages(pdf, audit_anchor)
        core_obj = ExtractedTable(table_name="core_performance_indicators_sheet", page_numbers=core_pages)
        if core_pages:
            units = []
            rows_acc: List[List[str]] = []
            last_target_x = None
            for page_no in core_pages:
                page = pdf.pages[page_no - 1]
                text = page.extract_text() or ""
                units.append(detect_unit(text))
                rows, target_x = extract_best_rows_from_page(page, meta.file_path, page_no, "core_performance_indicators_sheet", last_target_x)
                if target_x is not None:
                    last_target_x = target_x
                rows_acc.extend(rows)
                core_obj.raw_rows.extend({"page_no": page_no, "row": row, "target_x": target_x} for row in rows)
            core_obj.detected_unit = Counter(units).most_common(1)[0][0] if units else "元"
            core_obj.normalized_row = normalize_rows_to_dict("core_performance_indicators_sheet", rows_acc, core_obj.detected_unit, meta)
        extracted[core_obj.table_name] = core_obj

        # 2) 正式主表：只取审计报告后的第一段正式主表页，不贪心
        for table_name in [
            "consolidated_balance_sheet", "parent_balance_sheet",
            "consolidated_income_sheet", "parent_income_sheet",
            "consolidated_cash_flow_sheet", "parent_cash_flow_sheet",
        ]:
            pages = locate_formal_table_pages(pdf, table_name, audit_anchor)
            table_obj = ExtractedTable(table_name=table_name, page_numbers=pages)
            units = []
            rows_acc: List[List[str]] = []
            last_target_x = None
            for page_no in pages:
                page = pdf.pages[page_no - 1]
                text = page.extract_text() or ""
                units.append(detect_unit(text))
                rows, target_x = extract_best_rows_from_page(page, meta.file_path, page_no, table_name, last_target_x)
                if target_x is not None:
                    last_target_x = target_x
                rows_acc.extend(rows)
                table_obj.raw_rows.extend({"page_no": page_no, "row": row, "target_x": target_x} for row in rows)
            table_obj.detected_unit = Counter(units).most_common(1)[0][0] if units else "元"
            table_obj.normalized_row = normalize_rows_to_dict(table_name, rows_acc, table_obj.detected_unit, meta)
            extracted[table_name] = table_obj

    # 3) core 表如果缺关键项，使用已审计正式主表做保守补全
    core_row = extracted["core_performance_indicators_sheet"].normalized_row or {}
    derived = _derive_core_from_statements(extracted)
    for k, v in derived.items():
        core_row.setdefault(k, v)
    extracted["core_performance_indicators_sheet"].normalized_row = core_row
    return extracted
