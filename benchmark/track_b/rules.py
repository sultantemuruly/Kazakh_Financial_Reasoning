"""Derived variables and sampling constraints per template.

templates_kk.yaml describes these in words (fields `derived` and `constraints`); this module
enforces them. tests/test_templates.py checks that every YAML constraint string has exactly one
predicate here, so the two cannot drift apart.

DERIVE[id](values) -> dict of shown values computed from sampled ones (values include hidden
variables). Each derived value is rounded to the decimals declared in the YAML.
CONSTRAINTS[id] -> list of (description, predicate(values)). Values include hidden and derived.
"""

from __future__ import annotations

import math
from typing import Callable

from numfmt import round_half_up
from solvers import BANK_CIT_RATE, CIT_RATE, SOLVERS


def q(x, decimals: int = 0):
    """Half-up rounding to the shown precision; int when decimals == 0."""
    d = round_half_up(x, decimals)
    return int(d) if decimals == 0 else float(d)


def q_thousands(x) -> int:
    return q(x / 1000) * 1000


def _avg(a, b):
    return (a + b) / 2


# ---------------------------------------------------------------- derive


def _roe(v):
    return {"net_income": q(v["equity"] * v["roe_target"] / 100)}


def _roe_avg_equity(v):
    end = q(v["equity_start"] * (1 + v["growth"] / 100))
    ni = q(_avg(v["equity_start"], end) * v["roe_target"] / 100)
    return {"equity_end": end, "net_income": ni}


def _roa(v):
    end = q(v["assets_start"] * (1 + v["growth"] / 100))
    ni = q(_avg(v["assets_start"], end) * v["roa_target"] / 100)
    return {"assets_end": end, "net_income": ni}


def _capital_adequacy(v):
    return {"capital": q(v["rwa"] * v["car_target"] / 100)}


def _loan_to_deposit(v):
    return {"loans": q(v["deposits"] * v["ltd_target"] / 100)}


def _nim(v):
    nii = q(v["earning_assets"] * v["nim_target"] / 100)
    ii = q(nii / (1 - v["expense_share"] / 100))
    return {"interest_income": ii, "interest_expense": ii - nii}


def _roe_from_is(v):
    end = q(v["equity_start"] * (1 + v["growth"] / 100))
    ni_target = _avg(v["equity_start"], end) * v["roe_target"] / 100
    pbt = q(ni_target / (1 - BANK_CIT_RATE / 100))
    fee = q(pbt * v["fee_share"] / 100)
    opex = q(pbt * v["opex_share"] / 100)
    nii = pbt - fee + opex
    ii = q(nii / (1 - v["expense_share"] / 100))
    return {
        "equity_end": end,
        "fee_income": fee,
        "opex": opex,
        "interest_income": ii,
        "interest_expense": ii - nii,
    }


def _differentiated_k(v):
    return {"k": 2 + math.floor(v["k_frac"] * (v["months"] - 2))}


def _irr(v):
    r = v["irr_target"] / 100
    weights = [v[f"w{t}"] for t in range(1, 5)]
    scale = v["investment"] / sum(w / (1 + r) ** t for t, w in enumerate(weights, start=1))
    return {f"cf{t}": q(w * scale) for t, w in enumerate(weights, start=1)}


def _payback(v):
    return {f"cf{t}": q(v["investment"] * v[f"s{t}"] / 100) for t in range(1, 6)}


def _current_ratio(v):
    return {"current_assets": q(v["current_liabilities"] * v["ratio_target"])}


def _debt_to_equity(v):
    return {"liabilities": q(v["equity"] * v["de_target"])}


def _ebitda(v):
    ebitda = v["revenue"] * v["margin_target"] / 100
    da = q(ebitda * v["da_share"] / 100)
    interest = q(ebitda * v["int_share"] / 100)
    ebt = q(ebitda) - da - interest
    tax = q(ebt * CIT_RATE / 100)
    return {"da": da, "interest": interest, "tax": tax, "net_income": ebt - tax}


def _vat_payable(v):
    return {"purchases_gross": q_thousands(v["sales_gross"] * v["purchase_share"] / 100)}


def _cit_dep(v):
    return {"expenses": q(v["revenue"] * v["expense_share"] / 100)}


def _residual(v):
    return {"residual": q_thousands(v["cost"] * v["residual_share"] / 100)}


def _book_value_sl(v):
    out = _residual(v)
    out["n"] = 1 + math.floor(v["n_frac"] * (v["life"] - 2))
    return out


def _sale_book_value(v):
    return v["cost"] * (1 - v["db_rate"] / 100) ** v["n"]


def _asset_sale(v):
    return {"sale_price": q_thousands(_sale_book_value(v) * v["sale_ratio"] / 100)}


def _loan_refinance(v):
    return {"remaining": v["months"] - v["k"]}


def _cit_then_roe(v):
    end = q(v["equity_start"] * (1 + v["growth"] / 100))
    pbt = q(_avg(v["equity_start"], end) * v["roe_target"] / 100 / (1 - CIT_RATE / 100))
    revenue = q(pbt / (v["margin"] / 100))
    return {"equity_end": end, "revenue": revenue, "expenses": revenue - pbt}


DERIVE: dict[str, Callable[[dict], dict]] = {
    "roe": _roe,
    "roe_avg_equity": _roe_avg_equity,
    "roa": _roa,
    "capital_adequacy": _capital_adequacy,
    "loan_to_deposit": _loan_to_deposit,
    "net_interest_margin": _nim,
    "roe_from_income_statement": _roe_from_is,
    "differentiated_payment": _differentiated_k,
    "irr_4_years": _irr,
    "payback_period": _payback,
    "current_ratio": _current_ratio,
    "debt_to_equity": _debt_to_equity,
    "ebitda_margin": _ebitda,
    "vat_payable": _vat_payable,
    "cit_with_depreciation": _cit_dep,
    "cit_then_roe": _cit_then_roe,
    "loan_refinance": _loan_refinance,
    "depreciation_straight_line": _residual,
    "book_value_straight_line": _book_value_sl,
    "asset_sale_result": _asset_sale,
}


# ---------------------------------------------------------------- constraints


def _npv_derived(v):
    return SOLVERS["npv_derived_cf_3_years"].raw(v)[0]


def _cf_sum(v, n):
    return sum(v[f"cf{t}"] for t in range(1, n + 1))


def _sum_between(n, lo, hi):
    return lambda v: lo * v["investment"] <= _cf_sum(v, n) <= hi * v["investment"]


def _all_cf_positive(n):
    return lambda v: all(v[f"cf{t}"] >= 1 for t in range(1, n + 1))


CONSTRAINTS: dict[str, list[tuple[str, Callable[[dict], bool]]]] = {
    "roe": [("net_income >= 1", lambda v: v["net_income"] >= 1)],
    "roe_avg_equity": [
        ("equity_end != equity_start", lambda v: v["equity_end"] != v["equity_start"]),
        ("net_income >= 1", lambda v: v["net_income"] >= 1),
    ],
    "roa": [
        ("assets_end != assets_start", lambda v: v["assets_end"] != v["assets_start"]),
        ("net_income >= 1", lambda v: v["net_income"] >= 1),
    ],
    "net_interest_margin": [("interest_expense > 0", lambda v: v["interest_expense"] > 0)],
    "roe_from_income_statement": [
        (
            "pre-tax profit > 0",
            lambda v: v["interest_income"] - v["interest_expense"] + v["fee_income"] - v["opex"] > 0,
        ),
        ("interest_expense > 0", lambda v: v["interest_expense"] > 0),
    ],
    "loan_refinance": [
        ("new_rate < rate", lambda v: v["new_rate"] < v["rate"]),
        ("months - k >= 12", lambda v: v["months"] - v["k"] >= 12),
    ],
    "cit_then_roe": [
        ("equity_end != equity_start", lambda v: v["equity_end"] != v["equity_start"]),
        ("revenue > expenses", lambda v: v["revenue"] > v["expenses"]),
    ],
    "differentiated_payment": [("2 <= k <= months", lambda v: 2 <= v["k"] <= v["months"])],
    "npv_3_years": [("cf1 + cf2 + cf3 between 0.8 * investment and 1.8 * investment", _sum_between(3, 0.8, 1.8))],
    "npv_4_years": [
        ("cf1 + cf2 + cf3 + cf4 between 0.9 * investment and 1.9 * investment", _sum_between(4, 0.9, 1.9))
    ],
    "npv_5_years": [
        ("cf1 + cf2 + cf3 + cf4 + cf5 between 1.0 * investment and 2.0 * investment", _sum_between(5, 1.0, 2.0))
    ],
    "irr_4_years": [("all cash flows >= 1", _all_cf_positive(4))],
    "payback_period": [
        ("all cash flows >= 1", _all_cf_positive(5)),
        (
            "cf1 < investment <= cf1 + cf2 + cf3 + cf4 + cf5 (payback after year 1, within 5 years)",
            lambda v: v["cf1"] < v["investment"] <= _cf_sum(v, 5),
        ),
    ],
    "ebitda_margin": [("net_income > 0 and tax > 0", lambda v: v["net_income"] > 0 and v["tax"] > 0)],
    "npv_derived_cf_3_years": [
        ("revenue - opex - investment / 3 > 0", lambda v: v["revenue"] - v["opex"] - v["investment"] / 3 > 0),
        (
            "operating margin (revenue - opex) / revenue between 15% and 50%",
            lambda v: 0.15 <= (v["revenue"] - v["opex"]) / v["revenue"] <= 0.50,
        ),
        (
            "NPV between -60% and +60% of investment",
            lambda v: abs(_npv_derived(v)) <= 0.6 * v["investment"],
        ),
    ],
    "vat_payable": [("purchases_gross < sales_gross", lambda v: v["purchases_gross"] < v["sales_gross"])],
    "cit_with_depreciation": [
        (
            "revenue - expenses - equipment_cost / life > 0",
            lambda v: v["revenue"] - v["expenses"] - v["equipment_cost"] / v["life"] > 0,
        )
    ],
    "book_value_straight_line": [("1 <= n <= life - 1", lambda v: 1 <= v["n"] <= v["life"] - 1)],
    "asset_sale_result": [
        (
            "sale_price differs from the book value by at least 1 000 теңге",
            lambda v: abs(v["sale_price"] - _sale_book_value(v)) >= 1000,
        )
    ],
    "real_return": [("nominal != inflation", lambda v: v["nominal"] != v["inflation"])],
}


def violated(template_id: str, values: dict) -> list[str]:
    return [desc for desc, ok in CONSTRAINTS.get(template_id, []) if not ok(values)]
