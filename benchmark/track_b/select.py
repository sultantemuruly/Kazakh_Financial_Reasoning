"""Select the final Track B set from the 322 candidates in items.jsonl.

Every item gets exactly one decision in a new field `selection`, with a one-line
`selection_reason`; kept items get split = "test". Nothing is deleted and no item text changes.

Decisions, applied in this order:
  drop_major  the audit's MAJOR items (docs/archive/audits/track_b_audit.md) and siblings with the same flaw
  drop_other  reserved for any other reason (none at present)
  drop_cap    over the per-group cap N, as the least different item in its group
  keep        everything else; split = "test"

Groups: one per template_id, except that templates asking the same computation are merged
(CROSS_TEMPLATE_GROUPS), and real-data items form one group that is never capped.

Selection metric (inside a group, after MAJOR drops), greedy farthest-point sampling:
  distance(a, b) = 1.0 * [different scenario: wording, or template in a merged group]
                 + mean over shared numeric inputs of |x_a - x_b|
                 + |y_a - y_b|
                 + 0.5 * [different difficulty]
  (0 for the audit's near-duplicate sets, NEAR_DUPLICATES), where x is each input on a log scale when all its values are positive and span more than
  3x (amounts, otherwise linear: rates, years), min-max scaled to [0, 1] within the group, and
  y is the answer the same way (sign kept, log of |answer|, converted to tenge). So a new scenario counts as much
  as spanning the whole range of every input, and items that differ only in nearby numbers
  are close.
  Start from the item with the largest summed distance to the others, then repeatedly add the
  item whose distance to its nearest kept item is largest, minus MINOR_PENALTY if the audit
  flagged it MINOR. The penalty (0.25) is below the scenario weight, so variety wins and a
  MINOR item is passed over only when a clean one is about as different. Ties are broken by
  a seeded shuffle (SEED), so the output is fully reproducible.

Usage, from benchmark/:
    uv run python track_b/select.py --options 6 8 10 6/5/8   # report only, writes nothing
    uv run python track_b/select.py --n 6 --n-easy 5 --n-hard 8 \
        --extra roe_from_income_statement pension_real_value asset_sale_result --write   # apply to items.jsonl
`import select` gives Python's built-in select module, so tests load this file by path.
Re-run after generate.py, which rewrites items.jsonl without these fields.
"""

from __future__ import annotations

import argparse
import json
import math
import random
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ITEMS = HERE / "items.jsonl"
SEED = 20261214
CHOSEN = {"n": 6, "n_easy": 5, "n_hard": 8, "extra": ["roe_from_income_statement", "pension_real_value", "asset_sale_result"]}  # the cap applied to items.jsonl; the test checks the file against it

# --extra: each named group keeps one more item, the next pick of the same greedy order, so all
# other decisions (and reasons) stay exactly as without it.
EXTRA_REASON = "keep: extra slot to reach {total} ({difficulty} group)"

SCENARIO_WEIGHT = 1.0
DIFFICULTY_WEIGHT = 0.5
MINOR_PENALTY = 0.25

# Audit MAJOR items, plus siblings with the same flaw (see SELECTION.md for the sibling check).
MAJOR = {
    "B-0310": "MAJOR leakage: Halyk AR 2023 p.10 prints loans/deposits 85 %, the item's answer",
    "B-0166": "MAJOR tax fact: agricultural LLP taxed at 20 %; Tax Code Art. 357 p.2 sub.1 sets 3 %",
    "B-0168": "MAJOR tax fact: agricultural LLP taxed at 20 %; Tax Code Art. 357 p.2 sub.1 sets 3 %",
    "B-0128": "MAJOR realism: one bakery oven for 432 mln tenge",
    "B-0130": "MAJOR realism: one bakery oven for 192 mln tenge",
    "B-0204": "MAJOR realism: equipment sold after 2 years for more than its cost (5 316 000 > 5 250 000)",
    "B-0272": "MAJOR ambiguity: «депозитке қосылмайды» + «жинақталған сома» allows a second reading (FV − P)",
    "B-0275": "MAJOR ambiguity: «депозитке қосылмайды» + «жинақталған сома» allows a second reading (FV − P)",
    "B-0274": "MAJOR (sibling of B-0272): «екінші депозиттегі сома» for simple interest, same ambiguity, milder",
}

_HALF = "MINOR exact half before rounding (tolerance accepts both neighbours)"
_PRICE = "MINOR wording (native check): «бүгінгі бағамен»"
_TIMING = "MINOR purchase timing not stated (first year assumed full)"
_SHOP = "MINOR realism (unsure): small-business scene with large amounts"
MINOR = {
    "B-0167": _HALF, "B-0193": _HALF, "B-0209": _HALF,
    **{f"B-{i:04d}": _PRICE for i in [*range(246, 259), *range(283, 296)]},
    "B-0232": "MINOR wording: rate «қосылып» to an amount",
    "B-0235": "MINOR wording: rate «қосылып» to an amount",
    "B-0027": "MINOR collocation: «шығыс жұмсады»", "B-0030": "MINOR collocation: «шығыс жұмсады»",
    "B-0171": "MINOR collocation: «шығыс жұмсады»", "B-0173": "MINOR collocation: «шығыс жұмсады»",
    **{f"B-{i:04d}": _TIMING for i in (188, 189, 191, 192, 194, 195)},
    "B-0109": "MINOR realism (unsure): coffee-shop equipment for 90 mln tenge",
    "B-0200": "MINOR realism (unsure): bakery oven for 88,8 mln tenge",
    "B-0317": "MINOR label: interest_coverage is (PBT + finance costs) / finance costs",
    "B-0318": "MINOR label: interest_coverage is (PBT + finance costs) / finance costs",
    # Found in the selection step's sibling scan (not in the original audit).
    "B-0093": _SHOP + " (peasant farm irrigation 495 mln)",
    "B-0096": _SHOP + " (peasant farm irrigation 415 mln)",
    "B-0094": _SHOP + " («шағын кәсіпорын» invests 520 mln)",
    "B-0144": _SHOP + " («шағын дүкен» sells 132 mln a quarter)",
    "B-0147": _SHOP + " («шағын дүкен» sells 192 mln a quarter)",
    "B-0150": _SHOP + " («шағын дүкен» sells 112 mln a quarter)",
}

OTHER: dict[str, str] = {}  # drop_other: none at present

# Audit near-duplicates (effective_annual_rate: same m, rates within 1 pp). Distance inside a
# set is forced to 0, so the cap keeps at most one item of each set (the audit's MINOR
# finding is resolved by selection, not by a flag).
NEAR_DUPLICATES = [{"B-0076", "B-0085", "B-0086"}, {"B-0078", "B-0080"}, {"B-0082", "B-0083"}]
UNIT_SCALE = {"млн теңге": 1e6, "млрд теңге": 1e9}

# Templates that ask the same computation in different words: one group, one cap.
# compound_interest and pension_savings_growth are both P (1 + r/m)^(m n) on a lump sum.
CROSS_TEMPLATE_GROUPS = {
    "compound_interest": "lump_sum_fv",
    "pension_savings_growth": "lump_sum_fv",
}
# Map inputs to shared names inside a merged group, and fill implied inputs.
PARAM_ALIASES = {"pension_savings_growth": {"balance": "deposit", "return_rate": "rate"}}
IMPLIED_PARAMS = {"pension_savings_growth": {"m": 12}}

REAL = "real_data"


def is_real(item: dict) -> bool:
    return item.get("real_data_id") is not None


def group_of(item: dict) -> str:
    if is_real(item):
        return REAL
    return CROSS_TEMPLATE_GROUPS.get(item["template_id"], item["template_id"])


def features(item: dict) -> dict[str, float]:
    tid = item["template_id"]
    alias = PARAM_ALIASES.get(tid, {})
    f = {alias.get(k, k): float(v) for k, v in item["params"].items() if isinstance(v, (int, float))}
    f.update(IMPLIED_PARAMS.get(tid, {}))
    return f


def _scaler(values: list[float]):
    """Map values of one input to [0, 1]: log scale for wide positive ranges, else linear."""
    use_log = min(values) > 0 and max(values) / min(values) > 3
    tx = (lambda v: math.log(v)) if use_log else (lambda v: v)
    lo, hi = min(tx(v) for v in values), max(tx(v) for v in values)
    span = hi - lo
    return lambda v: 0.0 if span == 0 else (tx(v) - lo) / span


def _answer_scaler(values: list[float]):
    sl = [math.copysign(math.log1p(abs(v)), v) for v in values]
    lo, hi = min(sl), max(sl)
    span = hi - lo
    return lambda v: 0.0 if span == 0 else (math.copysign(math.log1p(abs(v)), v) - lo) / span


def distance_matrix(group: list[dict]) -> list[list[float]]:
    feats = [features(i) for i in group]
    names = sorted({k for f in feats for k in f})
    scalers = {k: _scaler([f[k] for f in feats if k in f]) for k in names}
    vals = [i["answer_numeric"] * UNIT_SCALE.get(i["unit"], 1) for i in group]
    ans = _answer_scaler(vals)
    x = [{k: scalers[k](f[k]) for k in f} for f in feats]
    y = [ans(v) for v in vals]
    scen = [(i["template_id"], i["wording"]) for i in group]
    n = len(group)
    d = [[0.0] * n for _ in range(n)]
    for a in range(n):
        for b in range(a + 1, n):
            shared = [k for k in x[a] if k in x[b]]
            num = sum(abs(x[a][k] - x[b][k]) for k in shared) / len(shared) if shared else 0.0
            v = SCENARIO_WEIGHT * (scen[a] != scen[b]) + num + abs(y[a] - y[b])
            v += DIFFICULTY_WEIGHT * (group[a]["difficulty"] != group[b]["difficulty"])
            if any({group[a]["id"], group[b]["id"]} <= s for s in NEAR_DUPLICATES):
                v = 0.0
            d[a][b] = d[b][a] = v
    return d


def pick_diverse(group: list[dict], n: int, seed: int) -> tuple[list[int], dict[int, tuple[int, float]]]:
    """Greedy farthest-point choice of n items. Returns chosen indexes (in pick order) and,
    for each dropped index, its nearest kept index and that distance."""
    m = len(group)
    if m <= n:
        return list(range(m)), {}
    d = distance_matrix(group)
    order = list(range(m))
    random.Random(f"{seed}:{group[0]['template_id']}").shuffle(order)
    rank = {i: r for r, i in enumerate(order)}  # tie-break: earlier in the seeded order wins
    pen = [MINOR_PENALTY * (g["id"] in MINOR) for g in group]
    first = max(range(m), key=lambda i: (round(sum(d[i]) - pen[i], 9), -rank[i]))
    chosen = [first]
    nearest = list(d[first])
    while len(chosen) < n:
        cand = [i for i in range(m) if i not in chosen]
        nxt = max(cand, key=lambda i: (round(nearest[i] - pen[i], 9), -rank[i]))
        chosen.append(nxt)
        nearest = [min(nearest[i], d[nxt][i]) for i in range(m)]
    dropped = {}
    for i in range(m):
        if i not in chosen:
            j = min(chosen, key=lambda c: (d[i][c], rank[c]))
            dropped[i] = (j, d[i][j])
    return chosen, dropped


def group_cap(group: list[dict], n: int, n_easy: int | None, n_hard: int | None) -> int:
    """Cap for one group: n, or the easy/hard override when the group's items share that difficulty."""
    diffs = {i["difficulty"] for i in group}
    if diffs == {"easy"} and n_easy is not None:
        return n_easy
    if diffs == {"hard"} and n_hard is not None:
        return n_hard
    return n


def select(
    items: list[dict], n: int, seed: int = SEED, n_easy: int | None = None, n_hard: int | None = None,
    extra: list[str] | tuple[str, ...] = (),
) -> dict[str, tuple[str, str]]:
    """Return {item id: (decision, reason)} for every item. n caps each group; n_easy / n_hard,
    if given, replace n for groups whose items are all easy / all hard. Each group in `extra`
    keeps one more item: the next greedy pick after its cap."""
    ids = {i["id"] for i in items}
    for table in (MAJOR, MINOR, OTHER):
        missing = set(table) - ids
        assert not missing, f"unknown ids: {sorted(missing)}"
    out: dict[str, tuple[str, str]] = {}
    groups: dict[str, list[dict]] = defaultdict(list)
    extra_picks: dict[str, dict] = {}
    for it in items:
        if it["id"] in MAJOR:
            out[it["id"]] = ("drop_major", MAJOR[it["id"]])
        elif it["id"] in OTHER:
            out[it["id"]] = ("drop_other", OTHER[it["id"]])
        else:
            groups[group_of(it)].append(it)
    for name, group in groups.items():
        group.sort(key=lambda i: i["id"])
        cap = group_cap(group, n, n_easy, n_hard)
        if name == REAL:
            chosen, dropped = list(range(len(group))), {}
        else:
            chosen, dropped = pick_diverse(group, cap, seed)
        if name in extra:
            more, _ = pick_diverse(group, cap + 1, seed)
            assert more[:cap] == chosen and len(more) == cap + 1, f"--extra {name}: no next pick"
            extra_picks[name] = group[more[cap]]
            dropped.pop(more[cap])
        for r, i in enumerate(chosen):
            it = group[i]
            why = "real-data item (not capped)" if name == REAL else (
                f"all {len(group)} kept (≤ cap {cap})" if len(group) <= cap else f"diversity pick {r + 1}/{cap} in {name}"
            )
            if it["id"] in MINOR:
                why += "; " + MINOR[it["id"]]
            out[it["id"]] = ("keep", why)
        for i, (j, dist) in dropped.items():
            out[group[i]["id"]] = (
                "drop_cap",
                f"cap {cap} in {name}: closest to kept {group[j]['id']} (distance {dist:.2f})",
            )
    unknown = set(extra) - set(groups) | ({REAL} & set(extra))
    assert not unknown, f"--extra: unknown or uncapped groups {sorted(unknown)}"
    total = sum(d == "keep" for d, _ in out.values()) + len(extra_picks)
    for name, it in extra_picks.items():
        why = EXTRA_REASON.format(total=total, difficulty=it["difficulty"])
        if it["id"] in MINOR:
            why += "; " + MINOR[it["id"]]
        out[it["id"]] = ("keep", why)
    assert set(out) == ids
    return out


def apply(items: list[dict], decisions: dict[str, tuple[str, str]]) -> list[dict]:
    res = []
    for it in items:
        it = {k: v for k, v in it.items() if k not in ("selection", "selection_reason", "split")}
        dec, why = decisions[it["id"]]
        it["selection"] = dec
        it["selection_reason"] = why
        it["split"] = "test" if dec == "keep" else None
        res.append(it)
    return res


def load(path: Path = ITEMS) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def write(items: list[dict], path: Path = ITEMS) -> None:
    with path.open("w", encoding="utf-8", newline="\n") as f:
        for it in items:
            f.write(json.dumps(it, ensure_ascii=False, sort_keys=False) + "\n")


# ---------------------------------------------------------------- report

TOPICS = ["banking", "loans", "corporate", "tax", "depreciation", "pensions", "personal_finance"]
DIFFS = ["easy", "medium", "hard"]


def balance(items: list[dict], decisions: dict[str, tuple[str, str]]) -> dict:
    kept = [i for i in items if decisions[i["id"]][0] == "keep"]
    per_tpl = Counter(i["template_id"] for i in kept if not is_real(i))
    return {
        "decisions": Counter(d for d, _ in decisions.values()),
        "kept": len(kept),
        "topic": Counter(i["topic"] for i in kept),
        "difficulty": Counter(i["difficulty"] for i in kept),
        "hard_by_topic": Counter(i["topic"] for i in kept if i["difficulty"] == "hard"),
        "per_template": per_tpl,
        "minor_kept": sorted(i["id"] for i in kept if i["id"] in MINOR),
        "real_kept": sum(is_real(i) for i in kept),
    }


def _label(opt: tuple) -> str:
    n, e, h = opt
    return f"N = {n}" + (f", easy {e}" if e is not None else "") + (f", hard {h}" if h is not None else "")


def report(items: list[dict], opts: list[tuple], seed: int = SEED) -> str:
    """opts: (n, n_easy, n_hard) tuples."""
    bs = {o: balance(items, select(items, o[0], seed, o[1], o[2])) for o in opts}
    ns = opts
    head = "| | " + " | ".join(_label(o) for o in opts) + " |\n|---|" + "---|" * len(opts)
    rows = [head]

    def row(label, fn):
        rows.append(f"| {label} | " + " | ".join(fn(bs[n]) for n in ns) + " |")

    row("kept", lambda b: str(b["kept"]))
    row("drop_major / drop_cap / drop_other", lambda b: " / ".join(
        str(b["decisions"][k]) for k in ("drop_major", "drop_cap", "drop_other")))
    for d in DIFFS:
        row(d, lambda b, d=d: f"{b['difficulty'][d]} ({100 * b['difficulty'][d] / b['kept']:.0f}%)")
    for t in TOPICS:
        row(f"{t} (hard)", lambda b, t=t: f"{b['topic'][t]} ({b['hard_by_topic'][t]})")
    row("items per template, min–max", lambda b: f"{min(b['per_template'].values())}–{max(b['per_template'].values())}")
    row("real-data kept", lambda b: str(b["real_kept"]))
    row("MINOR-flagged kept", lambda b: f"{len(b['minor_kept'])} of {len(MINOR)}")
    return "\n".join(rows)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--n", type=int, help="per-group cap")
    ap.add_argument("--seed", type=int, default=SEED)
    ap.add_argument("--n-easy", type=int, help="cap for all-easy groups (default: --n)")
    ap.add_argument("--n-hard", type=int, help="cap for all-hard groups (default: --n)")
    ap.add_argument("--extra", nargs="+", default=[], metavar="GROUP",
                    help="raise the cap of each named group by 1 (next greedy pick)")
    ap.add_argument("--options", nargs="+", help="print the balance table for these caps, as N or N/easy/hard "
                    "(e.g. 6 8 10 6/5/8); write nothing")
    ap.add_argument("--write", action="store_true", help="write decisions into items.jsonl")
    ap.add_argument("--items", type=Path, default=ITEMS)
    args = ap.parse_args(argv)
    items = load(args.items)
    if args.options:
        opts = []
        for o in args.options:
            parts = [int(x) if x else None for x in o.split("/")] + [None, None]
            opts.append(tuple(parts[:3]))
        print(report(items, opts, args.seed))
        return 0
    if args.n is None:
        ap.error("--n is required unless --options is given")
    decisions = select(items, args.n, args.seed, args.n_easy, args.n_hard, args.extra)
    b = balance(items, decisions)
    for i in items:
        if decisions[i["id"]][1].startswith("keep: extra slot"):
            flag = " MINOR" if i["id"] in MINOR else ""
            print(f"extra: {i['id']} {i['template_id']} {i['difficulty']}{flag}")
    print(f"{_label((args.n, args.n_easy, args.n_hard))}, seed {args.seed}: {dict(b['decisions'])}, kept {b['kept']}")
    if args.write:
        write(apply(items, decisions), args.items)
        print(f"wrote {args.items}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
