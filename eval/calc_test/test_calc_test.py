"""Checks of the new calculation test. Run: uv run --project datasets pytest eval/calc_test

Do not open or run this in a session that writes the v2 training data: a failure prints questions."""

from __future__ import annotations

import hashlib
import json
import re
from collections import Counter

import pytest
import yaml

import build as b
import style
from calculator import calculate

ITEMS = b.build()
TYPES = yaml.safe_load((b.REPO / "datasets" / "v2_types.yaml").read_text(encoding="utf-8"))["new_test"]
BY_TYPE = {t["id"]: [i for i in ITEMS if i["type"] == t["id"]] for t in TYPES}


def params(type_id):
    return [i["params"] for i in BY_TYPE[type_id]]


def test_frozen_file_has_not_changed():
    want = (b.HERE / "items.sha256").read_text().split()[0]
    assert want == "6acaa1febf9e3f6b3a556e15c6244dcf2c89e606e809e12cd6a8f5527a9715a0"
    assert hashlib.sha256(b.OUT.read_bytes()).hexdigest() == want


def test_matches_the_approved_list():
    assert len(ITEMS) == 100 and len({i["question"] for i in ITEMS}) == 100
    assert {i["type"] for i in ITEMS} == set(BY_TYPE)
    for t in TYPES:
        assert len(BY_TYPE[t["id"]]) == t["questions"] == 5
        assert {i["difficulty"] for i in BY_TYPE[t["id"]]} == {t["difficulty"]}


def test_build_is_repeatable_and_saved_file_is_current():
    assert b.build() == ITEMS
    assert [json.loads(x) for x in b.OUT.read_text(encoding="utf-8").splitlines()] == ITEMS


@pytest.mark.parametrize("type_id, values, want", [
    ("capm_required_return", dict(rf=10, rm=15, beta=1.2), 16),
    ("sharpe_ratio", dict(rp=20, rf=12, sd=16), 0.5),
    ("expected_credit_loss", dict(ead=200, pd=5, lgd=40), 4),
    ("cross_rate", dict(eur=600, usd=500), 1.2),
    ("bond_price_change_duration", dict(dir=1, md=4, dy=0.5, price=1000), -20),
    ("alcohol_excise", dict(litres=1000, s=40, rate=3000), 1_200_000),
    ("forward_exchange_rate", dict(spot=500, rk=16, ru=4, m=6), 500 * 1.08 / 1.02),
    ("economic_order_quantity", dict(d=10000, k=5000, h=100), 1000),
    ("underinsurance_payout", dict(si=30e6, v=40e6, loss=8e6, f=100_000), 5_900_000),
    ("max_extra_loan_payment", dict(inc=600_000, cap=50, a=100_000, b=50_000), 150_000),
    ("fifo_cogs", dict(q1=10, p1=100, q2=20, p2=110, q3=30, p3=120, sold=35), 1000 + 2200 + 600),
    ("rights_issue_price", dict(n=4, p=1000, s=800), 960),
    ("basket_price_index", dict(q1=10, q2=5, q3=1, a1=100, a2=200, a3=2000, b1=110, b2=220, b3=2200), 110),
    ("impairment_loss", dict(bv=100, viu=80, fv=90, c=4), 14),
    ("impairment_loss", dict(bv=100, viu=88, fv=90, c=4), 12),
    ("macaulay_duration", dict(face=1000, cr=10, y=10), 1 + 1 / 1.1 + 1 / 1.21),   # a bond at par
    ("two_asset_portfolio_risk", dict(a=5, b=5, sa=30, sb=10, rho=1), 20),
    ("two_asset_portfolio_risk", dict(a=5, b=5, sa=30, sb=10, rho=-1), 10),
    ("economic_value_added", dict(ebit=500, t=20, cap=2000, k=15), 100),
    ("operating_cash_flow", dict(ni=100, dep=20, r0=50, r1=60, i0=40, i1=35, p0=30, p1=37), 122),
    ("liquidity_coverage_ratio", dict(hq=300, out=400, inn=200), 150),
    ("liquidity_coverage_ratio", dict(hq=150, out=400, inn=390), 150),   # inflows capped at 300
    ("margin_call_price", dict(p=1000, own=50, mm=20), 625),
])
def test_solvers_on_hand_checked_cases(type_id, values, want):
    assert b.SOLVERS[type_id](values) == pytest.approx(want, rel=1e-12)


@pytest.mark.parametrize("item", ITEMS, ids=[i["id"] for i in ITEMS])
def test_item(item):
    for line in item["calc"]:
        if not line["pick"]:
            assert b.show(calculate(line["expr"])) == line["result"]
    assert float(item["calc"][-1]["result"]) == pytest.approx(item["answer"], abs=item["tolerance"])
    assert not re.search(r"\d \d", item["answer_text"])      # no spaces between digits in the answer
    q = item["question"]
    assert not re.search(r"[{}]|\bnan\b", q)
    assert not style.MIXED_SCRIPT.search(q) and not style.NUMBER_SUFFIX.search(q)
    assert not [w for w in style.AVOID if w in q.lower()]
    assert all(len(s.split()) <= style.MAX_WORDS for s in style.SENTENCE.findall(q))
    round_sentence = {t["id"]: t.get("round_sentence", True) for t in b.g.load_templates(b.TEMPLATES)}[item["type"]]
    assert style.rounding_ok(q, item["round"], round_sentence)


def test_both_sides_of_every_rule_are_asked():
    capped = [p["inn"] > 0.75 * p["out"] for p in params("liquidity_coverage_ratio")]
    use = [p["viu"] > p["fv"] - p["c"] for p in params("impairment_loss")]
    up = [p["dir"] > 0 for p in params("bond_price_change_duration")]
    positive = [i["answer"] > 0 for i in BY_TYPE["economic_value_added"]]
    for name, sides in {"LCR cap": capped, "impairment": use, "yield up": up, "EVA": positive}.items():
        assert min(Counter(sides).get(True, 0), Counter(sides).get(False, 0)) >= 2, (name, sides)


def test_words_of_every_type_are_in_v2_types():
    """The word check of the v2 training data (datasets/v2_types.yaml) knows every question here."""
    missed = [i["id"] + " " + i["type"] for t in TYPES for i in BY_TYPE[t["id"]]
              if not re.search("|".join(t["markers"]), i["question"], re.I)]
    assert missed == []
