"""dataset2 audit (2026-12-21): the independent recompute and the consistency checks.

Textbook values for the harder formulas, the audit's own rounding and number parsing, the step
checker on a broken step, and the whole generated set recomputed independently.
"""

from __future__ import annotations

import copy
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "dataset2" / "audit"))

import audit as A  # noqa: E402
import recompute as R  # noqa: E402

# ------------------------------------------------------------------ textbook values


def test_irr_equal_flows():
    # 100 now, 50 at the end of each of 3 years: annuity factor 2 -> IRR 23.375%
    assert R.irr_flows({"inv": 100, "cf1": 50, "cf2": 50, "cf3": 50}) == pytest.approx(23.3752, abs=1e-4)


def test_irr_single_flow():
    # 100 now, 0, 0, 133.1 -> (1.331)^(1/3) - 1 = 10%
    assert R.irr_flows({"inv": 100, "cf1": 0, "cf2": 0, "cf3": 133.1}) == pytest.approx(10.0, abs=1e-6)


def test_annuity_payment_textbook():
    # 100 000 at 12% nominal (1% a month) over 60 months: 2 224.44
    assert R.annuity_monthly_payment({"P": 100_000, "rate": 12, "n": 60}) == pytest.approx(2224.44, abs=0.01)


def test_annuity_solved_for_n():
    # paying 2 225 (just above the 60-month payment of 2 224.44) repays in 60 months, the last one smaller
    assert R.loan_months_to_repay({"P": 100_000, "rate": 12, "A": 2225}) == 60
    # closed form n = -ln(1 - P i / A) / ln(1 + i) = -ln(2/3) / ln(1.01) = 40.75 -> 41 months
    assert R.loan_months_to_repay({"P": 100_000, "rate": 12, "A": 3000}) == 41


def test_annuity_solved_for_n_never_repaid():
    with pytest.raises(ValueError):
        R.loan_months_to_repay({"P": 100_000, "rate": 12, "A": 1000})  # payment = first month's interest


def test_balance_after_k_matches_remaining_annuity():
    p = {"P": 1_000_000, "rate": 18, "n": 36, "k": 12}
    a = R.annuity_payment(1_000_000, 18, 36)
    # remaining balance = PV of the 24 remaining payments
    i = 0.015
    pv_rest = a * (1 - (1 + i) ** -24) / i
    assert R.loan_outstanding_after_k(p) == pytest.approx(pv_rest, rel=1e-12)


def test_bond_price_textbook():
    # face 1 000, 10% annual coupon, 5 years, YTM 12% -> 927.90
    assert R.bond_price({"face": 1000, "cr": 10, "ytm": 12, "n": 5}) == pytest.approx(927.90, abs=0.005)
    # coupon = yield -> par
    assert R.bond_price({"face": 1000, "cr": 12, "ytm": 12, "n": 4}) == pytest.approx(1000, abs=1e-9)


def test_progressive_iit():
    # MRP 4 000: threshold 8 500 MRP = 34 000 000; 40 000 000 -> 10% of 34m + 15% of 6m
    assert R.iit_progressive_annual({"inc": 40_000_000, "mrp": 4000}) == pytest.approx(4_300_000)
    # at the threshold, inclusive: all at 10%
    assert R.iit_progressive_annual({"inc": 34_000_000, "mrp": 4000}) == pytest.approx(3_400_000)


def test_dividend_cap():
    # MRP 4 000: cap 230 000 MRP = 920 000 000
    above = {"shares": 1_000_000, "dps": 1000, "mrp": 4000}  # 1 000 000 000
    assert R.dividend_withholding(above) == pytest.approx(0.05 * 920e6 + 0.15 * 80e6)  # 58 000 000
    below = {"shares": 500_000, "dps": 1000, "mrp": 4000}  # 500 000 000
    assert R.dividend_withholding(below) == pytest.approx(25_000_000)
    at_cap = {"shares": 920_000, "dps": 1000, "mrp": 4000}
    assert R.dividend_withholding(at_cap) == pytest.approx(46_000_000)


def test_gordon_and_fisher():
    assert R.gordon_share_value({"d0": 2, "g": 5, "k": 10}) == pytest.approx(42.0)
    assert R.real_rate({"nom": 12, "infl": 8}) == pytest.approx((1.12 / 1.08 - 1) * 100)
    assert R.inflation_required_nominal({"real": 3, "infl": 10}) == pytest.approx(13.3)


def test_simulated_deposit_and_pension_match_closed_form():
    p = {"P": 1_000_000, "rate": 12, "k": 6, "T": 500_000, "months": 12}
    want = 1_000_000 * 1.01 ** 12 + 500_000 * 1.01 ** 6
    assert R.deposit_topup_midterm(p) == pytest.approx(want, rel=1e-12)
    fv = R.pension_fv_monthly({"s": 100_000, "r": 12, "years": 1})
    assert fv == pytest.approx(10_000 * (1.01 ** 12 - 1) / 0.01, rel=1e-12)


def test_declining_balance_and_syd():
    assert R.db_dep_year_k({"cost": 1000, "d": 20, "k": 3}) == pytest.approx(1000 * 0.8 ** 2 * 0.2)
    # SYD, life 5: year 1 gets 5/15
    assert R.sum_of_years_dep({"cost": 1600, "res": 100, "life": 5, "k": 1}) == pytest.approx(500)


def test_payback_rules():
    p = {"inv": 100, "cf1": 40, "cf2": 40, "cf3": 40, "cf4": 40, "cf5": 40}
    assert R.simple_payback(p) == pytest.approx(2.5)
    d = dict(p, rate=10)  # discounted cumulative: -63.6, -30.6, -0.5, 26.8 -> year 4
    assert R.discounted_payback(d) == 4
    with pytest.raises(ValueError):
        R.discounted_payback(dict(p, cf1=1, cf2=1, cf3=1, cf4=1, cf5=1, rate=10))


# ------------------------------------------------------------------ rounding and parsing


def test_round_half_up():
    assert R.round_half_up(2.5, 0) == 3
    assert R.round_half_up(8.605, 2) == 8.61  # 8.6049999... in binary
    assert R.round_half_up(1.005, 2) == 1.01
    assert R.round_half_up(-2.5, 0) == -3
    assert R.round_half_up(0.8349599, 2) == 0.83


def test_numbers_in():
    assert R.numbers_in("салым – 1 200 000 теңге, 14,5%; 3 жыл") == [1200000.0, 14.5, 3.0]
    assert R.numbers_in("1 266 млрд") == [1266.0]


def test_step_checker_catches_wrong_result():
    ok = "ROE = 177,2 / 1 266 × 100% ≈ 14,00%."
    assert A.check_steps([ok]) == []
    assert A.check_steps([ok.replace("14,00", "14,30")])
    # a percent operand is one value: 105 / 12% = 875
    assert A.check_steps(["Құны: 105 / 12% = 875 теңге."]) == []
    # display rounding of an operand is allowed: i shown at 6 decimals, raised to the 60th power
    assert A.check_steps(["(1 + 0,011667)^60 ≈ 2,005149."]) == []


# ------------------------------------------------------------------ the whole set


@pytest.fixture(scope="module")
def rows():
    import generate

    return generate.generate()


def test_every_template_has_an_audit_formula():
    import yaml

    ids = {t["id"] for t in yaml.safe_load(R.TEMPLATES.read_text(encoding="utf-8"))["templates"]}
    assert len(ids) == 85
    assert ids <= set(R.F)


def test_independent_recompute_matches_all(rows):
    results = R.run(rows)
    bad = [r for r in results if r["status"] != "match" or r["problems"]]
    assert not bad, bad[:5]


def test_recompute_detects_a_changed_input(rows):
    r = copy.deepcopy(next(x for x in rows if x["template_id"] == "bank_roe_avg_equity"))
    r["params"]["ni"] += 1
    t = next(t for t in A.yaml.safe_load(R.TEMPLATES.read_text(encoding="utf-8"))["templates"] if t["id"] == r["template_id"])
    res = R.check_record(t, r)
    assert res["status"] == "mismatch"
    assert any("not in question" in p for p in res["problems"])


def test_consistency_checks(rows):
    import yaml

    templates = yaml.safe_load(A.TEMPLATES.read_text(encoding="utf-8"))["templates"]
    res = A.run(rows, templates, leak=False)
    for check in ("layout", "given_in_question", "answer_line", "step_arithmetic", "rounding_sentence",
                  "unit_fixed", "range", "tolerance", "duplicates"):
        assert not res["flags"].get(check), (check, res["flags"][check][:3])
    assert res["split_notes"] == []
    assert not [n for n in res["const_notes"] if n.startswith("solvers.py")]
    # AUDIT.md: the 7 display ties (M1) were fixed in generate.py; the 3 negative cash conversion
    # cycles are realistic and stay
    assert not res["flags"].get("last_step")
    assert len(res["flags"].get("realism", [])) == 3
