"""dataset2 solvers: one pure function per template, params -> (answer, steps).

Each solver takes the numbers exactly as the question shows them (in the question's units:
теңге, млн теңге, %, months, ...) and returns the unrounded answer and an ordered dict of
named intermediate values. The generator rounds the answer once, half up (style guide §5.5),
and the worked solution is filled from the step values, so no number in an example is written
by hand or produced by an LLM.

Tax and pension rates are read from the clean training pool (datasets/sources/sources.yaml):

- Tax Code of the Republic of Kazakhstan No. 214-VIII, in force from 1 January 2026, Kazakh
  text extracted to benchmark/extract/out/tax_code_2026/kk.md (source_id tax_code_2026, listed
  in datasets/PLAN.md as part of the clean pool). Page numbers are physical PDF pages of kk.
- Social Code of the Republic of Kazakhstan (K2300000224), current text, source_id social_code,
  read from datasets/sources/raw/social_code/kk.json. Note: datasets/extract/out/social_code/kk.md
  stops at Art. 208, so Art. 249 and 251 were read from the raw adilet text.
"""

from __future__ import annotations

import math
from typing import Callable

# ------------------------------------------------------------------ rates (cited)

# Tax Code Art. 503 p.1 (kk p. 668): «қосылған құн салығының мөлшерлемесі 16 пайызды құрайды».
VAT_RATE = 16
# Tax Code Art. 357 p.2 sub.5 (kk p. 482): CIT on taxable income from activities not listed in
# sub. 1-4 – 20 пайыз. Templates never use farms (3%, sub.1) or social-sector bodies (5%, sub.3).
CIT_RATE = 20
# Tax Code Art. 357 p.2 sub.4 (kk p. 482): banking activity of second-tier banks, except taxable
# income from lending to businesses – 25 пайыз. Items state the whole profit is taxed at this rate.
BANK_CIT_RATE = 25
# Tax Code Art. 363 sub.1 (kk p. 485): IIT for a calendar year on a progressive scale, 10 пайыз
# up to 8 500 MRP inclusive. The rate above the threshold is missing from the kk table
# (kk.tables/p485_t1.csv lost its rate column); the English text of the same code (en.tables/doc_t5)
# gives «tax on 8 500 MRP + 15 percent of the amount in excess of it».
IIT_RATE = 10
IIT_HIGH_RATE = 15
IIT_THRESHOLD_MRP = 8500
# Tax Code Art. 363 sub.3 (kk p. 486): taxable dividend income for a calendar year, progressive
# scale: 5 пайыз up to 230 000 MRP inclusive; above it, the tax on 230 000 MRP + 15 percent of the
# excess. The kk table is cut off after the first row; the full second row is in the English text of
# the same code (en.tables/doc_t6). The MRP is the one in force on 31 December of the year, and
# dividends above 230 000 MRP oblige the individual to file a declaration (kk p. 549), so items ask
# for the year's IIT on dividends, not the amount withheld at source. The MRP value is not in the
# clean sources: each item states the MRP it uses.
DIVIDEND_IIT_RATE = 5
DIVIDEND_HIGH_RATE = 15
DIVIDEND_CAP_MRP = 230000
# Tax Code Art. 722 p.3 (kk p. 979-980): tax period of the simplified-declaration regime is a
# half-year. Art. 726 (kk p. 987): 4 пайыз of income, no expenses deducted (Art. 724 p.1);
# maslikhats may change it by up to 50%, so items state that the base 4% applies.
SIMPLIFIED_RATE = 4
# Tax Code Art. 592 p.1 (kk p. 779): legal entities pay property tax at 1,5 пайыз of the base.
# Art. 591 p.1 and p.3 (kk p. 776-777): the base is the average annual book value, one
# thirteenth of the book values on the 1st of each month of the year and on 1 January of the next.
PROPERTY_TAX_RATE = 1.5
# Tax Code Art. 502 p.3 and Art. 510 p.1 (kk p. 675-676): a negative result (input VAT above
# output VAT) is an excess that is offset against upcoming VAT payments.
#
# Social Code Art. 249 p.1 sub.1: mandatory pension contributions (МЗЖ) are 10 пайыз of monthly
# income, on income up to 50 minimum wages from one agent. Template salaries stay below that cap.
PENSION_RATE = 10
# Social Code Art. 251 p.1: employer's mandatory pension contributions, from 1 January 2026 –
# 3,5 пайыз of the worker's monthly income (4,5% from 2027, 5% from 2028), same 50-wage cap.
EMPLOYER_PENSION_RATE = 3.5
# The Tax Code deducts МЗЖ from the IIT base (Art. 402, kk p. 534). Salary items say that the
# standard deduction and other payments are left out, so the rule is stated in the question.

CONSTANTS = {
    "vat_rate": VAT_RATE,
    "cit_rate": CIT_RATE,
    "bank_cit_rate": BANK_CIT_RATE,
    "iit_rate": IIT_RATE,
    "iit_high_rate": IIT_HIGH_RATE,
    "iit_threshold_mrp": IIT_THRESHOLD_MRP,
    "dividend_rate": DIVIDEND_IIT_RATE,
    "dividend_high_rate": DIVIDEND_HIGH_RATE,
    "dividend_cap_mrp": DIVIDEND_CAP_MRP,
    "simplified_rate": SIMPLIFIED_RATE,
    "property_tax_rate": PROPERTY_TAX_RATE,
    "pension_rate": PENSION_RATE,
    "employer_pension_rate": EMPLOYER_PENSION_RATE,
}

Steps = dict
Solver = Callable[[dict], tuple[float, Steps]]
SOLVERS: dict[str, Solver] = {}


def solver(name: str):
    def wrap(fn):
        SOLVERS[name] = fn
        return fn

    return wrap


# ------------------------------------------------------------------ helpers


def annuity(principal: float, annual_rate_pct: float, months: int) -> float:
    """Monthly annuity payment, nominal annual rate in %, payments at month end."""
    i = annual_rate_pct / 1200
    return principal * i / (1 - (1 + i) ** (-months))


def annuity_factor(annual_rate_pct: float, months: int) -> float:
    """Present value of 1 tenge paid at the end of each of `months` months."""
    i = annual_rate_pct / 1200
    return (1 - (1 + i) ** (-months)) / i


def balance_after(principal: float, annual_rate_pct: float, months: int, k: int) -> float:
    """Outstanding principal after k annuity payments."""
    i = annual_rate_pct / 1200
    a = annuity(principal, annual_rate_pct, months)
    g = (1 + i) ** k
    return principal * g - a * (g - 1) / i


def npv(rate_pct: float, investment: float, flows: list[float]) -> float:
    r = rate_pct / 100
    return -investment + sum(cf / (1 + r) ** t for t, cf in enumerate(flows, start=1))


def irr(investment: float, flows: list[float], lo: float = -0.99, hi: float = 10.0) -> float:
    """IRR in % by bisection; flows are conventional (one sign change), so the root is unique."""
    f = lambda r: -investment + sum(cf / (1 + r) ** t for t, cf in enumerate(flows, start=1))
    flo, fhi = f(lo), f(hi)
    if flo * fhi > 0:
        raise ValueError("IRR not bracketed")
    for _ in range(200):
        mid = (lo + hi) / 2
        fm = f(mid)
        if flo * fm <= 0:
            hi = mid
        else:
            lo, flo = mid, fm
    return (lo + hi) / 2 * 100


def days_30_360(d1: int, m1: int, d2: int, m2: int) -> int:
    """30/360 day count within one year, days 1-30 (templates sample days 1-28)."""
    return (m2 - m1) * 30 + (d2 - d1)


def _avg(a, b):
    return (a + b) / 2


# ================================================================== banking


@solver("bank_roe_avg_equity")
def bank_roe_avg_equity(p):
    avg = _avg(p["eq0"], p["eq1"])
    roe = p["ni"] / avg * 100
    return roe, {"avg_eq": avg, "roe": roe}


@solver("bank_roa")
def bank_roa(p):
    avg = _avg(p["a0"], p["a1"])
    roa = p["ni"] / avg * 100
    return roa, {"avg_a": avg, "roa": roa}


@solver("bank_capital_adequacy")
def bank_capital_adequacy(p):
    car = p["cap"] / p["rwa"] * 100
    return car, {"car": car}


@solver("bank_loan_to_deposit")
def bank_loan_to_deposit(p):
    ltd = p["loans"] / p["deps"] * 100
    return ltd, {"ltd": ltd}


@solver("bank_nim")
def bank_nim(p):
    nii = p["ii"] - p["ie"]
    avg = _avg(p["ea0"], p["ea1"])
    nim = nii / avg * 100
    return nim, {"nii": nii, "avg_ea": avg, "nim": nim}


@solver("bank_profit_then_roe")
def bank_profit_then_roe(p):
    nii = p["ii"] - p["ie"]
    pbt = nii + p["fee"] - p["opex"]
    tax = pbt * BANK_CIT_RATE / 100
    ni = pbt - tax
    roe = ni / p["avg_eq"] * 100
    return roe, {"nii": nii, "pbt": pbt, "tax": tax, "ni": ni, "roe": roe}


@solver("cost_to_income")
def cost_to_income(p):
    inc = p["nii"] + p["fee"] + p["other"]
    cti = p["opex"] / inc * 100
    return cti, {"inc": inc, "cti": cti}


@solver("npl_and_coverage")
def npl_and_coverage(p):
    npl = p["loans"] * p["npl_share"] / 100
    cov = p["prov"] / npl * 100
    return cov, {"npl": npl, "cov": cov}


@solver("insurance_combined_ratio")
def insurance_combined_ratio(p):
    lr = p["claims"] / p["prem"] * 100
    er = p["exp"] / p["prem"] * 100
    return lr + er, {"lr": lr, "er": er, "cr": lr + er}


# ================================================================== loans


@solver("annuity_monthly_payment")
def annuity_monthly_payment(p):
    i = p["rate"] / 1200
    g = (1 + i) ** p["n"]
    a = p["P"] * i * g / (g - 1)
    return a, {"i": i, "i_pct": i * 100, "g": g, "A": a}


@solver("annuity_overpayment")
def annuity_overpayment(p):
    i = p["rate"] / 1200
    a = annuity(p["P"], p["rate"], p["n"])
    total = a * p["n"]
    return total - p["P"], {"i": i, "i_pct": i * 100, "A": a, "total": total, "interest": total - p["P"]}


@solver("refinance_saving")
def refinance_saving(p):
    a1 = annuity(p["P"], p["rate"], p["n"])
    bal = balance_after(p["P"], p["rate"], p["n"], p["k"])
    m = p["n"] - p["k"]
    a2 = annuity(bal, p["rate2"], m)
    saving = (a1 - a2) * m
    return saving, {"A1": a1, "bal": bal, "m": m, "A2": a2, "diff": a1 - a2, "saving": saving}


@solver("differentiated_payment_month_k")
def differentiated_payment_month_k(p):
    princ = p["P"] / p["n"]
    bal = p["P"] - (p["k"] - 1) * princ
    i = p["rate"] / 1200
    interest = bal * i
    return princ + interest, {"princ": princ, "km1": p["k"] - 1, "bal": bal, "i_pct": i * 100,
                              "interest": interest, "pay": princ + interest}


@solver("nominal_to_effective_rate")
def nominal_to_effective_rate(p):
    per = p["rate"] / p["m"] / 100
    g = (1 + per) ** p["m"]
    eff = (g - 1) * 100
    return eff, {"per_pct": per * 100, "g": g, "eff": eff}


@solver("loan_affordable_principal")
def loan_affordable_principal(p):
    i = p["rate"] / 1200
    f = annuity_factor(p["rate"], p["n"])
    return p["A"] * f, {"i": i, "i_pct": i * 100, "f": f, "P": p["A"] * f}


@solver("loan_months_to_repay")
def loan_months_to_repay(p):
    i = p["rate"] / 1200
    first_interest = p["P"] * i
    x = 1 - p["P"] * i / p["A"]
    n_exact = -math.log(x) / math.log(1 + i)
    n = math.ceil(n_exact - 1e-9)
    return n, {"i": i, "i_pct": i * 100, "first_int": first_interest, "x": x, "n_exact": n_exact, "n": n}


@solver("loan_outstanding_after_k")
def loan_outstanding_after_k(p):
    i = p["rate"] / 1200
    a = annuity(p["P"], p["rate"], p["n"])
    g = (1 + i) ** p["k"]
    grown = p["P"] * g
    paid = a * (g - 1) / i
    return grown - paid, {"i": i, "i_pct": i * 100, "A": a, "g": g, "grown": grown, "paid": paid, "bal": grown - paid}


@solver("loan_prepay_interest_saved")
def loan_prepay_interest_saved(p):
    a = annuity(p["P"], p["rate"], p["n"])
    rest = p["n"] - p["k"]
    without = a * rest
    # X is rounded up to whole tenge, so the balance left after it is a little below
    # A x annuity_factor(m2): m2 - 1 full payments, then a smaller last one that clears it.
    i = p["rate"] / 1200
    b2 = balance_after(p["P"], p["rate"], p["n"], p["k"]) - p["X"]
    m2m1 = p["m2"] - 1
    g = (1 + i) ** m2m1
    last = (b2 * g - a * (g - 1) / i) * (1 + i)
    with_ = p["X"] + a * m2m1 + last
    return without - with_, {"A": a, "rest": rest, "without": without, "m2m1": m2m1,
                             "last": last, "with": with_, "saved": without - with_}


@solver("mortgage_down_payment")
def mortgage_down_payment(p):
    down = p["price"] * p["share"] / 100
    loan = p["price"] - down
    n = p["years"] * 12
    a = annuity(loan, p["rate"], n)
    return a, {"down": down, "loan": loan, "i": p["rate"] / 1200, "i_pct": p["rate"] / 12, "nm": n, "A": a}


@solver("short_loan_simple_interest")
def short_loan_simple_interest(p):
    interest = p["P"] * p["rate"] / 100 * p["days"] / 365
    return interest, {"interest": interest}


# ================================================================== investment


def _npv_steps(p, n):
    r = p["rate"] / 100
    flows = [p[f"cf{t}"] for t in range(1, n + 1)]
    steps = {}
    total = 0.0
    for t, cf in enumerate(flows, start=1):
        pv = cf / (1 + r) ** t
        steps[f"pv{t}"] = pv
        total += pv
    steps["sum_pv"] = total
    steps["npv"] = total - p["inv"]
    return steps["npv"], steps


@solver("npv_flows_3y")
def npv_flows_3y(p):
    return _npv_steps(p, 3)


@solver("npv_flows_4y")
def npv_flows_4y(p):
    return _npv_steps(p, 4)


@solver("npv_flows_5y")
def npv_flows_5y(p):
    return _npv_steps(p, 5)


@solver("irr_flows")
def irr_flows(p):
    flows = [p["cf1"], p["cf2"], p["cf3"]]
    r = irr(p["inv"], flows)
    lo = math.floor(r)
    hi = lo + 1
    return r, {"lo": lo, "hi": hi, "npv_lo": npv(lo, p["inv"], flows), "npv_hi": npv(hi, p["inv"], flows), "irr": r}


@solver("simple_payback")
def simple_payback(p):
    flows = [p[f"cf{t}"] for t in range(1, 6)]
    steps = {}
    cum = 0.0
    year = None
    for t, cf in enumerate(flows, start=1):
        cum += cf
        steps[f"cum{t}"] = cum
        if year is None and cum >= p["inv"]:
            year = t
    if year is None:
        raise ValueError("not paid back in 5 years")
    before = steps[f"cum{year - 1}"] if year > 1 else 0.0
    rem = p["inv"] - before
    frac = rem / flows[year - 1]
    steps.update({"y": year, "ym1": year - 1, "before": before, "rem": rem, "cfy": flows[year - 1],
                  "frac": frac, "pb": year - 1 + frac})
    return year - 1 + frac, steps


@solver("npv_from_revenue_costs")
def npv_from_revenue_costs(p):
    dep = p["inv"] / 4
    ebt = p["rev"] - p["opex"] - dep
    tax = ebt * CIT_RATE / 100
    cf = ebt - tax + dep
    r = p["rate"] / 100
    af = sum(1 / (1 + r) ** t for t in range(1, 5))
    pv = cf * af
    return pv - p["inv"], {"dep": dep, "ebt": ebt, "tax": tax, "cf": cf, "af": af, "pv": pv, "npv": pv - p["inv"]}


@solver("break_even_units")
def break_even_units(p):
    cm = p["price"] - p["vc"]
    return p["fc"] / cm, {"cm": cm, "q": p["fc"] / cm}


@solver("target_profit_units")
def target_profit_units(p):
    cm = p["price"] - p["vc"]
    need = p["fc"] + p["target"]
    return need / cm, {"cm": cm, "need": need, "q": need / cm}


@solver("profitability_index")
def profitability_index(p):
    _, s = _npv_steps(p, 3)
    pi = s["sum_pv"] / p["inv"]
    return pi, {"pv1": s["pv1"], "pv2": s["pv2"], "pv3": s["pv3"], "sum_pv": s["sum_pv"], "pi": pi}


@solver("discounted_payback")
def discounted_payback(p):
    r = p["rate"] / 100
    steps = {}
    cum = -p["inv"]
    year = None
    for t in range(1, 6):
        pv = p[f"cf{t}"] / (1 + r) ** t
        cum += pv
        steps[f"pv{t}"] = pv
        steps[f"cum{t}"] = cum
        if year is None and cum >= 0:
            year = t
    if year is None:
        raise ValueError("not paid back")
    steps["y"] = year
    return year, steps


@solver("wacc")
def wacc(p):
    v = p["E"] + p["D"]
    we = p["E"] / v
    wd = p["D"] / v
    kd_after = p["kd"] * (1 - CIT_RATE / 100)
    w = we * p["ke"] + wd * kd_after
    return w, {"V": v, "we": we, "wd": wd, "kd_after": kd_after, "part_e": we * p["ke"],
               "part_d": wd * kd_after, "wacc": w}


@solver("gordon_share_value")
def gordon_share_value(p):
    d1 = p["d0"] * (1 + p["g"] / 100)
    spread = p["k"] - p["g"]
    return d1 / (spread / 100), {"d1": d1, "spread": spread, "value": d1 / (spread / 100)}


# ================================================================== company analysis


@solver("current_ratio_co")
def current_ratio_co(p):
    return p["ca"] / p["cl"], {"cr": p["ca"] / p["cl"]}


@solver("debt_to_equity_co")
def debt_to_equity_co(p):
    return p["liab"] / p["eq"], {"de": p["liab"] / p["eq"]}


@solver("ebitda_margin_co")
def ebitda_margin_co(p):
    ebitda = p["ni"] + p["tax"] + p["int"] + p["da"]
    m = ebitda / p["rev"] * 100
    return m, {"ebitda": ebitda, "m": m}


@solver("gross_and_operating_margin")
def gross_and_operating_margin(p):
    gp = p["rev"] - p["cogs"]
    op = gp - p["opex"]
    return op / p["rev"] * 100, {"gp": gp, "gm": gp / p["rev"] * 100, "op": op, "om": op / p["rev"] * 100}


@solver("quick_ratio")
def quick_ratio(p):
    qa = p["ca"] - p["inv"]
    return qa / p["cl"], {"qa": qa, "qr": qa / p["cl"]}


@solver("interest_coverage")
def interest_coverage(p):
    return p["op"] / p["int"], {"icr": p["op"] / p["int"]}


@solver("receivable_days")
def receivable_days(p):
    avg = _avg(p["ar0"], p["ar1"])
    return avg / p["rev"] * 365, {"avg": avg, "turn": p["rev"] / avg, "dso": avg / p["rev"] * 365}


@solver("cash_conversion_cycle")
def cash_conversion_cycle(p):
    dio = p["inv"] / p["cogs"] * 365
    dso = p["ar"] / p["rev"] * 365
    dpo = p["ap"] / p["cogs"] * 365
    return dio + dso - dpo, {"dio": dio, "dso": dso, "dpo": dpo, "ccc": dio + dso - dpo}


@solver("eps_and_payout")
def eps_and_payout(p):
    eps = p["ni"] * 1e6 / p["shares"]
    return p["dps"] / eps * 100, {"eps": eps, "payout": p["dps"] / eps * 100}


@solver("pe_and_dividend_yield")
def pe_and_dividend_yield(p):
    eps = p["ni"] * 1e6 / p["shares"]
    price = p["pe"] * eps
    y = p["dps"] / price * 100
    return y, {"eps": eps, "price": price, "dy": y}


@solver("revenue_growth_pp")
def revenue_growth_pp(p):
    m0 = p["ni0"] / p["rev0"] * 100
    m1 = p["ni1"] / p["rev1"] * 100
    return m1 - m0, {"m0": m0, "m1": m1, "diff": m1 - m0}


# ================================================================== taxes


@solver("vat_inside_gross_price")
def vat_inside_gross_price(p):
    net = p["gross"] / (1 + VAT_RATE / 100)
    return p["gross"] - net, {"net": net, "vat": p["gross"] - net}


@solver("cit_from_taxable_income")
def cit_from_taxable_income(p):
    ti = p["inc"] - p["ded"]
    return ti * CIT_RATE / 100, {"ti": ti, "cit": ti * CIT_RATE / 100}


@solver("vat_payable_period")
def vat_payable_period(p):
    out = p["sales"] * VAT_RATE / 100
    inp = p["purch"] * VAT_RATE / 100
    return out - inp, {"out": out, "inp": inp, "pay": out - inp}


@solver("salary_iit_after_pension")
def salary_iit_after_pension(p):
    mzj = p["s"] * PENSION_RATE / 100
    base = p["s"] - mzj
    iit = base * IIT_RATE / 100
    net = p["s"] - mzj - iit
    return net, {"mzj": mzj, "base": base, "iit": iit, "net": net}


@solver("vat_supply_chain")
def vat_supply_chain(p):
    cost = p["q"] * p["p1"]
    inp = cost * VAT_RATE / 100
    sale = cost * (1 + p["m"] / 100)
    out = sale * VAT_RATE / 100
    return out - inp, {"cost": cost, "inp": inp, "sale": sale, "out": out, "pay": out - inp}


@solver("cit_after_depreciation")
def cit_after_depreciation(p):
    dep = (p["cost"] - p["res"]) / p["life"]
    ti = p["rev"] - p["exp"] - dep
    return ti * CIT_RATE / 100, {"dep": dep, "ti": ti, "cit": ti * CIT_RATE / 100}


@solver("cit_then_roe")
def cit_then_roe(p):
    pbt = p["rev"] - p["exp"]
    cit = pbt * CIT_RATE / 100
    ni = pbt - cit
    avg = _avg(p["eq0"], p["eq1"])
    roe = ni / avg * 100
    return roe, {"pbt": pbt, "cit": cit, "ni": ni, "avg": avg, "roe": roe}


@solver("iit_progressive_annual")
def iit_progressive_annual(p):
    thr = IIT_THRESHOLD_MRP * p["mrp"]
    lo = thr * IIT_RATE / 100
    above = p["inc"] - thr
    hi = above * IIT_HIGH_RATE / 100
    return lo + hi, {"thr": thr, "lo": lo, "above": above, "hi": hi, "tax": lo + hi}


@solver("net_to_gross_salary")
def net_to_gross_salary(p):
    share = (1 - PENSION_RATE / 100) * (1 - IIT_RATE / 100)
    gross = p["net"] / share
    mzj = gross * PENSION_RATE / 100
    iit = (gross - mzj) * IIT_RATE / 100
    return gross, {"share": share, "share_pct": share * 100, "gross": gross, "mzj": mzj, "iit": iit,
                   "check": gross - mzj - iit}


@solver("simplified_regime_tax")
def simplified_regime_tax(p):
    inc = p["inc1"] + p["inc2"]
    return inc * SIMPLIFIED_RATE / 100, {"inc": inc, "tax": inc * SIMPLIFIED_RATE / 100}


@solver("retail_price_markup_vat")
def retail_price_markup_vat(p):
    net = p["cost"] * (1 + p["markup"] / 100)
    vat = net * VAT_RATE / 100
    return net + vat, {"net": net, "vat": vat, "retail": net + vat}


@solver("vat_excess_carry_forward")
def vat_excess_carry_forward(p):
    out1 = p["s1"] * VAT_RATE / 100
    in1 = p["b1"] * VAT_RATE / 100
    exc = in1 - out1
    out2 = p["s2"] * VAT_RATE / 100
    in2 = p["b2"] * VAT_RATE / 100
    pay = out2 - in2 - exc
    return pay, {"out1": out1, "in1": in1, "exc": exc, "out2": out2, "in2": in2, "res2": out2 - in2, "pay": pay}


@solver("property_tax_avg_value")
def property_tax_avg_value(p):
    md = p["annual_dep"] / 12
    bv_end = p["bv0"] - 12 * md
    total = sum(p["bv0"] - k * md for k in range(13))
    avg = total / 13
    tax = avg * PROPERTY_TAX_RATE / 100
    return tax, {"md": md, "bv_dec": p["bv0"] - 11 * md, "bv_end": bv_end, "total": total, "avg": avg, "tax": tax}


@solver("dividend_withholding")
def dividend_withholding(p):
    gross = p["shares"] * p["dps"]
    thr = DIVIDEND_CAP_MRP * p["mrp"]
    below = min(gross, thr)
    above = max(0, gross - thr)
    lo = below * DIVIDEND_IIT_RATE / 100
    hi = above * DIVIDEND_HIGH_RATE / 100
    return lo + hi, {"gross": gross, "thr": thr, "below": below, "above": above, "lo": lo, "hi": hi,
                     "tax": lo + hi}


# ================================================================== depreciation


@solver("sl_annual_dep")
def sl_annual_dep(p):
    base = p["cost"] - p["res"]
    return base / p["life"], {"base": base, "dep": base / p["life"]}


@solver("db_dep_year_k")
def db_dep_year_k(p):
    keep = 1 - p["d"] / 100
    bv = p["cost"] * keep ** (p["k"] - 1)
    dep = bv * p["d"] / 100
    return dep, {"keep": keep, "km1": p["k"] - 1, "bv": bv, "dep": dep}


@solver("sl_book_value")
def sl_book_value(p):
    monthly = (p["cost"] - p["res"]) / (p["life"] * 12)
    acc = monthly * p["months"]
    return p["cost"] - acc, {"lm": p["life"] * 12, "monthly": monthly, "acc": acc, "bv": p["cost"] - acc}


@solver("asset_disposal_result")
def asset_disposal_result(p):
    annual = (p["cost"] - p["res"]) / p["life"]
    acc = annual * p["n"]
    bv = p["cost"] - acc
    return p["sale"] - bv, {"annual": annual, "acc": acc, "bv": bv, "result": p["sale"] - bv}


@solver("units_of_production_dep")
def units_of_production_dep(p):
    per_unit = (p["cost"] - p["res"]) / p["total"]
    return per_unit * p["units"], {"base": p["cost"] - p["res"], "per_unit": per_unit, "dep": per_unit * p["units"]}


@solver("sum_of_years_dep")
def sum_of_years_dep(p):
    n, k = p["life"], p["k"]
    syd = n * (n + 1) // 2
    left = n - k + 1
    dep = (p["cost"] - p["res"]) * left / syd
    return dep, {"syd": syd, "left": left, "base": p["cost"] - p["res"], "dep": dep}


# ================================================================== pensions


@solver("pension_contributions_sum")
def pension_contributions_sum(p):
    c = p["s"] * PENSION_RATE / 100
    return c * p["months"], {"c": c, "total": c * p["months"]}


@solver("pension_balance_growth")
def pension_balance_growth(p):
    g = (1 + p["r"] / 100) ** p["years"]
    return p["bal"] * g, {"g": g, "fv": p["bal"] * g}


def _fv_monthly(c, r_pct, years):
    i = r_pct / 1200
    n = years * 12
    f = ((1 + i) ** n - 1) / i
    return i, n, f, c * f


@solver("pension_fv_monthly")
def pension_fv_monthly(p):
    c = p["s"] * PENSION_RATE / 100
    i, n, f, fv = _fv_monthly(c, p["r"], p["years"])
    return fv, {"c": c, "i_pct": i * 100, "nm": n, "f": f, "fv": fv}


@solver("pension_fv_with_balance")
def pension_fv_with_balance(p):
    c = p["s"] * PENSION_RATE / 100
    i, n, f, fv_c = _fv_monthly(c, p["r"], p["years"])
    g = (1 + i) ** n
    fv_b = p["bal"] * g
    return fv_b + fv_c, {"c": c, "i_pct": i * 100, "nm": n, "g": g, "fv_b": fv_b, "f": f, "fv_c": fv_c,
                         "total": fv_b + fv_c}


@solver("pension_real_value")
def pension_real_value(p):
    c = p["s"] * PENSION_RATE / 100
    i, n, f, fv = _fv_monthly(c, p["r"], p["years"])
    defl = (1 + p["infl"] / 100) ** p["years"]
    return fv / defl, {"c": c, "i_pct": i * 100, "nm": n, "f": f, "fv": fv, "defl": defl, "real": fv / defl}


@solver("employer_pension_contribution")
def employer_pension_contribution(p):
    w = p["s"] * PENSION_RATE / 100
    e = p["s"] * EMPLOYER_PENSION_RATE / 100
    return (w + e) * p["months"], {"w": w, "e": e, "month": w + e, "total": (w + e) * p["months"]}


# ================================================================== personal finance, deposits


@solver("compound_growth")
def compound_growth(p):
    per = p["rate"] / p["m"]
    nper = p["m"] * p["years"]
    g = (1 + per / 100) ** nper
    return p["P"] * g, {"per": per, "nper": nper, "g": g, "fv": p["P"] * g}


@solver("present_value_goal")
def present_value_goal(p):
    g = (1 + p["rate"] / 100) ** p["years"]
    return p["goal"] / g, {"g": g, "pv": p["goal"] / g}


@solver("compound_minus_simple")
def compound_minus_simple(p):
    nper = 4 * p["years"]
    fv_c = p["P"] * (1 + p["rate"] / 400) ** nper
    fv_s = p["P"] * (1 + p["rate"] / 100 * p["years"])
    return fv_c - fv_s, {"per": p["rate"] / 4, "nper": nper, "fv_c": fv_c, "fv_s": fv_s, "diff": fv_c - fv_s}


@solver("real_rate")
def real_rate(p):
    ratio = (1 + p["nom"] / 100) / (1 + p["infl"] / 100)
    return (ratio - 1) * 100, {"ratio": ratio, "real": (ratio - 1) * 100}


@solver("deposit_purchasing_power")
def deposit_purchasing_power(p):
    nper = 4 * p["years"]
    fv = p["P"] * (1 + p["rate"] / 400) ** nper
    defl = (1 + p["infl"] / 100) ** p["years"]
    return fv / defl, {"per": p["rate"] / 4, "nper": nper, "fv": fv, "defl": defl, "real": fv / defl}


@solver("monthly_saving_for_goal")
def monthly_saving_for_goal(p):
    i = p["rate"] / 1200
    n = p["years"] * 12
    f = ((1 + i) ** n - 1) / i
    return p["goal"] / f, {"i_pct": i * 100, "nm": n, "f": f, "pmt": p["goal"] / f}


@solver("deposit_topup_midterm")
def deposit_topup_midterm(p):
    i = p["rate"] / 1200
    fv1 = p["P"] * (1 + i) ** p["k"]
    after = fv1 + p["T"]
    rest = p["months"] - p["k"]
    fv = after * (1 + i) ** rest
    return fv, {"i_pct": i * 100, "fv1": fv1, "after": after, "rest": rest, "fv": fv}


@solver("deposit_days_30_360")
def deposit_days_30_360(p):
    days = days_30_360(p["d1"], p["m1"], p["d2"], p["m2"])
    interest = p["P"] * p["rate"] / 100 * days / 360
    return interest, {"mdiff": p["m2"] - p["m1"], "ddiff": p["d2"] - p["d1"], "days": days, "interest": interest}


@solver("deposit_required_rate")
def deposit_required_rate(p):
    ratio = p["goal"] / p["P"]
    r = (ratio ** (1 / p["years"]) - 1) * 100
    return r, {"ratio": ratio, "root": ratio ** (1 / p["years"]), "r": r}


@solver("deposit_years_to_goal")
def deposit_years_to_goal(p):
    ratio = p["goal"] / p["P"]
    n_exact = math.log(ratio) / math.log(1 + p["rate"] / 100)
    n = math.ceil(n_exact - 1e-9)
    fv_before = p["P"] * (1 + p["rate"] / 100) ** (n - 1)
    fv_n = p["P"] * (1 + p["rate"] / 100) ** n
    return n, {"ratio": ratio, "n_exact": n_exact, "n": n, "nm1": n - 1, "fv_before": fv_before, "fv_n": fv_n}


@solver("deposit_offer_compare")
def deposit_offer_compare(p):
    fv1 = p["P"] * (1 + p["r1"] / 1200) ** 12
    fv2 = p["P"] * (1 + p["r2"] / 100)
    return fv1 - fv2, {"i1": p["r1"] / 12, "fv1": fv1, "fv2": fv2, "diff": fv1 - fv2}


@solver("inflation_required_nominal")
def inflation_required_nominal(p):
    g = (1 + p["real"] / 100) * (1 + p["infl"] / 100)
    return (g - 1) * 100, {"g": g, "nom": (g - 1) * 100}


@solver("fx_round_trip_loss")
def fx_round_trip_loss(p):
    cost = p["usd"] * p["ask"]
    proceeds = p["usd"] * p["bid"]
    return proceeds - cost, {"cost": cost, "proceeds": proceeds, "result": proceeds - cost}


# ================================================================== securities


@solver("bond_price")
def bond_price(p):
    c = p["face"] * p["cr"] / 100
    y = p["ytm"] / 100
    n = p["n"]
    pv_c = c * (1 - (1 + y) ** (-n)) / y
    pv_f = p["face"] / (1 + y) ** n
    return pv_c + pv_f, {"c": c, "pv_c": pv_c, "pv_f": pv_f, "price": pv_c + pv_f}


@solver("bond_current_yield")
def bond_current_yield(p):
    c = p["face"] * p["cr"] / 100
    return c / p["price"] * 100, {"c": c, "cy": c / p["price"] * 100}


@solver("bond_accrued_coupon")
def bond_accrued_coupon(p):
    c = p["face"] * p["cr"] / 100
    days = days_30_360(p["d1"], p["m1"], p["d2"], p["m2"])
    return c * days / 360, {"c": c, "mdiff": p["m2"] - p["m1"], "ddiff": p["d2"] - p["d1"], "days": days,
                            "acc": c * days / 360}
