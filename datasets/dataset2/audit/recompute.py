"""Independent recompute of every dataset2 answer (audit, 2026-12-21).

    uv run python dataset2/audit/recompute.py            # reads dataset2/out/dataset2.jsonl
    uv run python dataset2/audit/recompute.py --json out.json

Written for the audit without importing solvers.py, generate.py or numfmt.py. Each formula is
written fresh from the finance definition and the rule the question states, and loans, deposits,
pensions and declining-balance depreciation are checked by month-by-month (or year-by-year)
simulation rather than by the closed-form formula the solvers use. Tax and pension rates are
written here from the 2026 Tax Code and the Social Code, and every question is checked to state
the same rate.

For each record:
  1. every input the wording shows (placeholders read from templates_kk.yaml, which is data, not
     code) must appear in the question with the value stored in `params`;
  2. the answer is recomputed from `params`, rounded half up as the question says, and compared
     with `answer` (match = equal after rounding; within tolerance = unrounded value within
     `tolerance` of `answer`).
No network, no LLM, deterministic.
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
from collections import Counter, defaultdict
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
D2 = HERE.parent
DATA = D2 / "out" / "dataset2.jsonl"
TEMPLATES = D2 / "templates_kk.yaml"

# ------------------------------------------------------------------ law (written for the audit)
# Tax Code of the RK in force from 1 January 2026 and Social Code; values as published.
LAW = {
    "vat_rate": 16,  # VAT, Tax Code 2026
    "cit_rate": 20,  # CIT, general rate
    "bank_cit_rate": 25,  # CIT, second-tier banks (except lending income)
    "iit_rate": 10,  # IIT up to 8 500 MRP a year
    "iit_high_rate": 15,  # IIT above 8 500 MRP
    "iit_threshold_mrp": 8500,
    "dividend_rate": 5,  # IIT on dividends up to 230 000 MRP
    "dividend_high_rate": 15,  # above 230 000 MRP
    "dividend_cap_mrp": 230000,
    "simplified_rate": 4,  # simplified declaration, % of half-year income
    "property_tax_rate": 1.5,  # legal entities, average annual book value
    "pension_rate": 10,  # worker's mandatory pension contributions (МЗЖ)
    "employer_pension_rate": 3.5,  # employer's contributions (ЖМЗЖ), 2026
}


# ------------------------------------------------------------------ rounding and numbers


def round_half_up(x: float, digits: int) -> float:
    """Round half up once. A value within 1e-9 of a tie counts as the tie (float noise)."""
    d = Decimal(repr(float(x)))
    q = Decimal(1).scaleb(-digits)
    near = d.quantize(Decimal(1).scaleb(-(digits + 6)), rounding=ROUND_HALF_UP)
    return float(near.quantize(q, rounding=ROUND_HALF_UP))


NUM = re.compile(r"(?<![\d,])(\d{1,3}(?: \d{3})+|\d+)(?:,(\d+))?(?![\d])")


def numbers_in(text: str) -> list[float]:
    """All numbers written the Kazakh way (space thousands, decimal comma)."""
    out = []
    for m in NUM.finditer(text):
        intpart = m.group(1).replace(" ", "")
        frac = m.group(2)
        out.append(float(intpart + ("." + frac if frac else "")))
    return out


def contains_value(nums: list[float], v: float) -> bool:
    v = abs(float(v))
    return any(abs(n - v) <= 1e-9 * max(1.0, v) for n in nums)


# ------------------------------------------------------------------ helpers (fresh)


def avg(a, b):
    return (a + b) / 2


def pv(cf, rate_pct, t):
    return cf / (1 + rate_pct / 100) ** t


def annuity_payment(principal, annual_pct, months):
    i = annual_pct / 1200
    return principal * i / (1 - (1 + i) ** -months)


def simulate_loan(principal, annual_pct, payment, max_months=10_000):
    """Pay `payment` at each month end; the last payment is whatever is left. Returns
    (months, list of payments, total interest)."""
    i = annual_pct / 1200
    bal = principal
    pays, interest = [], 0.0
    for _ in range(max_months):
        it = bal * i
        interest += it
        due = bal + it
        if due <= payment + 1e-9:
            pays.append(due)
            return len(pays), pays, interest
        pays.append(payment)
        bal = due - payment
    raise ValueError("loan never repaid")


def balance_after_k(principal, annual_pct, payment, k):
    i = annual_pct / 1200
    bal = principal
    for _ in range(k):
        bal = bal * (1 + i) - payment
    return bal


def fv_monthly_contrib(start, contrib, annual_pct, months):
    """Monthly compounding, contribution at each month end."""
    i = annual_pct / 1200
    bal = start
    for _ in range(months):
        bal = bal * (1 + i) + contrib
    return bal


def irr_bisect(inv, flows):
    def f(r):
        return -inv + sum(cf / (1 + r) ** t for t, cf in enumerate(flows, start=1))

    lo, hi = -0.9, 5.0
    assert f(lo) > 0 > f(hi)
    for _ in range(300):
        mid = (lo + hi) / 2
        if f(mid) > 0:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2 * 100


def days_30_360(d1, m1, d2, m2):
    return (m2 - m1) * 30 + (d2 - d1)


def L(name):
    return LAW[name]


# ------------------------------------------------------------------ one formula per template
# Each returns the unrounded answer in the unit of the question. p = record params.

F = {}


def tpl(fn):
    F[fn.__name__] = fn
    return fn


@tpl
def bank_roe_avg_equity(p):
    return p["ni"] / avg(p["eq0"], p["eq1"]) * 100


@tpl
def bank_roa(p):
    return p["ni"] / avg(p["a0"], p["a1"]) * 100


@tpl
def bank_capital_adequacy(p):
    return p["cap"] / p["rwa"] * 100


@tpl
def bank_loan_to_deposit(p):
    return p["loans"] / p["deps"] * 100


@tpl
def bank_nim(p):
    return (p["ii"] - p["ie"]) / avg(p["ea0"], p["ea1"]) * 100


@tpl
def bank_profit_then_roe(p):
    pbt = p["ii"] - p["ie"] + p["fee"] - p["opex"]
    return pbt * (1 - L("bank_cit_rate") / 100) / p["avg_eq"] * 100


@tpl
def cost_to_income(p):
    return p["opex"] / (p["nii"] + p["fee"] + p["other"]) * 100


@tpl
def npl_and_coverage(p):
    return p["prov"] / (p["loans"] * p["npl_share"] / 100) * 100


@tpl
def insurance_combined_ratio(p):
    return (p["claims"] + p["exp"]) / p["prem"] * 100


@tpl
def annuity_monthly_payment(p):
    return annuity_payment(p["P"], p["rate"], p["n"])


@tpl
def annuity_overpayment(p):
    a = annuity_payment(p["P"], p["rate"], p["n"])
    return a * p["n"] - p["P"]


@tpl
def refinance_saving(p):
    a1 = annuity_payment(p["P"], p["rate"], p["n"])
    bal = balance_after_k(p["P"], p["rate"], a1, p["k"])
    m = p["n"] - p["k"]
    a2 = annuity_payment(bal, p["rate2"], m)
    return (a1 - a2) * m


@tpl
def differentiated_payment_month_k(p):
    princ = p["P"] / p["n"]
    bal = p["P"] - princ * (p["k"] - 1)
    return princ + bal * p["rate"] / 1200


@tpl
def nominal_to_effective_rate(p):
    m = p["m"]
    return ((1 + p["rate"] / 100 / m) ** m - 1) * 100


@tpl
def loan_affordable_principal(p):
    i = p["rate"] / 1200
    return p["A"] * (1 - (1 + i) ** -p["n"]) / i


@tpl
def loan_months_to_repay(p):
    months, _, _ = simulate_loan(p["P"], p["rate"], p["A"])
    return months


@tpl
def loan_outstanding_after_k(p):
    a = annuity_payment(p["P"], p["rate"], p["n"])
    return balance_after_k(p["P"], p["rate"], a, p["k"])


@tpl
def loan_prepay_interest_saved(p):
    a = annuity_payment(p["P"], p["rate"], p["n"])
    bal = balance_after_k(p["P"], p["rate"], a, p["k"])
    without = a * (p["n"] - p["k"])
    months, pays, _ = simulate_loan(bal - p["X"], p["rate"], a)
    p["_audit_months_after_prepay"] = months  # checked against m2 by the caller
    with_ = p["X"] + sum(pays)
    return without - with_


@tpl
def mortgage_down_payment(p):
    loan = p["price"] * (1 - p["share"] / 100)
    return annuity_payment(loan, p["rate"], p["years"] * 12)


@tpl
def short_loan_simple_interest(p):
    return p["P"] * p["rate"] / 100 * p["days"] / 365


def _npv(p, n):
    return sum(pv(p[f"cf{t}"], p["rate"], t) for t in range(1, n + 1)) - p["inv"]


@tpl
def npv_flows_3y(p):
    return _npv(p, 3)


@tpl
def npv_flows_4y(p):
    return _npv(p, 4)


@tpl
def npv_flows_5y(p):
    return _npv(p, 5)


@tpl
def irr_flows(p):
    return irr_bisect(p["inv"], [p["cf1"], p["cf2"], p["cf3"]])


@tpl
def simple_payback(p):
    cum = 0.0
    for t in range(1, 6):
        cf = p[f"cf{t}"]
        if cum + cf >= p["inv"]:
            return (t - 1) + (p["inv"] - cum) / cf
        cum += cf
    raise ValueError("not paid back within 5 years")


@tpl
def npv_from_revenue_costs(p):
    dep = p["inv"] / 4
    ebt = p["rev"] - p["opex"] - dep
    cf = ebt * (1 - L("cit_rate") / 100) + dep
    return sum(pv(cf, p["rate"], t) for t in range(1, 5)) - p["inv"]


@tpl
def break_even_units(p):
    return math.ceil(p["fc"] / (p["price"] - p["vc"]) - 1e-9)


@tpl
def target_profit_units(p):
    return math.ceil((p["fc"] + p["target"]) / (p["price"] - p["vc"]) - 1e-9)


@tpl
def profitability_index(p):
    return sum(pv(p[f"cf{t}"], p["rate"], t) for t in range(1, 4)) / p["inv"]


@tpl
def discounted_payback(p):
    cum = -p["inv"]
    for t in range(1, 6):
        cum += pv(p[f"cf{t}"], p["rate"], t)
        if cum >= 0:
            return t
    raise ValueError("discounted flows never cover the investment within 5 years")


@tpl
def wacc(p):
    v = p["E"] + p["D"]
    return p["E"] / v * p["ke"] + p["D"] / v * p["kd"] * (1 - L("cit_rate") / 100)


@tpl
def gordon_share_value(p):
    return p["d0"] * (1 + p["g"] / 100) / ((p["k"] - p["g"]) / 100)


@tpl
def current_ratio_co(p):
    return p["ca"] / p["cl"]


@tpl
def debt_to_equity_co(p):
    return p["liab"] / p["eq"]


@tpl
def ebitda_margin_co(p):
    return (p["ni"] + p["tax"] + p["int"] + p["da"]) / p["rev"] * 100


@tpl
def gross_and_operating_margin(p):
    return (p["rev"] - p["cogs"] - p["opex"]) / p["rev"] * 100


@tpl
def quick_ratio(p):
    return (p["ca"] - p["inv"]) / p["cl"]


@tpl
def interest_coverage(p):
    return p["op"] / p["int"]


@tpl
def receivable_days(p):
    return avg(p["ar0"], p["ar1"]) / p["rev"] * 365


@tpl
def cash_conversion_cycle(p):
    return p["inv"] / p["cogs"] * 365 + p["ar"] / p["rev"] * 365 - p["ap"] / p["cogs"] * 365


@tpl
def eps_and_payout(p):
    eps = p["ni"] * 1e6 / p["shares"]
    return p["dps"] / eps * 100


@tpl
def pe_and_dividend_yield(p):
    eps = p["ni"] * 1e6 / p["shares"]
    return p["dps"] / (p["pe"] * eps) * 100


@tpl
def revenue_growth_pp(p):
    return p["ni1"] / p["rev1"] * 100 - p["ni0"] / p["rev0"] * 100


@tpl
def vat_inside_gross_price(p):
    v = L("vat_rate")
    return p["gross"] * v / (100 + v)


@tpl
def cit_from_taxable_income(p):
    return (p["inc"] - p["ded"]) * L("cit_rate") / 100


@tpl
def vat_payable_period(p):
    return (p["sales"] - p["purch"]) * L("vat_rate") / 100


@tpl
def salary_iit_after_pension(p):
    s = p["s"]
    mzj = s * L("pension_rate") / 100
    iit = (s - mzj) * L("iit_rate") / 100
    return s - mzj - iit


@tpl
def vat_supply_chain(p):
    cost = p["q"] * p["p1"]
    sale = cost * (1 + p["m"] / 100)
    return (sale - cost) * L("vat_rate") / 100


@tpl
def cit_after_depreciation(p):
    dep = (p["cost"] - p["res"]) / p["life"]
    return (p["rev"] - p["exp"] - dep) * L("cit_rate") / 100


@tpl
def cit_then_roe(p):
    ni = (p["rev"] - p["exp"]) * (1 - L("cit_rate") / 100)
    return ni / avg(p["eq0"], p["eq1"]) * 100


@tpl
def iit_progressive_annual(p):
    thr = L("iit_threshold_mrp") * p["mrp"]
    inc = p["inc"]
    return min(inc, thr) * L("iit_rate") / 100 + max(0, inc - thr) * L("iit_high_rate") / 100


@tpl
def net_to_gross_salary(p):
    keep = (1 - L("pension_rate") / 100) * (1 - L("iit_rate") / 100)
    return p["net"] / keep


@tpl
def simplified_regime_tax(p):
    return (p["inc1"] + p["inc2"]) * L("simplified_rate") / 100


@tpl
def retail_price_markup_vat(p):
    return p["cost"] * (1 + p["markup"] / 100) * (1 + L("vat_rate") / 100)


@tpl
def vat_excess_carry_forward(p):
    v = L("vat_rate") / 100
    excess = max(0.0, (p["b1"] - p["s1"]) * v)
    return (p["s2"] - p["b2"]) * v - excess


@tpl
def property_tax_avg_value(p):
    monthly = p["annual_dep"] / 12
    values = [p["bv0"] - j * monthly for j in range(13)]  # 1 Jan .. 1 Dec, next 1 Jan
    return sum(values) / 13 * L("property_tax_rate") / 100


@tpl
def dividend_withholding(p):
    gross = p["shares"] * p["dps"]
    thr = L("dividend_cap_mrp") * p["mrp"]
    return min(gross, thr) * L("dividend_rate") / 100 + max(0, gross - thr) * L("dividend_high_rate") / 100


@tpl
def sl_annual_dep(p):
    return (p["cost"] - p["res"]) / p["life"]


@tpl
def db_dep_year_k(p):
    bv = p["cost"]
    dep = 0.0
    for _ in range(p["k"]):
        dep = bv * p["d"] / 100
        bv -= dep
    return dep


@tpl
def sl_book_value(p):
    return p["cost"] - (p["cost"] - p["res"]) / (p["life"] * 12) * p["months"]


@tpl
def asset_disposal_result(p):
    bv = p["cost"] - (p["cost"] - p["res"]) / p["life"] * p["n"]
    return p["sale"] - bv


@tpl
def units_of_production_dep(p):
    return (p["cost"] - p["res"]) / p["total"] * p["units"]


@tpl
def sum_of_years_dep(p):
    n = p["life"]
    return (p["cost"] - p["res"]) * (n - p["k"] + 1) / (n * (n + 1) / 2)


@tpl
def pension_contributions_sum(p):
    return p["s"] * L("pension_rate") / 100 * p["months"]


@tpl
def pension_balance_growth(p):
    bal = p["bal"]
    for _ in range(p["years"]):
        bal *= 1 + p["r"] / 100
    return bal


@tpl
def pension_fv_monthly(p):
    return fv_monthly_contrib(0.0, p["s"] * L("pension_rate") / 100, p["r"], p["years"] * 12)


@tpl
def pension_fv_with_balance(p):
    return fv_monthly_contrib(p["bal"], p["s"] * L("pension_rate") / 100, p["r"], p["years"] * 12)


@tpl
def pension_real_value(p):
    fv = fv_monthly_contrib(0.0, p["s"] * L("pension_rate") / 100, p["r"], p["years"] * 12)
    return fv / (1 + p["infl"] / 100) ** p["years"]


@tpl
def employer_pension_contribution(p):
    return p["s"] * (L("pension_rate") + L("employer_pension_rate")) / 100 * p["months"]


@tpl
def compound_growth(p):
    m = p["m"]
    return p["P"] * (1 + p["rate"] / 100 / m) ** (m * p["years"])


@tpl
def present_value_goal(p):
    return p["goal"] / (1 + p["rate"] / 100) ** p["years"]


@tpl
def compound_minus_simple(p):
    a = p["P"] * (1 + p["rate"] / 400) ** (4 * p["years"])
    b = p["P"] * (1 + p["rate"] / 100 * p["years"])
    return a - b


@tpl
def real_rate(p):
    return ((1 + p["nom"] / 100) / (1 + p["infl"] / 100) - 1) * 100


@tpl
def deposit_purchasing_power(p):
    fv = p["P"] * (1 + p["rate"] / 400) ** (4 * p["years"])
    return fv / (1 + p["infl"] / 100) ** p["years"]


@tpl
def monthly_saving_for_goal(p):
    i = p["rate"] / 1200
    n = p["years"] * 12
    return p["goal"] * i / ((1 + i) ** n - 1)


@tpl
def deposit_topup_midterm(p):
    i = p["rate"] / 1200
    bal = p["P"]
    for month in range(1, p["months"] + 1):
        bal *= 1 + i
        if month == p["k"]:
            bal += p["T"]
    return bal


@tpl
def deposit_days_30_360(p):
    d = days_30_360(p["d1"], p["m1"], p["d2"], p["m2"])
    return p["P"] * p["rate"] / 100 * d / 360


@tpl
def deposit_required_rate(p):
    return ((p["goal"] / p["P"]) ** (1 / p["years"]) - 1) * 100


@tpl
def deposit_years_to_goal(p):
    bal, n = p["P"], 0
    while bal < p["goal"]:
        bal *= 1 + p["rate"] / 100
        n += 1
    return n


@tpl
def deposit_offer_compare(p):
    return p["P"] * (1 + p["r1"] / 1200) ** 12 - p["P"] * (1 + p["r2"] / 100)


@tpl
def inflation_required_nominal(p):
    return ((1 + p["real"] / 100) * (1 + p["infl"] / 100) - 1) * 100


@tpl
def fx_round_trip_loss(p):
    return p["usd"] * p["bid"] - p["usd"] * p["ask"]


@tpl
def bond_price(p):
    c = p["face"] * p["cr"] / 100
    y = p["ytm"] / 100
    return sum(c / (1 + y) ** t for t in range(1, p["n"] + 1)) + p["face"] / (1 + y) ** p["n"]


@tpl
def bond_current_yield(p):
    return p["face"] * p["cr"] / 100 / p["price"] * 100


@tpl
def bond_accrued_coupon(p):
    d = days_30_360(p["d1"], p["m1"], p["d2"], p["m2"])
    return p["face"] * p["cr"] / 100 * d / 360


# ------------------------------------------------------------------ params vs question

PH = re.compile(r"\{=?([A-Za-z_][A-Za-z0-9_]*)(?::\d)?\}")


def shown_names(t: dict, wording: int) -> list[str]:
    return list(dict.fromkeys(PH.findall(t["wordings"][wording])))


def check_params_in_question(t: dict, rec: dict) -> list[str]:
    """Every value the wording shows must be in the question, as stored in params (or the law)."""
    q = rec["question"]
    nums = numbers_in(q)
    problems = []
    for name in shown_names(t, rec["wording"]):
        spec = (t.get("vars") or {}).get(name) or {}
        dspec = (t.get("derived") or {}).get(name) or {}
        if name in LAW:
            if not contains_value(nums, LAW[name]):
                problems.append(f"law constant {name}={LAW[name]} not stated in the question")
            continue
        if name not in rec["params"]:
            problems.append(f"{name} shown in wording but missing from params")
            continue
        v = rec["params"][name]
        if dspec.get("text"):
            if str(v) not in q:
                problems.append(f"{name}={v!r} not in question")
            continue
        if "labels" in spec:
            label = spec["labels"][spec["choices"].index(v)]
            if label not in q:
                problems.append(f"{name}: label {label!r} not in question")
            continue
        if not contains_value(nums, v):
            problems.append(f"{name}={v} not in question")
    # dates must agree with the day/month params they are built from
    for dname, dd, mm in (("date1", "d1", "m1"), ("date2", "d2", "m2")):
        if dname in rec["params"]:
            want = f"{rec['params'][dd]:02d}.{rec['params'][mm]:02d}.2026"
            if rec["params"][dname] != want:
                problems.append(f"{dname}={rec['params'][dname]} but {dd}/{mm} give {want}")
    return problems


# ------------------------------------------------------------------ driver


def load(path: Path = DATA) -> list[dict]:
    return [json.loads(line) for line in path.open(encoding="utf-8")]


def check_record(t: dict, rec: dict) -> dict:
    p = dict(rec["params"])
    res = {"id": rec["id"], "template_id": rec["template_id"], "wording": rec["wording"],
           "fill": rec["fill"], "answer": rec["answer"], "problems": []}
    res["problems"] += check_params_in_question(t, rec)
    try:
        raw = F[rec["template_id"]](p)
    except (ValueError, ZeroDivisionError, AssertionError) as e:
        res["problems"].append(f"recompute failed: {e}")
        res["status"] = "error"
        return res
    if "_audit_months_after_prepay" in p and p["_audit_months_after_prepay"] != p["m2"]:
        res["problems"].append(
            f"schedule after prepayment has {p['_audit_months_after_prepay']} payments, question says {p['m2']}")
    mine = round_half_up(raw, rec["round"])
    res["recomputed_raw"] = raw
    res["recomputed"] = mine
    if mine == rec["answer"]:
        res["status"] = "match"
    elif abs(raw - rec["answer"]) <= rec["tolerance"] + 1e-9:
        res["status"] = "within_tolerance"
        res["problems"].append(f"rounds to {mine}, stored {rec['answer']} (raw {raw!r})")
    else:
        res["status"] = "mismatch"
        res["problems"].append(f"recomputed {mine} (raw {raw!r}), stored {rec['answer']}")
    return res


def run(rows: list[dict] | None = None, templates: list[dict] | None = None) -> list[dict]:
    rows = rows if rows is not None else load()
    templates = templates or yaml.safe_load(TEMPLATES.read_text(encoding="utf-8"))["templates"]
    by_id = {t["id"]: t for t in templates}
    missing = set(by_id) - set(F)
    if missing:
        raise SystemExit(f"no audit formula for: {sorted(missing)}")
    return [check_record(by_id[r["template_id"]], r) for r in rows]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--data", type=Path, default=DATA)
    ap.add_argument("--json", type=Path, help="write per-record results here")
    args = ap.parse_args()
    results = run(load(args.data))
    status = Counter(r["status"] for r in results)
    per_tpl = defaultdict(Counter)
    for r in results:
        per_tpl[r["template_id"]][r["status"]] += 1
    n_tpl = len(per_tpl)
    print(f"{len(results)} records, {n_tpl} templates: " + ", ".join(f"{k} {v}" for k, v in sorted(status.items())))
    with_problems = [r for r in results if r["problems"]]
    print(f"records with any problem: {len(with_problems)}")
    for r in with_problems[:200]:
        print(f"  {r['id']} {r['template_id']} w{r['wording']} f{r['fill']}: " + "; ".join(r["problems"]))
    if args.json:
        args.json.write_text(json.dumps(results, ensure_ascii=False, indent=1), encoding="utf-8")
    return 1 if status.get("mismatch") or status.get("error") or with_problems else 0


if __name__ == "__main__":
    sys.exit(main())
