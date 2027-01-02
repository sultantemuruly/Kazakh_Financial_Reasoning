"""Build the new calculation test: 20 question types, 5 questions each. Code computes every answer.

    uv run --project datasets python eval/calc_test/build.py             # writes items.jsonl (frozen)
    uv run --project datasets python eval/calc_test/build.py --samples   # prints one question per type
    uv run --project datasets python eval/calc_test/build.py --review    # writes REVIEW.md, every wording once

Every answer is computed twice: by a Python function below, and by the v2 calculator from the
worked lines (calc) in templates_kk.yaml, with each result shown and reused as a model would see it.
Sampling, number formatting and rounding are the ones of dataset2 (datasets/dataset2/).

The questions were frozen on 2026-12-28: a test fails if items.jsonl no longer has the SHA-256 in
items.sha256. Do not open this folder in a session that writes the v2 training data (datasets/V2_CHANGES.md).
"""

from __future__ import annotations

import argparse
import json
import math
import random
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
sys.path.insert(0, str(REPO / "datasets" / "dataset2"))

import generate as g  # noqa: E402
from calculator import calculate, show  # noqa: E402
from numfmt import format_answer, rounded_float, tolerance_for  # noqa: E402

TEMPLATES = HERE / "templates_kk.yaml"
OUT = HERE / "items.jsonl"
SEED = 20261228
PER_TYPE = 5


def fifo(v):
    left, cost = v["sold"], 0
    for q, p in ((v["q1"], v["p1"]), (v["q2"], v["p2"]), (v["q3"], v["p3"])):
        used = min(left, q)
        cost += used * p
        left -= used
    return cost


def basket(v):
    cost = lambda price: sum(v[f"q{i}"] * v[f"{price}{i}"] for i in (1, 2, 3))
    return cost("b") / cost("a") * 100


def macaulay(v):
    flows = {t: v["face"] * v["cr"] / 100 + (v["face"] if t == 3 else 0) for t in (1, 2, 3)}
    pv = {t: cf * (1 + v["y"] / 100) ** -t for t, cf in flows.items()}
    return sum(t * x for t, x in pv.items()) / sum(pv.values())


def portfolio_risk(v):
    wa = v["a"] / (v["a"] + v["b"])
    x, y = wa * v["sa"], (1 - wa) * v["sb"]
    return math.sqrt(x * x + y * y + 2 * v["rho"] * x * y)


def cash_flow(v):
    working_capital = lambda i: v[f"r{i}"] + v[f"i{i}"] - v[f"p{i}"]
    return v["ni"] + v["dep"] - (working_capital(1) - working_capital(0))


SOLVERS = {
    "capm_required_return": lambda v: (1 - v["beta"]) * v["rf"] + v["beta"] * v["rm"],
    "sharpe_ratio": lambda v: (v["rp"] - v["rf"]) / v["sd"],
    "expected_credit_loss": lambda v: v["ead"] * v["pd"] * v["lgd"] / 10_000,
    "cross_rate": lambda v: v["eur"] / v["usd"],
    "bond_price_change_duration": lambda v: -v["dir"] * v["md"] * v["dy"] * v["price"] / 100,
    "alcohol_excise": lambda v: v["litres"] * v["s"] * v["rate"] / 100,
    "forward_exchange_rate": lambda v: v["spot"] * (1200 + v["rk"] * v["m"]) / (1200 + v["ru"] * v["m"]),
    "economic_order_quantity": lambda v: math.sqrt(2 * v["d"] * v["k"] / v["h"]),
    "underinsurance_payout": lambda v: v["si"] / v["v"] * v["loss"] - v["f"],
    "max_extra_loan_payment": lambda v: v["cap"] * v["inc"] / 100 - (v["a"] + v["b"]),
    "fifo_cogs": fifo,
    "rights_issue_price": lambda v: v["p"] - (v["p"] - v["s"]) / (v["n"] + 1),
    "basket_price_index": basket,
    "impairment_loss": lambda v: min(v["bv"] - v["viu"], v["bv"] - (v["fv"] - v["c"])),
    "macaulay_duration": macaulay,
    "two_asset_portfolio_risk": portfolio_risk,
    "economic_value_added": lambda v: v["cap"] * (v["ebit"] * (1 - v["t"] / 100) / v["cap"] - v["k"] / 100),
    "operating_cash_flow": cash_flow,
    "liquidity_coverage_ratio": lambda v: 100 * v["hq"] / max(v["out"] - v["inn"], v["out"] / 4),
    "margin_call_price": lambda v: v["p"] * (100 - v["own"]) / (100 - v["mm"]),
}


def worked(tpl: dict, values: dict) -> list[dict]:
    """The calc lines with numbers filled in and results from the calculator."""
    shown = {k: v if isinstance(v, str) else show(v) for k, v in values.items()}
    lines = []
    for step in tpl["calc"]:
        if "pick" in step:
            options = [shown[n] for n in step["of"]]
            result = {"max": max, "min": min}[step["pick"]](options, key=float)
            expr = f"{step['pick']}({'; '.join(options)})"
        else:
            expr = re.sub(r"\{(\w+)\}", lambda m: shown[m.group(1)], step["expr"])
            result = show(calculate(expr))
        shown[step["name"]] = result
        lines.append({"name": step["name"], "expr": expr, "result": result, "pick": "pick" in step})
    return lines


def far_from_tie(raw: float, digits: int) -> bool:
    """The unrounded answer is not within 1% of a last digit of a rounding tie."""
    part = abs(raw) * 10**digits % 1
    return abs(part - 0.5) > 0.01


def make_item(tpl: dict, values: dict, w: int) -> dict | None:
    raw = SOLVERS[tpl["id"]](values)
    answer = rounded_float(raw, tpl["round"])
    if not far_from_tie(raw, tpl["round"]) or not g.checks_pass(tpl, values, answer, {}):
        return None
    lines = worked(tpl, values)
    if rounded_float(float(lines[-1]["result"]), tpl["round"]) != answer:
        raise ValueError(f"{tpl['id']}: calculator {lines[-1]['result']}, Python {raw}")
    if not tpl.get("round_sentence", True) and abs(raw - answer) > 1e-6:
        raise ValueError(f"{tpl['id']}: {raw} is not whole, but the question asks for no rounding")
    unit = tpl.get("unit_by_wording", [tpl["unit"]] * 2)[w]
    text = format_answer(answer, tpl["round"], unit)
    return {
        "type": tpl["id"], "wording": w, "area": tpl["area"], "difficulty": tpl["difficulty"],
        "question": g.build_question(tpl, w, values),
        "answer": answer, "answer_text": re.sub(r"(?<=\d) (?=\d{3}(?!\d))", "", text),
        "unit": unit, "round": tpl["round"], "tolerance": tolerance_for(tpl["round"]),
        "calc": lines, "params": {k: v for k, v in values.items() if not isinstance(v, str)},
    }


def build(seed: int = SEED, per_type: int = PER_TYPE) -> list[dict]:
    items = []
    for tpl in g.load_templates(TEMPLATES):
        rng, found, seen = random.Random(f"{seed}:{tpl['id']}"), [], set()
        sides = {True: 0, False: 0}
        for _ in range(20_000):
            if len(found) == per_type:
                break
            values = g.sample_vars(tpl, rng)
            side = bool(g._eval(tpl["balance"], values)) if "balance" in tpl else None
            if side is not None and sides[side] >= per_type // 2 + 1:
                continue
            item = make_item(tpl, values, len(found) % len(tpl["wordings"]))
            if item and item["answer"] not in seen:
                if side is not None:
                    sides[side] += 1
                seen.add(item["answer"])
                found.append(item)
        if len(found) < per_type:
            raise ValueError(f"{tpl['id']}: only {len(found)} valid samples")
        items += found
    return [{"id": f"CT-{i:03d}", **item} for i, item in enumerate(items, 1)]


def print_samples(items: list[dict]) -> None:
    """One question per type, first and second wordings in turn."""
    types = list(dict.fromkeys(i["type"] for i in items))
    for n, t in enumerate(types):
        item = next(i for i in items if i["type"] == t and i["wording"] == n % 2)
        print(f"### {n + 1}. {t} ({item['difficulty']}, {item['id']})\n{item['question']}")
        for line in item["calc"]:
            print(f"  {line['name']}: {line['expr']} = {line['result']}")
        print(f"  ANSWER: {item['answer_text']}\n")


def write_review(items: list[dict]) -> Path:
    """REVIEW.md: every wording of every type with one filled example."""
    lines = ["# Review of the new calculation test", "",
             "Written by `build.py --review`. All 20 types with both wordings; each wording is "
             "shown as one filled question from the test, with its calculation and answer.", "",
             "Do not open this file in a session that writes the v2 training data.", ""]
    for n, t in enumerate(dict.fromkeys(i["type"] for i in items), 1):
        same = [i for i in items if i["type"] == t]
        lines += [f"## {n}. {t} ({same[0]['difficulty']})", ""]
        for w in (0, 1):
            item = next(i for i in same if i["wording"] == w)
            lines += [f"**Wording {w + 1}** ({item['id']})", "", item["question"], ""]
            lines += [f"- `{c['expr']}` = {c['result']}" for c in item["calc"]]
            lines += [f"- **Жауабы: {item['answer_text']}**", ""]
    path = HERE / "REVIEW.md"
    path.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")
    return path


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--samples", action="store_true", help="print one question per type and write nothing")
    ap.add_argument("--review", action="store_true", help="write REVIEW.md only")
    args = ap.parse_args()
    items = build()
    if args.review:
        return print(write_review(items))
    if args.samples:
        return print_samples(items)
    with OUT.open("w", encoding="utf-8", newline="\n") as f:
        for item in items:
            f.write(json.dumps(item, ensure_ascii=False) + "\n")
    print(f"{len(items)} questions, {len({i['type'] for i in items})} types -> {OUT}")


if __name__ == "__main__":
    main()
