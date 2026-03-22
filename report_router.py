import re
import pdfplumber
from pathlib import Path
from models import ReportMeta

SSE_PATTERN = re.compile(r"^(?P<stock_code>\d{6})_(?P<report_date>\d{8}|\d{4}-\d{2}-\d{2})_[^.]+\.pdf$")

# 更宽松兼容：全角/半角冒号、可无冒号、季度/季报/一季度、年报/年度报告、摘要可带空格
SZSE_PATTERN = re.compile(
    r"^(?P<stock_abbr>.+?)(?:[:：])?(?P<year>\d{4})年?\s*(?P<period>第一季度|一季度|一季(?:度|报)|半年度|半年(?:度|报)|第三季度|三季度|三季(?:度|报)|年度|年(?:度|报))\s*(?P<report_type>报告(?:（?更新后）?|（?修订版）?|(?:摘\s*要))?)\.pdf$"
)

def normalize_szse_period(year: str, period: str) -> str:
    if "第一" in period or "一" in period: return f"{year}Q1"
    if "半" in period: return f"{year}H1"
    if "第三" in period or "三" in period: return f"{year}Q3"
    return f"{year}FY"

def normalize_sse_period(file_path: str, report_date: str) -> str:
    base_year = report_date[:4]
    try:
        with pdfplumber.open(file_path) as pdf:
            first_page_text = pdf.pages[0].extract_text() or ""
            clean_text = first_page_text.replace(" ", "").replace("\n", "")
            m = re.search(r"(?P<year>\d{4})年(?:度|第?[一二三四1234]季)(?:报告|度报告|报)", clean_text)
            if m:
                actual_year = m.group("year")
            else:
                month = report_date[4:6] if len(report_date) == 8 else report_date[5:7]
                actual_year = str(int(base_year) - 1) if month in ["01", "02", "03", "04"] else base_year
            if "第一季度" in clean_text or "一季报" in clean_text: return f"{actual_year}Q1"
            if "半年度" in clean_text or "半年报" in clean_text: return f"{actual_year}H1"
            if "第三季度" in clean_text or "三季报" in clean_text: return f"{actual_year}Q3"
            if "年度报告" in clean_text or "年报" in clean_text: return f"{actual_year}FY"
    except Exception as e:
        print(f"[Warn] 无法读取 {file_path} 封面: {e}")
    return f"{base_year}UNK"

def parse_report_filename(file_path: str) -> ReportMeta:
    file_name = Path(file_path).name
    m = SSE_PATTERN.match(file_name)
    if m:
        gd = m.groupdict()
        raw_date = gd["report_date"].replace("-", "")
        return ReportMeta(file_path=file_path, file_name=file_name, exchange="SSE", stock_code=gd["stock_code"], report_date=raw_date, report_period=normalize_sse_period(file_path, raw_date), report_type="报告", is_summary=False)

    m = SZSE_PATTERN.match(file_name)
    if m:
        gd = m.groupdict()
        clean_report_type = (gd.get("report_type") or "报告").replace(" ", "")
        is_summary = "摘要" in clean_report_type
        return ReportMeta(file_path=file_path, file_name=file_name, exchange="SZSE", stock_abbr=(gd["stock_abbr"] or "").strip(), report_period=normalize_szse_period(gd["year"], gd["period"]), report_type=clean_report_type, is_summary=is_summary)

    raise ValueError(f"无法识别文件命名规则: {file_name}")
