"""Checks on select.py: one decision per item, determinism, caps, and items.jsonl in sync."""

import importlib.util
from collections import Counter, defaultdict
from pathlib import Path

import pytest

# `import select` gives Python's built-in module, so load track_b/select.py by path.
_PATH = Path(__file__).resolve().parents[1] / "select.py"
_spec = importlib.util.spec_from_file_location("track_b_select", _PATH)
sel = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(sel)

DECISIONS = {"keep", "drop_major", "drop_cap", "drop_other"}
OPTIONS = [(6, None, None), (8, None, None), (6, 5, 8)]


def _strip(items):
    """The candidate pool as generate.py wrote it (selection fields removed)."""
    return [{k: v for k, v in i.items() if k not in ("selection", "selection_reason")} | {"split": None}
            for i in items]


@pytest.fixture(scope="module")
def pool():
    return _strip(sel.load())


@pytest.mark.parametrize("opt", OPTIONS)
def test_every_item_gets_one_decision(pool, opt):
    dec = sel.select(pool, *opt[:1], sel.SEED, *opt[1:])
    assert set(dec) == {i["id"] for i in pool}
    assert {d for d, _ in dec.values()} <= DECISIONS
    assert all(r.strip() and "\n" not in r for _, r in dec.values())
    c = Counter(d for d, _ in dec.values())
    assert sum(c.values()) == len(pool)
    assert c["drop_major"] == len(sel.MAJOR)


@pytest.mark.parametrize("opt", OPTIONS)
def test_selection_is_deterministic(pool, opt):
    a = sel.select(pool, opt[0], sel.SEED, opt[1], opt[2])
    b = sel.select(list(reversed(pool)), opt[0], sel.SEED, opt[1], opt[2])
    assert a == b


@pytest.mark.parametrize("opt", OPTIONS)
def test_caps_and_floors(pool, opt):
    n, n_easy, n_hard = opt
    dec = sel.select(pool, n, sel.SEED, n_easy, n_hard)
    groups = defaultdict(list)
    for i in pool:
        if i["id"] not in sel.MAJOR:
            groups[sel.group_of(i)].append(i)
    for name, g in groups.items():
        kept = [i for i in g if dec[i["id"]][0] == "keep"]
        if name == sel.REAL:
            assert len(kept) == len(g)  # real-data items are never capped
            continue
        cap = sel.group_cap(g, n, n_easy, n_hard)
        assert len(kept) == min(cap, len(g)), name  # never below the survivors when fewer than the cap


def test_major_items_and_near_duplicates(pool):
    dec = sel.select(pool, 6, sel.SEED, 5, 8)
    for i in sel.MAJOR:
        assert dec[i][0] == "drop_major"
    for s in sel.NEAR_DUPLICATES:
        assert sum(dec[i][0] == "keep" for i in s) <= 1


def test_apply_sets_split_only_on_kept(pool):
    dec = sel.select(pool, 6, sel.SEED, 5, 8)
    out = sel.apply(pool, dec)
    assert [i["id"] for i in out] == [i["id"] for i in pool]
    for i in out:
        assert (i["split"] == "test") == (i["selection"] == "keep")
        assert {k: v for k, v in i.items() if k not in ("selection", "selection_reason", "split")} == {
            k: v for k, v in next(p for p in pool if p["id"] == i["id"]).items() if k != "split"
        }


def test_items_jsonl_matches_chosen_selection():
    if sel.CHOSEN is None:
        pytest.skip("no cap chosen yet")
    items = sel.load()
    c = sel.CHOSEN
    dec = sel.select(_strip(items), c["n"], sel.SEED, c.get("n_easy"), c.get("n_hard"), c.get("extra", []))
    for i in items:
        assert (i["selection"], i["selection_reason"]) == dec[i["id"]], i["id"]
        assert i["split"] == ("test" if i["selection"] == "keep" else None)


@pytest.mark.parametrize("group", ["roe_from_income_statement", "asset_sale_result", "lump_sum_fv"])
def test_extra_adds_one_item_and_changes_nothing_else(pool, group):
    base = sel.select(pool, 6, sel.SEED, 5, 8)
    more = sel.select(pool, 6, sel.SEED, 5, 8, extra=[group])
    changed = [i for i in base if base[i] != more[i]]
    assert len(changed) == 1
    (new,) = changed
    assert base[new][0] == "drop_cap" and more[new][0] == "keep"
    assert more[new][1].startswith("keep: extra slot to reach")
    assert sel.group_of(next(p for p in pool if p["id"] == new)) == group


def test_extra_rejects_unknown_or_real_group(pool):
    for bad in (["no_such_group"], [sel.REAL]):
        with pytest.raises(AssertionError):
            sel.select(pool, 6, sel.SEED, 5, 8, extra=bad)
