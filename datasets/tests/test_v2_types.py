"""The held-out and new-test types (v2_types.yaml) stay out of the v2 training data."""

from __future__ import annotations

import re
from collections import Counter
from pathlib import Path

import pytest
import yaml

import generate as g

TYPES = yaml.safe_load((Path(__file__).parent.parent / "v2_types.yaml").read_text(encoding="utf-8"))
HELD_OUT = {t["id"]: t for t in TYPES["held_out"]}
NEW_TEST = {t["id"]: t for t in TYPES["new_test"]}
FORBIDDEN = HELD_OUT | NEW_TEST
MARKERS = {tid: re.compile("|".join(t["markers"]), re.I) for tid, t in FORBIDDEN.items()}
V1 = {t["id"]: t for t in g.load_templates()}


def forbidden_in(row: dict) -> set[str]:
    """Forbidden types a row belongs to: by template, by solver (a renamed template or a contrast
    pair), or by the words of its question and solution."""
    named = {row["template_id"], row["solver"]} & set(FORBIDDEN)
    text = row["question"] + "\n" + row["solution"]
    return named | {tid for tid, marker in MARKERS.items() if marker.search(text)}


@pytest.fixture(scope="module")
def v1_rows():
    return [{**r, "solver": r["template_id"]} for r in g.generate()]


def test_held_out_list():
    assert len(TYPES["held_out"]) == len(HELD_OUT) == 8
    assert Counter(t["difficulty"] for t in HELD_OUT.values()) == {"easy": 3, "medium": 4, "hard": 1}
    for tid, t in HELD_OUT.items():
        assert V1[tid]["track_b_family"] is None, tid
        assert (V1[tid]["difficulty"], V1[tid]["area"]) == (t["difficulty"], t["area"]), tid


def test_new_test_list():
    assert len(TYPES["new_test"]) == len(NEW_TEST) == 20
    assert not set(NEW_TEST) & set(V1)
    count = Counter()
    for t in NEW_TEST.values():
        count[t["difficulty"]] += t["questions"]
    assert count == {"easy": 30, "medium": 40, "hard": 30}


def test_words_find_held_out_types_and_nothing_else(v1_rows):
    """On v1: every held-out row is found by its words alone, and no other row is."""
    for r in v1_rows:
        found = forbidden_in({**r, "template_id": "renamed", "solver": "renamed"})
        if r["template_id"] in HELD_OUT:
            assert r["template_id"] in found, r["id"]
        else:
            assert not found, (r["id"], r["template_id"], found)


def test_check_finds_a_renamed_type_by_its_solver():
    row = {"template_id": "pair_yield_a", "solver": "wacc", "question": "", "solution": ""}
    assert forbidden_in(row) == {"wacc"}
    assert forbidden_in({**row, "solver": "bank_roa"}) == set()


def test_v2_training_data_has_no_forbidden_type(v2_rows):
    assert {r["id"]: found for r in v2_rows if (found := forbidden_in(r))} == {}
