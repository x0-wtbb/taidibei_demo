from dataclasses import dataclass, field
from typing import Dict, List, Optional


@dataclass
class ReportMeta:
    file_path: str
    file_name: str
    exchange: str
    stock_code: Optional[str] = None
    stock_abbr: Optional[str] = None
    company_name: Optional[str] = None
    report_period: Optional[str] = None
    report_date: Optional[str] = None
    report_type: Optional[str] = None
    is_summary: bool = False


@dataclass
class ExtractedTable:
    table_name: str
    page_numbers: List[int] = field(default_factory=list)
    raw_rows: List[Dict] = field(default_factory=list)
    normalized_row: Dict = field(default_factory=dict)
    detected_unit: str = "万元"


@dataclass
class ValidationResult:
    passed: bool
    errors: List[str] = field(default_factory=list)