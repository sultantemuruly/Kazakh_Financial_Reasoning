"""Hand-worked examples for every solver, the four style guide §7 examples, and rounding.

Expected values are worked by hand (shown in the comments); they check the code, never the
other way round.
"""

import pytest

from numfmt import format_answer, format_number, round_half_up, tolerance_for
from solvers import SOLVERS, irr_value


def solve(name, **p):
    return SOLVERS[name](p)[0]


def raw(name, **p):
    return SOLVERS[name].raw(p)[0]


# ---------------------------------------------------------------- style guide §7


def test_s7_1_roe():
    # 120 / 800 = 0.15
    assert solve("roe", net_income=120, equity=800) == 15.0


def test_s7_2_annuity_payment():
    # 5 000 000 × 0.0125 / (1 − 1.0125^−36) = 173 326.64
    assert solve("annuity_payment", principal=5_000_000, rate=15, months=36) == 173327
    assert raw("annuity_payment", principal=5_000_000, rate=15, months=36) == pytest.approx(173326.64, abs=0.01)


def test_s7_3_npv_three_years():
    # −100 + 40/1.12 + 50/1.12² + 60/1.12³ = −100 + 35.714 + 39.860 + 42.707 = 18.28
    assert solve("npv_3_years", investment=100, cf1=40, cf2=50, cf3=60, rate=12) == 18.28


def test_s7_4_npv_derived_cash_flows():
    # dep 30; profit 120 − 50 − 30 = 40; CF = 40 × 0.8 + 30 = 62; −90 + 62 × 2.40183 = 58.91
    answer, steps = SOLVERS["npv_derived_cf_3_years"]({"investment": 90, "revenue": 120, "opex": 50, "rate": 12})
    assert answer == 58.91
    assert {s["name"]: s["value"] for s in steps}["cash_flow"] == 62.0


# ---------------------------------------------------------------- banking


def test_roe_avg_equity():
    # avg (180 + 220) / 2 = 200; 30 / 200 = 15%
    assert solve("roe_avg_equity", net_income=30, equity_start=180, equity_end=220) == 15.0


def test_roa():
    # avg 1 200; 30 / 1 200 = 2.5%
    assert solve("roa", net_income=30, assets_start=1000, assets_end=1400) == 2.50


def test_capital_adequacy():
    assert solve("capital_adequacy", capital=150, rwa=1000) == 15.0


def test_loan_to_deposit():
    assert solve("loan_to_deposit", loans=850, deposits=1000) == 85.0


def test_net_interest_margin():
    # (600 − 250) / 7 000 = 5%
    assert solve("net_interest_margin", interest_income=600, interest_expense=250, earning_assets=7000) == 5.00


def test_roe_from_income_statement():
    # pbt 500 − 200 + 50 − 150 = 200; ni 200 × 0.75 = 150; avg equity 1 000; 15%
    p = dict(interest_income=500, interest_expense=200, fee_income=50, opex=150, equity_start=900, equity_end=1100)
    assert solve("roe_from_income_statement", **p) == 15.0


# ---------------------------------------------------------------- loans


def test_annuity_one_and_two_months():
    # n = 1: payment = P × (1 + i) = 1 010 000
    assert solve("annuity_payment", principal=1_000_000, rate=12, months=1) == 1_010_000
    # n = 2: 10 000 / (1 − 1.01^−2) = 10 000 / 0.0197040 = 507 512.44
    assert solve("annuity_payment", principal=1_000_000, rate=12, months=2) == 507_512


def test_annuity_total_interest():
    # n = 1: interest = 10 000; n = 2: 2 × 507 512.44 − 1 000 000 = 15 024.88
    assert solve("annuity_total_interest", principal=1_000_000, rate=12, months=1) == 10_000
    assert solve("annuity_total_interest", principal=1_000_000, rate=12, months=2) == 15_025


def test_differentiated_payment():
    # part 100 000; balance at start of month 3 = 1 000 000; interest 1% = 10 000
    assert solve("differentiated_payment", principal=1_200_000, months=12, rate=12, k=3) == 110_000


def test_effective_annual_rate():
    # (1 + 0.10/2)² − 1 = 10.25%;  1.01^12 − 1 = 12.6825%
    assert solve("effective_annual_rate", rate=10, m=2) == 10.25
    assert solve("effective_annual_rate", rate=12, m=12) == 12.68


# ---------------------------------------------------------------- corporate


def test_npv_four_and_five_years():
    # 50 × annuity factor(10%, 4) = 50 × 3.169865 = 158.49
    assert solve("npv_4_years", investment=100, cf1=50, cf2=50, cf3=50, cf4=50, rate=10) == 58.49
    # 30 × annuity factor(10%, 5) = 30 × 3.790787 = 113.72
    assert solve("npv_5_years", investment=100, cf1=30, cf2=30, cf3=30, cf4=30, cf5=30, rate=10) == 13.72


def test_irr():
    # a 10% coupon bond bought at par: IRR = 10% exactly
    assert solve("irr_4_years", investment=100, cf1=10, cf2=10, cf3=10, cf4=110) == 10.00
    # one year: 100 → 121 over two years is 10% a year
    assert irr_value(100, [0, 121]) == pytest.approx(0.10, abs=1e-12)


def test_payback_period():
    # 40 + 40 = 80 after two years; 20 / 40 = 0.5 of year 3
    assert solve("payback_period", investment=100, cf1=40, cf2=40, cf3=40, cf4=40, cf5=40) == 2.5
    # 90 after three years; 10 / 30 = 0.333 → 3.3
    assert solve("payback_period", investment=100, cf1=30, cf2=30, cf3=30, cf4=30, cf5=30) == 3.3


def test_current_ratio_and_debt_to_equity():
    assert solve("current_ratio", current_assets=1500, current_liabilities=1000) == 1.50
    assert solve("debt_to_equity", liabilities=450, equity=1000) == 0.45


def test_ebitda_margin():
    # pre-tax 120 / 0.8 = 150; EBITDA 150 + 20 + 80 = 250; 250 / 1 000 = 25%
    assert solve("ebitda_margin", revenue=1000, net_income=120, interest=20, da=80) == 25.0


# ---------------------------------------------------------------- tax


def test_vat_from_gross():
    # 116 000 × 16 / 116 = 16 000
    assert solve("vat_from_gross", price=116_000) == 16_000


def test_cit_basic():
    assert solve("cit_basic", taxable_income=37.5) == 7.50


def test_vat_payable():
    # 160 000 − 80 000
    assert solve("vat_payable", sales_gross=1_160_000, purchases_gross=580_000) == 80_000


def test_iit_salary():
    # pension 50 000; base 450 000; IIT 45 000
    assert solve("iit_salary", salary=500_000) == 45_000


def test_vat_chain():
    # cost 10 000, input VAT 1 600; sales 12 000, output VAT 1 920; payable 320
    assert solve("vat_chain", unit_price=1000, quantity=10, markup=20) == 320


def test_cit_with_depreciation():
    # dep 40 / 4 = 10; taxable 100 − 50 − 10 = 40; CIT 8
    assert solve("cit_with_depreciation", revenue=100, expenses=50, equipment_cost=40, life=4) == 8.00


# ---------------------------------------------------------------- depreciation


def test_straight_line_and_book_value():
    # (1 000 000 − 100 000) / 9 = 100 000; after 4 years 1 000 000 − 400 000
    assert solve("depreciation_straight_line", cost=1_000_000, residual=100_000, life=9) == 100_000
    assert solve("book_value_straight_line", cost=1_000_000, residual=100_000, life=9, n=4) == 600_000


def test_declining_balance():
    # BV start of year 3 = 1 000 000 × 0.8² = 640 000; × 20% = 128 000
    assert solve("depreciation_declining_balance", cost=1_000_000, db_rate=20, k=3) == 128_000


def test_asset_sale_result_both_signs():
    # BV after 2 years = 640 000
    assert solve("asset_sale_result", cost=1_000_000, db_rate=20, n=2, sale_price=700_000) == 60_000
    assert solve("asset_sale_result", cost=1_000_000, db_rate=20, n=2, sale_price=600_000) == -40_000


# ---------------------------------------------------------------- pensions


def test_pension_contributions_total():
    # 30 000 a month × 12 × 5
    assert solve("pension_contributions_total", salary=300_000, years=5) == 1_800_000


def test_pension_growth_and_contributions():
    # 1.01^12 = 1.12682503
    assert raw("pension_savings_growth", balance=1_000_000, return_rate=12, years=1) == pytest.approx(1.12682503)
    assert solve("pension_savings_growth", balance=1_000_000, return_rate=12, years=1) == 1.13
    # 10 000 × (1.01^12 − 1) / 0.01 = 126 825.03
    assert raw("pension_fv_contributions", salary=100_000, return_rate=12, years=1) == pytest.approx(0.12682503)
    # both together
    total = raw("pension_fv_total", balance=1_000_000, salary=100_000, return_rate=12, years=1)
    assert total == pytest.approx(1.12682503 + 0.12682503)


# ---------------------------------------------------------------- personal finance


def test_compound_interest():
    # 1.01^12 → 1 126 825.03;  1.03^4 = 1.12550881 → 1 125 508.81
    assert solve("compound_interest", deposit=1_000_000, rate=12, m=12, years=1) == 1_126_825
    assert solve("compound_interest", deposit=1_000_000, rate=12, m=4, years=1) == 1_125_509


def test_present_value():
    # 1 210 000 / 1.1² = 1 000 000
    assert solve("present_value", goal=1_210_000, rate=10, years=2) == 1_000_000


def test_compound_vs_simple():
    # 1 126 825.03 − 1 120 000 = 6 825.03
    assert solve("compound_vs_simple", deposit=1_000_000, rate=12, years=1) == 6_825


def test_real_return():
    # 1.1025 / 1.05 − 1 = 5%; can be negative
    assert solve("real_return", nominal=10.25, inflation=5) == 5.00
    assert solve("real_return", nominal=5, inflation=10.25) < 0


def test_deposit_real_value():
    # 1 126 825.03 / 1.10 = 1 024 386.39
    assert solve("deposit_real_value", deposit=1_000_000, rate=12, inflation=10, years=1) == 1_024_386


def test_savings_goal_monthly():
    # 100 000 a month for 12 months at 1% grows to 1 268 250.30
    assert solve("savings_goal_monthly", goal=1_268_250, rate=12, years=1) == 100_000


def test_loan_refinance():
    # payment 1 000 000 × 0.01 / (1 − 1.01^−2) = 507 512.44; balance after 1 month
    # 1 010 000 − 507 512.44 = 502 487.56; refinanced at 24% for 1 month: × 1.02 = 512 537.31
    assert solve("loan_refinance", principal=1_000_000, rate=12, months=2, k=1, new_rate=24) == 512_537
    # same rate: the new payment equals the old one
    old = raw("annuity_payment", principal=2_000_000, rate=18, months=48)
    assert raw("loan_refinance", principal=2_000_000, rate=18, months=48, k=12, new_rate=18) == pytest.approx(old)


def test_cit_then_roe():
    # pre-tax 500 − 400 = 100; net 80; avg equity (300 + 500) / 2 = 400; 80 / 400 = 20%
    assert solve("cit_then_roe", revenue=500, expenses=400, equity_start=300, equity_end=500) == 20.0


def test_pension_real_value():
    # FV of 10 000 a month for 12 months at 1% = 126 825.03; / 1.10 = 115 295.48 → 0.12 млн
    assert raw("pension_real_value", salary=100_000, return_rate=12, years=1, inflation=10) == pytest.approx(
        0.11529548, abs=1e-8
    )
    assert solve("pension_real_value", salary=100_000, return_rate=12, years=1, inflation=10) == 0.12


def test_equity_to_assets_and_interest_coverage():
    # 150 / 1 000 = 15%;  (50 + 10) / 10 = 6
    assert solve("equity_to_assets", equity=150, assets=1000) == 15.0
    assert solve("interest_coverage", profit_before_tax=50, finance_costs=10) == 6.00


def test_every_solver_has_a_test():
    tested = {
        "roe", "roe_avg_equity", "roa", "capital_adequacy", "loan_to_deposit", "net_interest_margin",
        "roe_from_income_statement", "annuity_payment", "annuity_total_interest", "differentiated_payment",
        "effective_annual_rate", "npv_3_years", "npv_4_years", "npv_5_years", "irr_4_years", "payback_period",
        "current_ratio", "debt_to_equity", "ebitda_margin", "npv_derived_cf_3_years", "vat_from_gross",
        "cit_basic", "vat_payable", "iit_salary", "vat_chain", "cit_with_depreciation",
        "depreciation_straight_line", "depreciation_declining_balance", "book_value_straight_line",
        "asset_sale_result", "pension_contributions_total", "pension_savings_growth",
        "pension_fv_contributions", "pension_fv_total", "compound_interest", "present_value",
        "compound_vs_simple", "real_return", "deposit_real_value", "savings_goal_monthly",
        "loan_refinance", "cit_then_roe", "pension_real_value", "equity_to_assets", "interest_coverage",
    }  # fmt: skip
    assert tested == set(SOLVERS)


# ---------------------------------------------------------------- rounding and formatting


def test_round_half_up_not_bankers():
    assert round(2.5) == 2  # what built-in round() does, and why it is not used
    assert round_half_up(2.5, 0) == 3
    assert round_half_up(3.5, 0) == 4
    assert round_half_up(-2.5, 0) == -3
    assert round_half_up(0.125, 2) == round_half_up("0.13", 2)
    assert format_number(2.5, 0) == "3"


def test_solver_rounds_half_up():
    # principal part 30 / 12 = 2.5 and no interest: the payment 2.5 rounds to 3
    assert solve("differentiated_payment", principal=30, months=12, rate=0, k=2) == 3


def test_number_formatting():
    assert format_number(5_000_000, 0) == "5 000 000"
    assert format_number(1234.5, 1) == "1 234,5"
    assert format_number(17.1, 1) == "17,1"
    assert format_number(-3.456, 2) == "-3,46"
    assert format_number(-0.001, 2) == "0,00"
    assert format_answer(15, 1, "%") == "15,0%"
    assert format_answer(173326.64, 0, "теңге") == "173 327 теңге"
    assert format_answer(18.2803, 2, "млн теңге") == "18,28 млн теңге"
    assert format_answer(1.5, 2, "ratio") == "1,50"


def test_tolerance_is_half_a_unit():
    assert tolerance_for(0) == 0.5
    assert tolerance_for(1) == 0.05
    assert tolerance_for(2) == 0.005
