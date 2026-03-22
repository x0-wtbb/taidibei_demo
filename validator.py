from typing import Dict, Iterable, List, Optional, Tuple

from models import ValidationResult

TABLE_ALIASES = {
    "balance_sheet": "consolidated_balance_sheet",
    "income_sheet": "consolidated_income_sheet",
    "cash_flow_sheet": "consolidated_cash_flow_sheet",
}

BALANCE_TABLES = {"consolidated_balance_sheet", "parent_balance_sheet", "balance_sheet"}
INCOME_TABLES = {"consolidated_income_sheet", "parent_income_sheet", "income_sheet"}
CASHFLOW_TABLES = {"consolidated_cash_flow_sheet", "parent_cash_flow_sheet", "cash_flow_sheet"}

SOFT_PREFIXES = ("提示:", "作用域提示:")
COMMON_SCALE_FACTORS = [0.0001, 0.001, 0.01, 0.1, 10, 100, 1000, 10000, 100000000]


def _norm_name(name: str) -> str:
    return TABLE_ALIASES.get(name, name)



def _get_row(extracted: dict, names: Iterable[str]) -> dict:
    for name in names:
        obj = extracted.get(name)
        if obj and getattr(obj, "normalized_row", None):
            return obj.normalized_row or {}
    return {}



def _close(a: Optional[float], b: Optional[float], rel_tol: float = 0.03, abs_tol: float = 1.0) -> bool:
    if a is None or b is None:
        return False
    if abs(a - b) <= abs_tol:
        return True
    base = max(abs(a), abs(b), 1.0)
    return abs(a - b) / base <= rel_tol



def _dedupe(items: List[str]) -> List[str]:
    seen = set()
    out = []
    for item in items:
        if item not in seen:
            seen.add(item)
            out.append(item)
    return out



def _is_soft(msg: str) -> bool:
    return msg.startswith(SOFT_PREFIXES)



def _best_scale_factor(a: Optional[float], b: Optional[float], rel_tol: float = 0.08) -> Optional[float]:
    if a in (None, 0) or b in (None, 0):
        return None
    for factor in COMMON_SCALE_FACTORS:
        if _close(a * factor, b, rel_tol=rel_tol, abs_tol=max(1.0, abs(b) * 0.001)):
            return factor
    return None



def _compare_with_scale_hint(left: Optional[float], right: Optional[float], label: str) -> Optional[str]:
    if left is None or right is None:
        return None
    if _close(left, right, rel_tol=0.08, abs_tol=5.0):
        return None
    factor = _best_scale_factor(left, right, rel_tol=0.08)
    if factor is not None:
        return f"提示: {label} 可能存在单位口径差异（疑似相差 {factor:g} 倍）"
    return f"提示: {label} 不一致，可能由单位、累计/单季度口径差异导致"



def validate_balance_row(row: dict) -> ValidationResult:
    errors = []
    ta = row.get("total_assets")
    tl = row.get("total_liabilities")
    te = row.get("total_equity")
    if ta is None:
        errors.append("缺少 total_assets")
    if tl is None:
        errors.append("缺少 total_liabilities")
    if te is None:
        errors.append("缺少 total_equity")
    if ta is not None and tl is not None and te is not None and not _close(ta, tl + te, rel_tol=0.03, abs_tol=2.0):
        errors.append(
            f"资产负债表勾稽失败: total_assets({ta}) != total_liabilities({tl}) + total_equity({te})"
        )
    return ValidationResult(passed=not errors, errors=_dedupe(errors))



def validate_income_row(row: dict) -> ValidationResult:
    errors = []
    rev = row.get("revenue")
    np = row.get("net_profit")
    tprofit = row.get("total_profit")
    tax = row.get("income_tax_expense")
    if rev is None:
        errors.append("缺少 revenue")
    if np is None:
        errors.append("缺少 net_profit")
    if tprofit is not None and tax is not None and np is not None and not _close(np, tprofit - tax, rel_tol=0.08, abs_tol=5.0):
        errors.append(
            f"利润表勾稽失败: net_profit({np}) != total_profit({tprofit}) - income_tax_expense({tax})"
        )
    return ValidationResult(passed=not errors, errors=_dedupe(errors))



def validate_cashflow_row(row: dict) -> ValidationResult:
    errors = []
    ncfo = row.get("net_cash_from_operating")
    ncfi = row.get("net_cash_from_investing")
    ncff = row.get("net_cash_from_financing")
    net = row.get("net_increase_in_cash")
    begin = row.get("beginning_cash_balance")
    end = row.get("ending_cash_balance")
    fx = row.get("effect_of_exchange_rate_changes")

    if net is None:
        errors.append("缺少 net_increase_in_cash")

    if begin is not None and end is not None and net is not None:
        target = net + (fx or 0)
        if not _close(end - begin, target, rel_tol=0.08, abs_tol=5.0):
            if fx is None:
                errors.append(
                    f"提示: 现金流量表期初期末与净增加额不一致，可能缺少汇率变动影响字段 ({end}-{begin}!={net})"
                )
            else:
                errors.append(
                    f"现金流量表勾稽失败: ending_cash_balance({end}) - beginning_cash_balance({begin}) != net_increase_in_cash({net}) + effect_of_exchange_rate_changes({fx})"
                )

    if None not in (ncfo, ncfi, ncff, net):
        total = ncfo + ncfi + ncff + (fx or 0)
        if not _close(total, net, rel_tol=0.10, abs_tol=8.0):
            if fx is None:
                errors.append(
                    f"提示: 现金流三大活动与净增加额不一致，可能缺少汇率变动/其他调整项 ({ncfo}+{ncfi}+{ncff}!={net})"
                )
            else:
                errors.append(
                    f"现金流三大活动勾稽失败: operating+investing+financing+fx != net_increase_in_cash ({ncfo}+{ncfi}+{ncff}+{fx}!={net})"
                )

    return ValidationResult(passed=not any(not _is_soft(e) for e in errors), errors=_dedupe(errors))



def validate_core_row(row: dict) -> ValidationResult:
    errors = []
    if row.get("revenue") is None:
        errors.append("缺少 revenue")
    if row.get("net_profit_parent") is None:
        errors.append("缺少 net_profit_parent")
    return ValidationResult(passed=not errors, errors=_dedupe(errors))



def validate_cross_tables(extracted: dict) -> ValidationResult:
    messages: List[str] = []
    core = _get_row(extracted, ["core_performance_indicators_sheet"])
    cons_bs = _get_row(extracted, ["consolidated_balance_sheet", "balance_sheet"])
    cons_is = _get_row(extracted, ["consolidated_income_sheet", "income_sheet"])
    cons_cf = _get_row(extracted, ["consolidated_cash_flow_sheet", "cash_flow_sheet"])
    parent_bs = _get_row(extracted, ["parent_balance_sheet"])
    parent_is = _get_row(extracted, ["parent_income_sheet"])
    parent_cf = _get_row(extracted, ["parent_cash_flow_sheet"])

    hint = _compare_with_scale_hint(core.get("revenue") if core else None, cons_is.get("revenue") if cons_is else None,
                                    "core.revenue 与 consolidated_income.revenue")
    if hint:
        messages.append(hint)

    hint = _compare_with_scale_hint(core.get("total_assets") if core else None, cons_bs.get("total_assets") if cons_bs else None,
                                    "core.total_assets 与 consolidated_balance.total_assets")
    if hint:
        messages.append(hint)

    hint = _compare_with_scale_hint(
        core.get("net_cash_from_operating") if core else None,
        cons_cf.get("net_cash_from_operating") if cons_cf else None,
        "core.net_cash_from_operating 与 consolidated_cash_flow.net_cash_from_operating",
    )
    if hint:
        messages.append(hint)

    scope_pairs: List[Tuple[str, dict, dict]] = [
        ("资产负债表", cons_bs, parent_bs),
        ("利润表", cons_is, parent_is),
        ("现金流量表", cons_cf, parent_cf),
    ]
    for label, cons_row, parent_row in scope_pairs:
        if not (cons_row and parent_row):
            continue
        common = [
            k for k in cons_row.keys()
            if k in parent_row and cons_row.get(k) is not None and parent_row.get(k) is not None
        ]
        if len(common) < 5:
            continue
        equal_count = sum(
            1 for k in common
            if _close(cons_row[k], parent_row[k], rel_tol=0.0001, abs_tol=0.01)
        )
        ratio = equal_count / max(len(common), 1)
        if ratio >= 0.95:
            messages.append(
                f"作用域提示: 合并{label}与母公司{label} {equal_count}/{len(common)} 个公共字段相同，请人工复核是否存在误写入或本期口径确实一致"
            )

    messages = _dedupe(messages)
    hard_errors = [m for m in messages if not _is_soft(m)]
    return ValidationResult(passed=len(hard_errors) == 0, errors=messages)



def validate_all(extracted: Dict[str, object]) -> Dict[str, ValidationResult]:
    result_map: Dict[str, ValidationResult] = {}
    hard_errors: List[str] = []
    soft_messages: List[str] = []

    for table_name, table_obj in (extracted or {}).items():
        normalized_name = _norm_name(table_name)
        row = getattr(table_obj, "normalized_row", None) or {}
        if normalized_name == "core_performance_indicators_sheet":
            vr = validate_core_row(row)
        elif normalized_name in {"consolidated_balance_sheet", "parent_balance_sheet"}:
            vr = validate_balance_row(row)
        elif normalized_name in {"consolidated_income_sheet", "parent_income_sheet"}:
            vr = validate_income_row(row)
        elif normalized_name in {"consolidated_cash_flow_sheet", "parent_cash_flow_sheet"}:
            vr = validate_cashflow_row(row)
        else:
            vr = ValidationResult(True, [])
        vr.errors = _dedupe(vr.errors)
        vr.passed = not any(not _is_soft(e) for e in vr.errors)
        result_map[normalized_name] = vr
        for msg in vr.errors:
            if _is_soft(msg):
                soft_messages.append(msg)
            else:
                hard_errors.append(msg)

    cross_result = validate_cross_tables(extracted or {})
    result_map["cross_table"] = cross_result
    for msg in cross_result.errors:
        if _is_soft(msg):
            soft_messages.append(msg)
        else:
            hard_errors.append(msg)

    result_map["final"] = ValidationResult(
        passed=len(_dedupe(hard_errors)) == 0,
        errors=_dedupe(hard_errors + soft_messages),
    )
    return result_map
