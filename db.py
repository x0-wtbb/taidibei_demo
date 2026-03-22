import pymysql
from typing import Dict, Any

from config import MYSQL_CONFIG, UNIFIED_UNIT
from models import ReportMeta

TRACKING_DEFAULTS = {
    "statement_scope": "consolidated",
    "is_audited": 0,
    "audit_opinion": None,
    "fill_strategy": "direct_disclosure",
    "source_page": None,
    "source_label": None,
    "source_table_title": None,
}

ALLOWED_FIELDS = {
    "core_performance_indicators_sheet": {
        "statement_scope", "is_audited", "audit_opinion", "fill_strategy", "source_page", "source_label", "source_table_title",
        "revenue", "net_profit_parent", "net_profit_deducted", "net_cash_from_operating", "basic_eps", "diluted_eps",
        "weighted_roe", "total_assets", "net_assets_parent", "debt_ratio", "gross_margin", "net_margin",
    },
    "balance_sheet": {
        "statement_scope", "is_audited", "audit_opinion", "fill_strategy", "source_page", "source_label", "source_table_title",
        "cash_and_equivalents", "trading_fin_assets", "notes_receivable", "accounts_receivable", "prepayments",
        "other_receivables", "inventory", "total_current_assets", "long_term_equity_investment", "fixed_assets",
        "construction_in_progress", "intangible_assets", "goodwill", "total_non_current_assets", "total_assets",
        "short_term_borrowings", "notes_payable", "accounts_payable", "contract_liabilities", "payroll_payable",
        "tax_payable", "other_payables", "total_current_liabilities", "long_term_borrowings", "bonds_payable",
        "deferred_tax_liabilities", "total_non_current_liabilities", "total_liabilities", "paid_in_capital",
        "capital_reserve", "surplus_reserve", "retained_earnings", "total_equity",
    },
    "income_sheet": {
        "statement_scope", "is_audited", "audit_opinion", "fill_strategy", "source_page", "source_label", "source_table_title",
        "revenue", "operating_cost", "tax_and_surcharge", "selling_expense", "admin_expense", "rd_expense",
        "finance_expense", "other_income", "investment_income", "fair_value_change_income", "credit_impairment_loss",
        "asset_impairment_loss", "operating_profit", "non_operating_income", "non_operating_expense", "total_profit",
        "income_tax_expense", "net_profit", "net_profit_parent", "minority_profit_loss", "basic_eps", "diluted_eps",
    },
    "cash_flow_sheet": {
        "statement_scope", "is_audited", "audit_opinion", "fill_strategy", "source_page", "source_label", "source_table_title",
        "cash_received_from_sales", "tax_refund_received", "other_cash_received_operating", "operating_cash_inflow",
        "cash_paid_for_goods_services", "cash_paid_to_employees", "taxes_paid", "other_cash_paid_operating",
        "operating_cash_outflow", "net_cash_from_operating", "cash_received_from_investment_recovery",
        "cash_received_from_investment_income", "investing_cash_inflow", "cash_paid_for_long_term_assets",
        "cash_paid_for_investments", "investing_cash_outflow", "net_cash_from_investing", "cash_received_from_investors",
        "cash_received_from_borrowings", "financing_cash_inflow", "cash_paid_for_debt_repayment",
        "cash_paid_for_dividend_or_interest", "financing_cash_outflow", "net_cash_from_financing", "net_increase_in_cash",
        "beginning_cash_balance", "ending_cash_balance",
    },
}


def get_conn():
    return pymysql.connect(
        host=MYSQL_CONFIG["host"],
        port=MYSQL_CONFIG["port"],
        user=MYSQL_CONFIG["user"],
        password=MYSQL_CONFIG["password"],
        database=MYSQL_CONFIG["database"],
        charset=MYSQL_CONFIG["charset"],
        autocommit=False,
        cursorclass=pymysql.cursors.DictCursor,
    )


def _normalize_table_name(table_name: str) -> str:
    legacy_map = {
        "consolidated_balance_sheet": "balance_sheet",
        "parent_balance_sheet": "balance_sheet",
        "consolidated_income_sheet": "income_sheet",
        "parent_income_sheet": "income_sheet",
        "consolidated_cash_flow_sheet": "cash_flow_sheet",
        "parent_cash_flow_sheet": "cash_flow_sheet",
    }
    return legacy_map.get(table_name, table_name)


def _infer_scope(table_name: str, row: Dict[str, Any]) -> str:
    if row.get("statement_scope"):
        return str(row["statement_scope"])
    if table_name.startswith("parent_"):
        return "parent"
    if table_name.startswith("consolidated_"):
        return "consolidated"
    return "consolidated"


def _safe_row_for_table(table_name: str, row: Dict[str, Any]) -> Dict[str, Any]:
    logical_table = _normalize_table_name(table_name)
    allowed = ALLOWED_FIELDS[logical_table]
    scope = _infer_scope(table_name, row)
    payload = {k: v for k, v in row.items() if k in allowed}
    payload.setdefault("statement_scope", scope)
    for k, v in TRACKING_DEFAULTS.items():
        payload.setdefault(k, v if k != "statement_scope" else scope)
    return logical_table, payload


def upsert_table(cursor, table_name: str, meta: ReportMeta, row: Dict[str, Any], is_valid: int = 1):
    logical_table, clean_row = _safe_row_for_table(table_name, row)
    base = {
        "stock_code": meta.stock_code,
        "stock_abbr": meta.stock_abbr,
        "company_name": meta.company_name,
        "exchange": meta.exchange,
        "report_period": meta.report_period,
        "report_date": meta.report_date,
        "report_type": meta.report_type,
        "currency_unit": UNIFIED_UNIT,
        "is_valid": is_valid,
    }
    payload = {**base, **clean_row}
    columns = list(payload.keys())
    placeholders = ", ".join(["%s"] * len(columns))
    pk_fields = {"stock_code", "report_period", "report_type", "exchange", "statement_scope"}
    updates = ", ".join([f"{col}=VALUES({col})" for col in columns if col not in pk_fields])
    sql = f"""
    INSERT INTO {logical_table} ({", ".join(columns)})
    VALUES ({placeholders})
    ON DUPLICATE KEY UPDATE {updates}
    """
    cursor.execute(sql, [payload[col] for col in columns])


def insert_parse_log(cursor, meta: ReportMeta, status: str, message: str):
    sql = """
    INSERT INTO report_parse_log
    (file_name, file_path, exchange, stock_code, stock_abbr, company_name, report_period, report_type, parse_status, parse_message)
    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
    """
    cursor.execute(
        sql,
        (
            meta.file_name,
            meta.file_path,
            meta.exchange,
            meta.stock_code,
            meta.stock_abbr,
            meta.company_name,
            meta.report_period,
            meta.report_type,
            status,
            message,
        ),
    )


def insert_validation_logs(cursor, meta: ReportMeta, result_map: dict, extracted: dict):
    for table_name, result in result_map.items():
        if table_name == "final":
            continue
        logical_table = _normalize_table_name(table_name)
        scope = None
        if table_name in extracted and getattr(extracted[table_name], "normalized_row", None):
            scope = _infer_scope(table_name, extracted[table_name].normalized_row)
        messages = result.errors or ["PASS"]
        passed = 0 if result.errors else 1
        for msg in messages:
            cursor.execute(
                """
                INSERT INTO report_validation_result
                (stock_code, stock_abbr, report_period, report_type, table_name, statement_scope, is_passed, error_message)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    meta.stock_code,
                    meta.stock_abbr,
                    meta.report_period,
                    meta.report_type,
                    logical_table,
                    scope,
                    passed,
                    msg,
                ),
            )


def save_report(meta: ReportMeta, extracted: dict, validation_map: dict):
    conn = get_conn()
    try:
        final_valid = 1 if validation_map["final"].passed else 0
        with conn.cursor() as cursor:
            for table_name, table_obj in extracted.items():
                upsert_table(cursor, table_name, meta, table_obj.normalized_row, is_valid=final_valid)
            if final_valid == 1:
                insert_parse_log(cursor, meta, "SUCCESS", "解析并入库成功")
            else:
                insert_parse_log(cursor, meta, "WARNING", "解析完成，但校验未通过，已作为脏数据入库并标记 is_valid=0")
            insert_validation_logs(cursor, meta, validation_map, extracted)
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
