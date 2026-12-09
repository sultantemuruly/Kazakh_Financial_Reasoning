"""Track B solvers: one pure function per template, params -> (answer, solution_steps).

Every solver works in full precision and rounds once at the end, half-up, with Decimal
(style guide §5.5). Params are the numbers shown in the question, in the units the
question uses (e.g. млрд теңге, %). solution_steps is a short list of named
intermediate values, kept for error analysis.

Tax rates are checked against the Kazakh text of the Tax Code of the Republic of
Kazakhstan No. 214-VIII (in force from 1 January 2026), extracted to
benchmark/extract/out/tax_code_2026/kk.md (source_id tax_code_2026). Page numbers are
physical PDF pages of the kk file.
"""

from __future__ import annotations

from typing import Callable

from numfmt import round_half_up

# ---------------------------------------------------------------- rates (cited)

# Tax Code Art. 503 p.1 (kk p. 668): «қосылған құн салығының мөлшерлемесі 16 пайызды құрайды».
VAT_RATE = 16
# Tax Code Art. 357 p.2 sub.5 (kk p. 482): CIT on taxable income from other activities – 20 пайыз.
CIT_RATE = 20
# Tax Code Art. 357 p.2 sub.4 (kk p. 482): banking activity of second-tier banks, except taxable
# income from lending to businesses – 25 пайыз. Items say the whole profit is taxed at this rate
# as a stated simplification.
BANK_CIT_RATE = 25
# Tax Code Art. 363 sub.1 (kk p. 485): individual income tax up to 8 500 MRP a year – 10 пайыз
# (above that, 15% on the excess: the kk table lost its rate column; the 15% is from the
# unofficial English translation, table doc_t5). Track B salaries stay far below 8 500 MRP.
IIT_RATE = 10
# Mandatory pension contributions (міндетті зейнетақы жарналары, МЗЖ): 10% of monthly income.
# The rate is set by the Social Code, not the Tax Code. Confirmed in enpf_ar_2025 kk p. 12
# («... ай сайынғы табыстан 10% мөлшерінде белгіленеді»). The Tax Code deducts МЗЖ from the
# IIT base: Art. 402 (kk p. 534) and Art. 438 (kk p. 568).
PENSION_RATE = 10

# Rates shown in question text, so the text and the solver cannot disagree (§5.6).
CONSTANTS = {
    "vat_rate": VAT_RATE,
    "cit_rate": CIT_RATE,
    "bank_cit_rate": BANK_CIT_RATE,
    "iit_rate": IIT_RATE,
    "pension_rate": PENSION_RATE,
}

Steps = list[dict]
Solver = Callable[[dict], tuple[float, Steps]]

SOLVERS: dict[str, Solver] = {}
SOLVER_ROUND: dict[str, int] = {}


def solver(name: str, digits: int):
    """Register a solver. The wrapped function returns the unrounded answer and its steps;
    the wrapper applies the single half-up rounding."""

    def wrap(fn):
        def run(p: dict) -> tuple[float, Steps]:
            raw, steps = fn(p)
            return float(round_half_up(raw, digits)), [
                {"name": k, "value": float(round_half_up(v, 6))} for k, v in steps
            ]

        run.__name__ = fn.__name__
        run.__doc__ = fn.__doc__
        run.raw = fn  # unrounded version, for tests
        SOLVERS[name] = run
        SOLVER_ROUND[name] = digits
        return run

    return wrap


def _avg(a, b):
    return (a + b) / 2


def _npv(investment, flows, rate_pct):
    r = rate_pct / 100
    return -investment + sum(cf / (1 + r) ** t for t, cf in enumerate(flows, start=1))


def _annuity_payment(principal, rate_pct, months):
    i = rate_pct / 1200
    return principal * i / (1 - (1 + i) ** (-months))


def _fv_annuity(payment, i, n):
    """Future value of n end-of-period payments at periodic rate i."""
    return payment * ((1 + i) ** n - 1) / i


# ---------------------------------------------------------------- banking


@solver("roe", 1)
def roe(p):
    """ROE = net income / equity × 100, where `equity` is the average equity the question states («орташа»)."""
    v = p["net_income"] / p["equity"] * 100
    return v, [("roe", v)]


@solver("roe_avg_equity", 1)
def roe_avg_equity(p):
    """ROE on average equity from opening and closing equity."""
    avg = _avg(p["equity_start"], p["equity_end"])
    v = p["net_income"] / avg * 100
    return v, [("avg_equity", avg), ("roe", v)]


@solver("roa", 2)
def roa(p):
    """ROA on average assets from opening and closing assets."""
    avg = _avg(p["assets_start"], p["assets_end"])
    v = p["net_income"] / avg * 100
    return v, [("avg_assets", avg), ("roa", v)]


@solver("equity_to_assets", 1)
def equity_to_assets(p):
    """Equity-to-assets ratio = equity / total assets × 100 (real-data items)."""
    v = p["equity"] / p["assets"] * 100
    return v, [("equity_to_assets", v)]


@solver("capital_adequacy", 1)
def capital_adequacy(p):
    """Capital adequacy ratio = own capital / risk-weighted assets × 100."""
    v = p["capital"] / p["rwa"] * 100
    return v, [("car", v)]


@solver("loan_to_deposit", 1)
def loan_to_deposit(p):
    """Loan-to-deposit ratio = loans / deposits × 100."""
    v = p["loans"] / p["deposits"] * 100
    return v, [("ltd", v)]


@solver("net_interest_margin", 2)
def net_interest_margin(p):
    """NIM = (interest income − interest expense) / average earning assets × 100."""
    nii = p["interest_income"] - p["interest_expense"]
    v = nii / p["earning_assets"] * 100
    return v, [("net_interest_income", nii), ("nim", v)]


@solver("roe_from_income_statement", 1)
def roe_from_income_statement(p):
    """Bank: pre-tax profit from income-statement lines, CIT at BANK_CIT_RATE, then ROE on
    average equity."""
    pbt = p["interest_income"] - p["interest_expense"] + p["fee_income"] - p["opex"]
    ni = pbt * (1 - BANK_CIT_RATE / 100)
    avg = _avg(p["equity_start"], p["equity_end"])
    v = ni / avg * 100
    return v, [("profit_before_tax", pbt), ("net_income", ni), ("avg_equity", avg), ("roe", v)]


# ---------------------------------------------------------------- loans


@solver("annuity_payment", 0)
def annuity_payment(p):
    """Monthly annuity payment, end of month, nominal annual rate / 12."""
    v = _annuity_payment(p["principal"], p["rate"], p["months"])
    return v, [("monthly_rate", p["rate"] / 1200), ("payment", v)]


@solver("annuity_total_interest", 0)
def annuity_total_interest(p):
    """Total interest over the term = months × unrounded payment − principal."""
    pay = _annuity_payment(p["principal"], p["rate"], p["months"])
    total = pay * p["months"]
    v = total - p["principal"]
    return v, [("payment", pay), ("total_paid", total), ("total_interest", v)]


def _balance_after(principal, rate_pct, months, k):
    """Outstanding principal after k end-of-month annuity payments (unrounded payment)."""
    i = rate_pct / 1200
    pay = _annuity_payment(principal, rate_pct, months)
    return principal * (1 + i) ** k - pay * ((1 + i) ** k - 1) / i


@solver("loan_refinance", 0)
def loan_refinance(p):
    """Balance after k annuity payments, refinanced at new_rate over the remaining months;
    answer = the new monthly annuity payment."""
    pay = _annuity_payment(p["principal"], p["rate"], p["months"])
    bal = _balance_after(p["principal"], p["rate"], p["months"], p["k"])
    remaining = p["months"] - p["k"]
    v = _annuity_payment(bal, p["new_rate"], remaining)
    return v, [("old_payment", pay), ("balance_after_k", bal), ("remaining_months", remaining), ("new_payment", v)]


@solver("differentiated_payment", 0)
def differentiated_payment(p):
    """Payment in month k: equal principal part + interest on the balance at the start of month k."""
    part = p["principal"] / p["months"]
    balance = p["principal"] - (p["k"] - 1) * part
    interest = balance * p["rate"] / 1200
    v = part + interest
    return v, [("principal_part", part), ("balance_start_k", balance), ("interest_k", interest), ("payment_k", v)]


@solver("effective_annual_rate", 2)
def effective_annual_rate(p):
    """Textbook effective annual rate (1 + r/m)^m − 1, in % (never called ЖТСМ, §5.1)."""
    m = p["m"]
    v = ((1 + p["rate"] / 100 / m) ** m - 1) * 100
    return v, [("periodic_rate", p["rate"] / 100 / m), ("ear", v)]


# ---------------------------------------------------------------- corporate


def _npv_solver(n_years):
    def fn(p):
        flows = [p[f"cf{t}"] for t in range(1, n_years + 1)]
        r = p["rate"] / 100
        pvs = [cf / (1 + r) ** t for t, cf in enumerate(flows, start=1)]
        v = -p["investment"] + sum(pvs)
        return v, [(f"pv_cf{t}", pv) for t, pv in enumerate(pvs, start=1)] + [("npv", v)]

    fn.__doc__ = f"NPV of {n_years} end-of-year cash flows, investment at time 0."
    fn.__name__ = f"npv_{n_years}_years"
    return fn


npv_3_years = solver("npv_3_years", 2)(_npv_solver(3))
npv_4_years = solver("npv_4_years", 2)(_npv_solver(4))
npv_5_years = solver("npv_5_years", 2)(_npv_solver(5))


def irr_value(investment, flows, lo=-0.99, hi=10.0, iters=200) -> float:
    """IRR as a fraction, by bisection. Assumes a conventional project (one sign change),
    so NPV is strictly decreasing in the rate and the root is unique."""
    f = lambda r: _npv(investment, flows, r * 100)  # noqa: E731
    if f(lo) < 0 or f(hi) > 0:
        raise ValueError("IRR not bracketed")
    for _ in range(iters):
        mid = (lo + hi) / 2
        if f(mid) > 0:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


@solver("irr_4_years", 2)
def irr_4_years(p):
    """IRR of four end-of-year cash flows, in %."""
    flows = [p[f"cf{t}"] for t in range(1, 5)]
    v = irr_value(p["investment"], flows) * 100
    return v, [("irr", v)]


@solver("payback_period", 1)
def payback_period(p):
    """Simple (undiscounted) payback, cash flows spread evenly within each year."""
    flows = [p[f"cf{t}"] for t in range(1, 6)]
    remaining = p["investment"]
    for year, cf in enumerate(flows, start=1):
        if cf >= remaining:
            v = (year - 1) + remaining / cf
            return v, [("full_years", year - 1), ("remaining_in_last_year", remaining), ("payback", v)]
        remaining -= cf
    raise ValueError("investment not paid back within the horizon")


@solver("current_ratio", 2)
def current_ratio(p):
    """Current ratio = current assets / current liabilities."""
    v = p["current_assets"] / p["current_liabilities"]
    return v, [("current_ratio", v)]


@solver("debt_to_equity", 2)
def debt_to_equity(p):
    """Debt-to-equity = total liabilities / equity."""
    v = p["liabilities"] / p["equity"]
    return v, [("debt_to_equity", v)]


@solver("interest_coverage", 2)
def interest_coverage(p):
    """(Pre-tax profit + finance costs) / finance costs (real-data items). Not called EBIT: the
    source's pre-tax profit also contains finance income, FX and joint-venture results."""
    covered = p["profit_before_tax"] + p["finance_costs"]
    v = covered / p["finance_costs"]
    return v, [("profit_before_finance_costs", covered), ("interest_coverage", v)]


@solver("ebitda_margin", 1)
def ebitda_margin(p):
    """Pre-tax profit = net income / (1 − CIT rate); EBITDA = pre-tax profit + interest expense
    + D&A (no finance income); margin = EBITDA / revenue."""
    pbt = p["net_income"] / (1 - CIT_RATE / 100)
    ebitda = pbt + p["interest"] + p["da"]
    v = ebitda / p["revenue"] * 100
    return v, [("profit_before_tax", pbt), ("ebitda", ebitda), ("ebitda_margin", v)]


@solver("npv_derived_cf_3_years", 2)
def npv_derived_cf_3_years(p):
    """§7.4: straight-line depreciation over 3 years to zero, CIT on (revenue − opex − dep),
    yearly CF = profit after tax + dep, then NPV."""
    dep = p["investment"] / 3
    profit = p["revenue"] - p["opex"] - dep
    cf = profit * (1 - CIT_RATE / 100) + dep
    v = _npv(p["investment"], [cf, cf, cf], p["rate"])
    return v, [("depreciation", dep), ("taxable_profit", profit), ("cash_flow", cf), ("npv", v)]


# ---------------------------------------------------------------- tax


@solver("vat_from_gross", 0)
def vat_from_gross(p):
    """VAT inside a VAT-inclusive price = price × rate / (100 + rate)."""
    v = p["price"] * VAT_RATE / (100 + VAT_RATE)
    return v, [("net_price", p["price"] - v), ("vat", v)]


@solver("cit_basic", 2)
def cit_basic(p):
    """CIT = taxable income × 20%."""
    v = p["taxable_income"] * CIT_RATE / 100
    return v, [("cit", v)]


@solver("vat_payable", 0)
def vat_payable(p):
    """VAT payable = VAT in sales − VAT in purchases, both given VAT-inclusive."""
    out = p["sales_gross"] * VAT_RATE / (100 + VAT_RATE)
    inp = p["purchases_gross"] * VAT_RATE / (100 + VAT_RATE)
    v = out - inp
    return v, [("output_vat", out), ("input_vat", inp), ("vat_payable", v)]


@solver("iit_salary", 0)
def iit_salary(p):
    """IIT on a monthly salary after the 10% pension contribution; no other deductions."""
    pension = p["salary"] * PENSION_RATE / 100
    base = p["salary"] - pension
    v = base * IIT_RATE / 100
    return v, [("pension_contribution", pension), ("taxable_income", base), ("iit", v)]


@solver("vat_chain", 0)
def vat_chain(p):
    """Shop buys q units at a net price + VAT, sells at net price × (1 + markup) + VAT.
    VAT payable = output VAT − input VAT."""
    cost_net = p["unit_price"] * p["quantity"]
    input_vat = cost_net * VAT_RATE / 100
    sales_net = cost_net * (1 + p["markup"] / 100)
    output_vat = sales_net * VAT_RATE / 100
    v = output_vat - input_vat
    return v, [
        ("purchase_net", cost_net),
        ("input_vat", input_vat),
        ("sales_net", sales_net),
        ("output_vat", output_vat),
        ("vat_payable", v),
    ]


@solver("cit_with_depreciation", 2)
def cit_with_depreciation(p):
    """Straight-line depreciation (zero residual), taxable income = revenue − expenses − dep, CIT 20%."""
    dep = p["equipment_cost"] / p["life"]
    taxable = p["revenue"] - p["expenses"] - dep
    v = taxable * CIT_RATE / 100
    return v, [("depreciation", dep), ("taxable_income", taxable), ("cit", v)]


@solver("cit_then_roe", 1)
def cit_then_roe(p):
    """Non-bank company: pre-tax profit = revenue − expenses, CIT at CIT_RATE, then ROE on
    average equity (§6 hard example)."""
    pbt = p["revenue"] - p["expenses"]
    ni = pbt * (1 - CIT_RATE / 100)
    avg = _avg(p["equity_start"], p["equity_end"])
    v = ni / avg * 100
    return v, [("profit_before_tax", pbt), ("net_income", ni), ("avg_equity", avg), ("roe", v)]


# ---------------------------------------------------------------- depreciation


@solver("depreciation_straight_line", 0)
def depreciation_straight_line(p):
    """Annual straight-line depreciation = (cost − residual) / life."""
    v = (p["cost"] - p["residual"]) / p["life"]
    return v, [("depreciable_amount", p["cost"] - p["residual"]), ("annual_depreciation", v)]


@solver("depreciation_declining_balance", 0)
def depreciation_declining_balance(p):
    """Declining balance at a fixed rate d on book value: charge in year k = cost × d × (1 − d)^(k−1)."""
    d = p["db_rate"] / 100
    bv_start = p["cost"] * (1 - d) ** (p["k"] - 1)
    v = bv_start * d
    return v, [("book_value_start_k", bv_start), ("depreciation_k", v)]


@solver("book_value_straight_line", 0)
def book_value_straight_line(p):
    """Book value after n years of straight-line depreciation."""
    annual = (p["cost"] - p["residual"]) / p["life"]
    v = p["cost"] - p["n"] * annual
    return v, [("annual_depreciation", annual), ("book_value", v)]


@solver("asset_sale_result", 0)
def asset_sale_result(p):
    """Book value after n years of declining balance, then gain (+) or loss (−) on sale."""
    d = p["db_rate"] / 100
    bv = p["cost"] * (1 - d) ** p["n"]
    v = p["sale_price"] - bv
    return v, [("book_value", bv), ("sale_result", v)]


# ---------------------------------------------------------------- pensions


@solver("pension_contributions_total", 0)
def pension_contributions_total(p):
    """Total МЗЖ over the period = 10% × salary × 12 × years (no return)."""
    monthly = p["salary"] * PENSION_RATE / 100
    v = monthly * 12 * p["years"]
    return v, [("monthly_contribution", monthly), ("total", v)]


@solver("pension_savings_growth", 2)
def pension_savings_growth(p):
    """Balance (теңге) grown at a nominal annual return capitalised monthly; answer in млн теңге."""
    i = p["return_rate"] / 1200
    fv = p["balance"] * (1 + i) ** (12 * p["years"])
    v = fv / 1_000_000
    return v, [("monthly_rate", i), ("future_value_tenge", fv), ("future_value_mln", v)]


@solver("pension_fv_contributions", 2)
def pension_fv_contributions(p):
    """Monthly МЗЖ = 10% of salary at each month end, return capitalised monthly; answer in млн теңге."""
    c = p["salary"] * PENSION_RATE / 100
    i = p["return_rate"] / 1200
    fv = _fv_annuity(c, i, 12 * p["years"])
    v = fv / 1_000_000
    return v, [("monthly_contribution", c), ("monthly_rate", i), ("future_value_tenge", fv), ("future_value_mln", v)]


@solver("pension_fv_total", 2)
def pension_fv_total(p):
    """Existing balance plus monthly МЗЖ, both growing at the same monthly-capitalised return."""
    c = p["salary"] * PENSION_RATE / 100
    i = p["return_rate"] / 1200
    n = 12 * p["years"]
    fv_bal = p["balance"] * (1 + i) ** n
    fv_c = _fv_annuity(c, i, n)
    v = (fv_bal + fv_c) / 1_000_000
    return v, [("monthly_contribution", c), ("fv_balance", fv_bal), ("fv_contributions", fv_c), ("total_mln", v)]


@solver("pension_real_value", 2)
def pension_real_value(p):
    """FV of monthly МЗЖ (10% of salary, monthly capitalisation), then deflated by constant
    annual inflation to today's prices; answer in млн теңге."""
    c = p["salary"] * PENSION_RATE / 100
    i = p["return_rate"] / 1200
    fv = _fv_annuity(c, i, 12 * p["years"])
    deflator = (1 + p["inflation"] / 100) ** p["years"]
    v = fv / deflator / 1_000_000
    return v, [("monthly_contribution", c), ("future_value_tenge", fv), ("price_index", deflator), ("real_value_mln", v)]


# ---------------------------------------------------------------- personal finance


@solver("compound_interest", 0)
def compound_interest(p):
    """Deposit with capitalisation m times a year: P × (1 + r/m)^(m×N)."""
    i = p["rate"] / 100 / p["m"]
    v = p["deposit"] * (1 + i) ** (p["m"] * p["years"])
    return v, [("periodic_rate", i), ("future_value", v)]


@solver("present_value", 0)
def present_value(p):
    """PV of a future amount at an annual rate with annual capitalisation."""
    v = p["goal"] / (1 + p["rate"] / 100) ** p["years"]
    return v, [("discount_factor", (1 + p["rate"] / 100) ** p["years"]), ("present_value", v)]


@solver("compound_vs_simple", 0)
def compound_vs_simple(p):
    """Monthly-capitalised deposit minus simple interest deposit, same nominal annual rate."""
    i = p["rate"] / 1200
    fv_c = p["deposit"] * (1 + i) ** (12 * p["years"])
    fv_s = p["deposit"] * (1 + p["rate"] / 100 * p["years"])
    v = fv_c - fv_s
    return v, [("fv_compound", fv_c), ("fv_simple", fv_s), ("difference", v)]


@solver("real_return", 2)
def real_return(p):
    """Exact real return (1 + nominal) / (1 + inflation) − 1, in %."""
    v = ((1 + p["nominal"] / 100) / (1 + p["inflation"] / 100) - 1) * 100
    return v, [("real_return", v)]


@solver("deposit_real_value", 0)
def deposit_real_value(p):
    """Deposit with monthly capitalisation, then deflated by annual inflation to today's prices."""
    fv = p["deposit"] * (1 + p["rate"] / 1200) ** (12 * p["years"])
    deflator = (1 + p["inflation"] / 100) ** p["years"]
    v = fv / deflator
    return v, [("future_value", fv), ("price_index", deflator), ("real_value", v)]


@solver("savings_goal_monthly", 0)
def savings_goal_monthly(p):
    """Monthly end-of-month deposit to reach a goal, monthly capitalisation (sinking fund)."""
    i = p["rate"] / 1200
    n = 12 * p["years"]
    v = p["goal"] * i / ((1 + i) ** n - 1)
    return v, [("monthly_rate", i), ("months", n), ("monthly_deposit", v)]
