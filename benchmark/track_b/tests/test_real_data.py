"""Checks on real_data.yaml: citations, blocklist, figures match the source tables."""

import re
from pathlib import Path

import pytest
import yaml

import generate as g
from solvers import SOLVER_ROUND, SOLVERS

BENCHMARK = Path(__file__).resolve().parents[2]
ENTRIES = g.load_real_data()
SOURCES = {s["id"] for s in yaml.safe_load((BENCHMARK / "sources/sources.yaml").read_text(encoding="utf-8"))["sources"]}
BLOCKLIST = {
    d["source_id"]
    for d in yaml.safe_load((BENCHMARK / "sources/benchmark_blocklist.yaml").read_text(encoding="utf-8"))["documents"]
}


def parse_cell(text: str) -> float:
    """'126 434' / '401.511.786' (thousands) / '7,43%' (decimal comma) -> number."""
    t = text.replace("%", "").replace(" ", " ").strip()
    if "," in t:
        return float(t.replace(" ", "").replace(".", "").replace(",", "."))
    return float(re.sub(r"[ .]", "", t))


def test_about_twenty_entries():
    assert 15 <= len(ENTRIES) <= 25
    assert len({e["id"] for e in ENTRIES}) == len(ENTRIES)


@pytest.mark.parametrize("e", ENTRIES, ids=[e["id"] for e in ENTRIES])
def test_entry(e):
    assert e["solver"] in SOLVERS
    assert e["topic"] in g.TOPICS and e["difficulty"] in g.DIFFICULTY_SHARE
    assert e["source_id"] in SOURCES
    assert e["source_id"] in BLOCKLIST, "add the document to sources/benchmark_blocklist.yaml"
    assert e["table"].startswith(f"out/{e['source_id']}/kk.tables/p{e['page']}_")
    assert set(e["csv_values"]) == set(e["params"])
    for name, cell in e["csv_values"].items():
        assert parse_cell(cell) == pytest.approx(e["params"][name]), name
    assert set(g.checks.placeholders(e["question"])) == set(e["params"])


@pytest.mark.parametrize("e", ENTRIES, ids=[e["id"] for e in ENTRIES])
def test_figures_appear_in_extracted_table(e):
    csv = BENCHMARK / "extract" / e["table"]
    if not csv.exists():
        pytest.skip("extract/out/ not built (gitignored); run extract/extract.py")
    text = csv.read_text(encoding="utf-8")
    for name, cell in e["csv_values"].items():
        assert cell in text, (name, cell)


def test_real_items_render_and_pass_checks():
    items = g.real_items(301, [])
    assert len(items) == len(ENTRIES)
    for item, e in zip(items, ENTRIES):
        assert item["needs_manual_check"] is (not e.get("pdf_checked"))
        assert item["source"] == f"{e['source_id']} p.{e['page']}"
        assert item["round"] == SOLVER_ROUND[e["solver"]]


def test_every_real_entry_checked_against_pdf():
    """Frozen benchmark: every real-data figure was compared with its PDF page."""
    assert all(e.get("pdf_checked") for e in ENTRIES)
