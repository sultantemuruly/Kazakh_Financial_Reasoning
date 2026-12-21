"""dataset2: solvers on hand-checked cases, rounding, rendering, style and the Track B leak check.

The full dataset is generated in memory once per test session (2 550 examples: 30 fills per template since 2026-12-21), so the leak
and style tests run on exactly what generate.py writes.
"""

from __future__ import annotations

import math
import os
import random
import re
import subprocess
import sys
import warnings
from pathlib import Path

import pytest

import generate as g
import leak_check as lc
import style
from numfmt import format_answer, format_number, round_half_up, rounded_float, tolerance_for
from solvers import CONSTANTS, SOLVERS

TEMPLATES = g.load_templates()
BY_ID = {t["id"]: t for t in TEMPLATES}


@pytest.fixture(scope="session")
def rows():
    return g.generate()


# ------------------------------------------------------------------ rounding and formatting


@pytest.mark.parametrize(
    "x, d, want",
    [
        (2.5, 0, "3"),
        (3.5, 0, "4"),
        (-2.5, 0, "-3"),
        (0.125, 2, "0.13"),
        (1.005, 2, "1.01"),  # binary 1.00499999..., repr is 1.005
        (1.015 * 1.07 * 100 - 100, 2, "8.61"),  # 8.605 exactly in decimal, 8.6049999... in float
        (22.555, 2, "22.56"),
        (1234.5, -1, "1.23E+3"),
        (7, 0, "7"),
    ],
)
def test_round_half_up(x, d, want):
    assert str(round_half_up(x, d)) == want


def test_builtin_round_is_not_half_up():
    # the reason round_half_up exists (style guide §5.5)
    assert round(2.5) == 2 and rounded_float(2.5, 0) == 3


def test_format_number():
    assert format_number(1234567.891, 2) == "1 234 567,89"
    assert format_number(-0.001, 2) == "0,00"
    assert format_number(-63.6145, 2) == "-63,61"
    assert format_number(999.5, 0) == "1 000"


def test_format_answer_and_tolerance():
    assert format_answer(15.0, 1, "%") == "15,0%"
    assert format_answer(1.4, 2, "ratio") == "1,40"
    assert format_answer(173327.0, 0, "теңге") == "173 327 теңге"
    assert tolerance_for(0) == 0.5 and tolerance_for(2) == 0.005


# ------------------------------------------------------------------ solvers, hand-checked


def ans(name, **p):
    return SOLVERS[name](p)[0]


HAND = [
    # 1 000 000 at 12% for 12 months: textbook annuity 88 848,79
    ("annuity_monthly_payment", dict(P=1_000_000, rate=12, n=12), 88_848.79, 0.01),
    # 1 160 gross with 16% VAT inside: 160
    ("vat_inside_gross_price", dict(gross=1160), 160, 1e-9),
    # −100, 10, 10, 110 has IRR 10%
    ("irr_flows", dict(inv=100, cf1=10, cf2=10, cf3=110), 10.0, 1e-6),
    # 12% compounded monthly: (1.01)^12 − 1 = 12,6825%
    ("nominal_to_effective_rate", dict(rate=12, m=12), 12.682503, 1e-6),
    # 3 × 50 at 10% minus 100: 50 × 2,486852 − 100
    ("npv_flows_3y", dict(inv=100, cf1=50, cf2=50, cf3=50, rate=10), 24.342600, 1e-6),
    # 8 500 MRP × 4 000 = 34 000 000 at 10%, 6 000 000 above at 15%
    ("iit_progressive_annual", dict(inc=40_000_000, mrp=4000), 4_300_000, 1e-6),
    # net 81 000 = gross × 0,9 × 0,9
    ("net_to_gross_salary", dict(net=81_000), 100_000, 1e-6),
    # 13 values 1300, 1290, ..., 1180: average 1240, tax 1,5% = 18,6
    ("property_tax_avg_value", dict(bv0=1300, annual_dep=120), 18.6, 1e-9),
    # 1000 × 0,8² = 640 at the start of year 3; 20% of it
    ("db_dep_year_k", dict(cost=1000, d=20, k=3), 128, 1e-9),
    # (130 − 10) / 60 = 2 a month; 30 months: 130 − 60
    ("sl_book_value", dict(cost=130, res=10, life=5, months=30), 70, 1e-9),
    # D1 = 105, k − g = 10%
    ("gordon_share_value", dict(d0=100, g=5, k=15), 1050, 1e-9),
    # 15.01 to 15.04 is 90 days in 30/360; 360 000 × 10% × 90 / 360
    ("deposit_days_30_360", dict(P=360_000, rate=10, d1=15, m1=1, d2=15, m2=4), 9000, 1e-9),
    # coupon = yield: price at par
    ("bond_price", dict(face=1000, cr=10, ytm=10, n=3), 1000, 1e-9),
    # 40 a year: 100 is reached half-way through year 3
    ("simple_payback", dict(inv=100, cf1=40, cf2=40, cf3=40, cf4=40, cf5=40), 2.5, 1e-9),
    # 100 -> 121 in 2 years: 10%
    ("deposit_required_rate", dict(P=100, goal=121, years=2), 10, 1e-9),
    # 1,1025 / 1,05 = 1,05
    ("real_rate", dict(nom=10.25, infl=5), 5, 1e-9),
    # 1 000 000 at 12% with the rounded-up payment is repaid in 12 months
    ("loan_months_to_repay", dict(P=1_000_000, rate=12, A=88_848.79), 12, 0),
    # 60/40 at 15% and 10% × (1 − 20%): 0,6 × 15 + 0,4 × 8
    ("wacc", dict(E=600, D=400, ke=15, kd=10), 12.2, 1e-9),
    # dividends under the cap: 1 000 000 at 5%
    ("dividend_withholding", dict(shares=1000, dps=1000, mrp=4000), 50_000, 1e-9),
    # dividends above the cap: 230 000 × 4 000 = 920 000 000 at 5%, 80 000 000 above at 15%
    ("dividend_withholding", dict(shares=1_000_000, dps=1000, mrp=4000), 46_000_000 + 12_000_000, 1e-9),
    # VAT 16%: 100 000 sales, 60 000 purchases -> 6 400
    ("vat_payable_period", dict(sales=100_000, purch=60_000), 6400, 1e-9),
]


@pytest.mark.parametrize("name, params, want, tol", HAND, ids=[h[0] for h in HAND])
def test_solver_hand_checked(name, params, want, tol):
    assert ans(name, **params) == pytest.approx(want, abs=tol)


def test_rates_are_the_2026_ones():
    # Tax Code 2026 and Social Code; see the comments in solvers.py for articles
    assert CONSTANTS["vat_rate"] == 16
    assert CONSTANTS["cit_rate"] == 20
    assert CONSTANTS["iit_rate"] == 10 and CONSTANTS["iit_high_rate"] == 15
    assert CONSTANTS["iit_threshold_mrp"] == 8500
    assert CONSTANTS["pension_rate"] == 10
    assert CONSTANTS["employer_pension_rate"] == 3.5
    assert CONSTANTS["dividend_rate"] == 5 and CONSTANTS["dividend_high_rate"] == 15
    assert CONSTANTS["dividend_cap_mrp"] == 230_000


# ------------------------------------------------------------------ templates


def test_template_inventory():
    assert len(TEMPLATES) == 85
    assert len({t["id"] for t in TEMPLATES}) == 85
    assert sum(t["skill"] == "seen" for t in TEMPLATES) == 42
    assert sum(t["skill"] == "new" for t in TEMPLATES) == 43
    assert sum(t["kind"] == "variant" for t in TEMPLATES) == 12
    for t in TEMPLATES:
        assert len(t["wordings"]) == 3, t["id"]
        assert t["id"] in SOLVERS, t["id"]
        assert t["difficulty"] in {"easy", "medium", "hard"}, t["id"]


def _extreme_values(tpl: dict, which: str) -> dict:
    values = {}
    for name, spec in (tpl.get("vars") or {}).items():
        if "choices" in spec:
            values[name] = spec["choices"][0 if which == "min" else -1 if which == "max" else len(spec["choices"]) // 2]
            continue
        lo, hi, step = spec["min"], spec["max"], spec["step"]
        k = {"min": 0, "max": round((hi - lo) / step), "mid": round((hi - lo) / step) // 2}[which]
        dec = g.decimals_of(step)
        v = rounded_float(lo + k * step, dec)
        values[name] = int(v) if dec == 0 else v
    return g.add_derived(tpl, values)


@pytest.mark.parametrize("tpl", TEMPLATES, ids=[t["id"] for t in TEMPLATES])
def test_template_renders_at_min_mid_max(tpl):
    """Every wording renders at the edges and middle of the grid, unless the solver or a
    template check rejects that point (then the sampler would never pick it either)."""
    rendered = 0
    for which in ("min", "mid", "max"):
        try:
            values = _extreme_values(tpl, which)
            raw, steps = g.solve(tpl, values)
        except (ValueError, ZeroDivisionError, OverflowError):
            continue
        if not math.isfinite(raw) or not g.checks_pass(tpl, values, rounded_float(raw, tpl["round"]), steps):
            continue
        for w in range(3):
            ex = g.make_example(tpl, w, values)
            ex["id"] = "test"
            errors, _ = style.check_example(ex)
            assert not errors, (which, w, errors)
            rendered += 1
    # at least the sampler must find valid points
    ex = g.make_example(tpl, 0, g.sample_valid(tpl, random.Random(0), set()))
    assert not style.check_example({**ex, "id": "test"})[0]


def test_steps_reach_the_answer(rows):
    """The last value computed in the solution equals the answer before rounding, except in
    the two templates whose last step is a check of the result."""
    check_last = {"deposit_years_to_goal", "net_to_gross_salary"}
    for r in rows:
        tpl = BY_ID[r["template_id"]]
        if r["template_id"] in check_last:
            continue
        names = [n for n in re.findall(r"\{=?([A-Za-z_]\w*)(?::\d)?\}", tpl["steps"][-1]) if n in r["steps"]]
        assert names, r["template_id"]
        last = r["steps"][names[-1]]
        want = rounded_float(last, r["round"]) if r["round_sentence"] else last
        assert want == pytest.approx(r["answer"], abs=1e-9), (r["id"], r["template_id"])
        assert r["solution"].rstrip().endswith(f"**Жауабы:** {r['answer_text']}.")


def test_generation_is_deterministic_and_split(rows):
    again = g.generate(templates=TEMPLATES[:5])
    first = [r for r in rows if r["template_id"] in {t["id"] for t in TEMPLATES[:5]}]
    assert [r["question"] for r in again] == [r["question"] for r in first]
    assert g.FILLS == 30 and g.DEV_PER_TEMPLATE == 2  # cut from 40 fills on 2026-12-21 to match dataset1
    assert len(rows) == 85 * g.FILLS == 2550
    dev = [r for r in rows if r["split"] == "dev"]
    assert len(dev) == 85 * g.DEV_PER_TEMPLATE == 170
    assert len({r["question"] for r in rows}) == len(rows)


def test_full_output_is_byte_identical(tmp_path):
    """Two separate runs of generate.py, with different hash seeds, write identical files.
    Protects the release: anyone can rebuild exactly the published dataset2."""
    script = Path(g.__file__)
    digests = []
    for run, hashseed in (("a", "1"), ("b", "4242")):
        out = tmp_path / run
        env = {**os.environ, "PYTHONHASHSEED": hashseed}
        subprocess.run([sys.executable, str(script), "--out", str(out)], check=True, env=env,
                       capture_output=True, cwd=script.parent.parent)
        digests.append({name: (out / name).read_bytes() for name in ("dataset2.jsonl", "train.jsonl", "dev.jsonl")})
    assert digests[0].keys() == digests[1].keys()
    for name in digests[0]:
        assert digests[0][name] == digests[1][name], name
    assert digests[0]["dataset2.jsonl"].count(b"\n") == 85 * g.FILLS


def test_no_lender_or_issuer_names(rows):
    banned = ["otbasy", "«отбасы", "отбасы банкі", "halyk", "халық банк", "kaztransoil", "қазтрансойл", "ұжзқ", "бжзф", "enpf"]
    for r in rows:
        low = (r["question"] + r["solution"]).lower()
        assert not any(b in low for b in banned), r["id"]


# ------------------------------------------------------------------ style and leak check


def test_style(rows):
    """Errors fail; style-guide warnings are reported, not failed."""
    err, warn, examples = style.check_rows(rows)
    for (tid, msg), n in sorted(warn.items()):
        warnings.warn(f"{tid}: {msg} ×{n} (e.g. {examples[(tid, msg)]})")
    assert not err, dict(err)


def test_normalize():
    t = "Банк 1 200,5 млн теңге алды; {x}-жылы. Жауапты пайызбен беріп, жүздік үлеске дейін дөңгелектеңіз."
    assert lc.normalize(t) == "банк 0 млн теңге алды 0 жылы"


def test_leak_check_flags_a_copy():
    docs = lc.track_b_docs()
    index = lc.TrackBIndex(docs)
    copied = docs[0][2]
    assert index.check(copied)["flagged"]
    assert index.check("Бұл мәтін Track B-да жоқ, мүлде басқа сөйлем.")["flagged"] is False


def test_leak_check_passes_on_full_output(rows):
    result = lc.check_rows(rows)
    flagged = {tid: t["flagged"] for tid, t in result.items() if t["flagged"]}
    assert not flagged, flagged
    worst = max(max(t["q_jaccard"], t["s_jaccard"]) for t in result.values())
    assert worst < lc.JACCARD_MAX


def test_prepay_answer_matches_month_by_month_schedule(rows):
    """loan_prepay_interest_saved: the stated term m2 and the saved interest agree with a
    month-by-month schedule after the (rounded-up) prepayment X."""
    checked = 0
    for r in rows:
        if r["template_id"] != "loan_prepay_interest_saved":
            continue
        p = r["params"]
        i = p["rate"] / 1200
        a = p["P"] * i / (1 - (1 + i) ** -p["n"])
        bal = p["P"]
        for _ in range(p["k"]):
            bal = bal * (1 + i) - a
        interest_without = a * (p["n"] - p["k"]) - bal
        b2, interest_with, months = bal - p["X"], 0.0, 0
        while b2 > 1e-6:
            interest = b2 * i
            pay = min(a, b2 + interest)
            b2 += interest - pay
            interest_with += interest
            months += 1
        assert months == p["m2"], r["id"]
        assert abs(interest_without - interest_with - r["answer"]) <= 0.5, r["id"]
        checked += 1
    assert checked == g.FILLS  # every fill of the template


# ------------------------------------------------------------------ audit fixes (2026-12-21)


def test_tie_safe_digits():
    # 0.834960 at 4 decimals shows «0,8350», a tie that reads as 0,84; the answer is 0,83
    assert g.tie_safe_digits(0.8349606, 4, (0.8349606, 2)) == 5
    # no misleading tie: keep the template's decimals
    assert g.tie_safe_digits(0.8361, 4, (0.8361, 2)) == 4
    # a value that is not the answer is never touched
    assert g.tie_safe_digits(0.8349606, 4, (1.5, 2)) == 4
    assert g.tie_safe_digits(0.8349606, 4, None) == 4
    # a true tie stays: 2.115 exactly rounds up to 2.12, as shown
    assert g.tie_safe_digits(2.115, 4, (2.115, 2)) == 4


def test_last_step_never_shows_a_misleading_tie(rows):
    """The shown final value must round (half up) to the stored answer."""
    num = re.compile(r"(-?(?:\d{1,3}(?: \d{3})+|\d+)(?:,\d+)?)")
    for r in rows:
        steps = r["solution"].split("**Шешуі:**\n")[1].split("\n\n**Жауабы")[0].split("\n")
        if r["template_id"] == "net_to_gross_salary" or not r["round_sentence"]:
            continue  # a check step that gives back the net salary; or a whole number by construction
        last = re.sub(r"^\d+-қадам\. ", "", steps[-1])
        parts = re.split(r"\s[=≈]\s", last)
        # the value after the last «=»/«≈»; with no sign, the last number of the step («… 92 ай.»)
        found = num.findall(parts[-1])
        shown_text = found[0] if len(parts) > 1 else found[-1]
        shown = float(shown_text.replace(" ", "").replace(",", "."))
        assert float(round_half_up(shown, r["round"])) == abs(r["answer"]) or \
            float(round_half_up(shown, r["round"])) == r["answer"], (r["id"], steps[-1])


def test_cost_volume_templates_are_at_business_scale(rows):
    for r in rows:
        p = r["params"]
        if r["template_id"] == "break_even_units":
            assert 2000 <= p["price"] <= 20000 and r["answer"] <= 1500 and p["fc"] <= 20_000_000, r["id"]
        if r["template_id"] == "target_profit_units":
            assert 10000 <= p["price"] <= 50000 and r["answer"] <= 900, r["id"]
            assert p["fc"] <= 20_000_000 and p["target"] <= 20_000_000, r["id"]
    w2 = BY_ID["target_profit_units"]["wordings"][2]
    assert "күртеше" in w2 and "түскі ас" not in w2
