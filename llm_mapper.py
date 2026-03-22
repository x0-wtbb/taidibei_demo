import json
from pathlib import Path
from typing import Dict, List, Optional

from config import LLM_CONFIG, TABLE_FIELD_CANDIDATES
from llm_client import LLMClient, LLMClientError


CACHE_FILE = Path(LLM_CONFIG["cache_path"])


FIELD_DESCRIPTIONS = {
    "revenue": "营业收入或营业总收入",
    "net_profit_parent": "归属于母公司或上市公司股东的净利润",
    "net_profit_deducted": "扣非后归母净利润",
    "net_cash_from_operating": "经营活动产生的现金流量净额",
    "basic_eps": "基本每股收益",
    "diluted_eps": "稀释每股收益",
    "weighted_roe": "加权平均净资产收益率",
    "total_assets": "资产总计或总资产",
    "net_assets_parent": "归属于母公司或上市公司股东的净资产/所有者权益",
    "debt_ratio": "资产负债率",
    "gross_margin": "毛利率",
    "net_margin": "净利率",
    "operating_cost": "营业成本",
    "tax_and_surcharge": "税金及附加",
    "selling_expense": "销售费用",
    "admin_expense": "管理费用/一般及行政费用",
    "rd_expense": "研发费用/研发开支",
    "finance_expense": "财务费用",
    "other_income": "其他收益",
    "investment_income": "投资收益",
    "fair_value_change_income": "公允价值变动收益",
    "credit_impairment_loss": "信用减值损失",
    "asset_impairment_loss": "资产减值损失",
    "operating_profit": "营业利润",
    "non_operating_income": "营业外收入",
    "non_operating_expense": "营业外支出",
    "total_profit": "利润总额",
    "income_tax_expense": "所得税费用",
    "net_profit": "净利润",
    "minority_profit_loss": "少数股东损益",
    "cash_and_equivalents": "货币资金",
    "trading_fin_assets": "交易性金融资产",
    "notes_receivable": "应收票据",
    "accounts_receivable": "应收账款",
    "prepayments": "预付款项",
    "other_receivables": "其他应收款",
    "inventory": "存货",
    "total_current_assets": "流动资产合计",
    "long_term_equity_investment": "长期股权投资",
    "fixed_assets": "固定资产",
    "construction_in_progress": "在建工程",
    "intangible_assets": "无形资产",
    "goodwill": "商誉",
    "total_non_current_assets": "非流动资产合计",
    "short_term_borrowings": "短期借款",
    "notes_payable": "应付票据",
    "accounts_payable": "应付账款",
    "contract_liabilities": "合同负债",
    "payroll_payable": "应付职工薪酬",
    "tax_payable": "应交税费",
    "other_payables": "其他应付款",
    "total_current_liabilities": "流动负债合计",
    "long_term_borrowings": "长期借款",
    "bonds_payable": "应付债券",
    "deferred_tax_liabilities": "递延所得税负债",
    "total_non_current_liabilities": "非流动负债合计",
    "total_liabilities": "负债合计",
    "paid_in_capital": "实收资本/股本",
    "capital_reserve": "资本公积",
    "surplus_reserve": "盈余公积",
    "retained_earnings": "未分配利润",
    "total_equity": "所有者权益合计/股东权益合计",
    "cash_received_from_sales": "销售商品、提供劳务收到的现金",
    "tax_refund_received": "收到的税费返还",
    "other_cash_received_operating": "收到其他与经营活动有关的现金",
    "operating_cash_inflow": "经营活动现金流入小计",
    "cash_paid_for_goods_services": "购买商品、接受劳务支付的现金",
    "cash_paid_to_employees": "支付给职工以及为职工支付的现金",
    "taxes_paid": "支付的各项税费",
    "other_cash_paid_operating": "支付其他与经营活动有关的现金",
    "operating_cash_outflow": "经营活动现金流出小计",
    "cash_received_from_investment_recovery": "收回投资收到的现金",
    "cash_received_from_investment_income": "取得投资收益收到的现金",
    "investing_cash_inflow": "投资活动现金流入小计",
    "cash_paid_for_long_term_assets": "购建固定资产、无形资产和其他长期资产支付的现金",
    "cash_paid_for_investments": "投资支付的现金",
    "investing_cash_outflow": "投资活动现金流出小计",
    "net_cash_from_investing": "投资活动产生的现金流量净额",
    "cash_received_from_investors": "吸收投资收到的现金",
    "cash_received_from_borrowings": "取得借款收到的现金",
    "financing_cash_inflow": "筹资活动现金流入小计",
    "cash_paid_for_debt_repayment": "偿还债务支付的现金",
    "cash_paid_for_dividend_or_interest": "分配股利、利润或偿付利息支付的现金",
    "financing_cash_outflow": "筹资活动现金流出小计",
    "net_cash_from_financing": "筹资活动产生的现金流量净额",
    "net_increase_in_cash": "现金及现金等价物净增加额",
    "beginning_cash_balance": "期初现金及现金等价物余额",
    "ending_cash_balance": "期末现金及现金等价物余额",
}


def _load_cache() -> Dict[str, dict]:
    if not CACHE_FILE.exists():
        return {}
    try:
        return json.loads(CACHE_FILE.read_text(encoding="utf-8"))
    except Exception:
        return {}


def _save_cache(cache: Dict[str, dict]) -> None:
    CACHE_FILE.write_text(json.dumps(cache, ensure_ascii=False, indent=2), encoding="utf-8")


def _cache_key(item: dict) -> str:
    neighbors = "|".join(item.get("neighbors", [])[:4])
    return "::".join([
        item.get("table_name", ""),
        item.get("statement_type", ""),
        item.get("raw_name", ""),
        neighbors,
    ])


def _build_candidate_desc(candidates: List[str]) -> List[dict]:
    return [{"field": c, "description": FIELD_DESCRIPTIONS.get(c, c)} for c in candidates]


def build_messages(item: dict, candidates: List[str]) -> List[dict]:
    user_payload = {
        "task": "将未命中的财报科目映射到标准字段，只能从candidate_fields中选择，不允许发明新字段。",
        "raw_item": item.get("raw_name", ""),
        "raw_value": item.get("raw_value"),
        "company": item.get("company"),
        "report_type": item.get("report_type"),
        "statement_type": item.get("statement_type"),
        "table_name": item.get("table_name"),
        "neighbors": item.get("neighbors", []),
        "candidate_fields": _build_candidate_desc(candidates),
        "output_schema": {
            "raw_item": "string",
            "mapped_field": "string|null",
            "confidence": "0~1 float",
            "reason": "string",
            "needs_review": "bool"
        },
        "rules": [
            "若无法确定，请返回 mapped_field=null。",
            "confidence 反映你对语义映射的把握，不是数值准确性。",
            "若原始科目更像附注披露或说明性文字，而不是主表标准字段，请返回 mapped_field=null。",
            "必须严格输出 JSON 对象。"
        ]
    }
    return [
        {
            "role": "system",
            "content": "你是上市公司财报字段标准化映射助手。你只能在候选字段集合中做选择，并返回 JSON。",
        },
        {
            "role": "user",
            "content": json.dumps(user_payload, ensure_ascii=False),
        },
    ]


def normalize_llm_result(item: dict, result: dict, candidates: List[str]) -> dict:
    mapped_field = result.get("mapped_field")
    confidence = result.get("confidence", 0.0)
    try:
        confidence = float(confidence)
    except Exception:
        confidence = 0.0

    if mapped_field not in candidates:
        mapped_field = None
        confidence = 0.0

    needs_review = bool(result.get("needs_review", False))
    if confidence < LLM_CONFIG["min_confidence_review"]:
        mapped_field = None
        needs_review = True
    elif confidence < LLM_CONFIG["min_confidence_auto_accept"]:
        needs_review = True

    return {
        "raw_name": item.get("raw_name"),
        "mapped_field": mapped_field,
        "confidence": round(confidence, 4),
        "needs_review": needs_review,
        "reason": result.get("reason", ""),
        "source": "llm" if mapped_field else "llm_unresolved",
    }


def map_one_item(item: dict, client: Optional[LLMClient] = None) -> dict:
    table_name = item.get("table_name")
    candidates = TABLE_FIELD_CANDIDATES.get(table_name, [])
    if not candidates:
        return {
            "raw_name": item.get("raw_name"),
            "mapped_field": None,
            "confidence": 0.0,
            "needs_review": True,
            "reason": f"No candidate fields configured for table_name={table_name}",
            "source": "llm_unresolved",
        }

    cache = _load_cache()
    key = _cache_key(item)
    if key in cache:
        cached = dict(cache[key])
        cached["source"] = "llm_cache"
        return cached

    client = client or LLMClient()
    if not client.enabled:
        return {
            "raw_name": item.get("raw_name"),
            "mapped_field": None,
            "confidence": 0.0,
            "needs_review": True,
            "reason": "LLM disabled or missing API key",
            "source": "llm_skipped",
        }

    try:
        raw_result = client.chat_json(build_messages(item, candidates))
    except LLMClientError as exc:
        return {
            "raw_name": item.get("raw_name"),
            "mapped_field": None,
            "confidence": 0.0,
            "needs_review": True,
            "reason": str(exc),
            "source": "llm_error",
        }

    normalized = normalize_llm_result(item, raw_result, candidates)
    if normalized["mapped_field"]:
        cache[key] = normalized
        _save_cache(cache)
    return normalized


def map_unresolved_items(unmapped_items: List[dict]) -> List[dict]:
    client = LLMClient()
    return [map_one_item(item, client=client) for item in unmapped_items]
