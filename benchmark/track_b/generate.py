"""Generate Track B items: sample variables, render the Kazakh wordings, compute answers in
Python, run the style guide §8 checks, and write items.jsonl.

Deterministic: fixed seed, no network, no LLM calls.

    uv run python track_b/generate.py              # from benchmark/
    uv run python track_b/generate.py --total 300 --seed 20261209 --out track_b/items.jsonl
"""

from __future__ import annotations

import argparse
import json
import math
import random
import sys
from collections import Counter
from pathlib import Path

import yaml

import checks
from numfmt import decimals_of, format_answer, format_number, to_decimal, tolerance_for
from rules import DERIVE, violated
from solvers import CONSTANTS, SOLVER_ROUND, SOLVERS

HERE = Path(__file__).resolve().parent
TEMPLATES = HERE / "templates_kk.yaml"
REAL_DATA = HERE / "real_data.yaml"
OUT = HERE / "items.jsonl"

BASE_SEED = 20261209
TOTAL = 300
TOPICS = ["banking", "loans", "corporate", "tax", "depreciation", "pensions", "personal_finance"]
DIFFICULTY_SHARE = {"easy": 0.3, "medium": 0.4, "hard": 0.3}
MAX_TEMPLATE_SHARE = 0.10
MIN_PER_TEMPLATE = 5
MAX_ATTEMPTS = 2000


# ---------------------------------------------------------------- loading


def load_templates(path: Path = TEMPLATES) -> tuple[list[dict], list[dict]]:
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    templates = data["templates"]
    for t in templates:
        t.setdefault("derived", {})
        t.setdefault("constraints", [])
        t["derived"] = t["derived"] or {}
        t["constraints"] = t["constraints"] or []
    return templates, data.get("new_terms", [])


def validate_templates(templates: list[dict]) -> list[str]:
    errs = []
    ids = [t["id"] for t in templates]
    for dup in {i for i in ids if ids.count(i) > 1}:
        errs.append(f"duplicate template id {dup}")
    for t in templates:
        if t["topic"] not in TOPICS:
            errs.append(f"{t['id']}: unknown topic {t['topic']}")
        if t["difficulty"] not in DIFFICULTY_SHARE:
            errs.append(f"{t['id']}: unknown difficulty {t['difficulty']}")
        errs += checks.template_errors(t, SOLVER_ROUND, CONSTANTS)
        errs += extreme_render_errors(t)
    return errs


# ---------------------------------------------------------------- sampling and rendering


def grid_size(spec: dict) -> int:
    if "choices" in spec:
        return len(spec["choices"])
    lo, hi, step = (to_decimal(spec[k]) for k in ("min", "max", "step"))
    return int((hi - lo) / step) + 1


def grid_value(spec: dict, k: int):
    if "choices" in spec:
        return spec["choices"][k]
    d = to_decimal(spec["min"]) + to_decimal(spec["step"]) * k
    return int(d) if decimals_of(spec["step"]) == 0 else float(d)


def with_derived(t: dict, sampled: dict) -> dict:
    values = dict(sampled)
    if t["id"] in DERIVE:
        values.update(DERIVE[t["id"]](values))
    return values


def sample_values(t: dict, rng: random.Random) -> tuple[dict, int]:
    """Sample until the constraints hold. Returns values and the number of rejected samples."""
    for rejected in range(MAX_ATTEMPTS):
        sampled = {name: grid_value(spec, rng.randrange(grid_size(spec))) for name, spec in t["variables"].items()}
        values = with_derived(t, sampled)
        if not violated(t["id"], values):
            return values, rejected
    raise RuntimeError(f"{t['id']}: constraints not met after {MAX_ATTEMPTS} samples")


def shown_params(t: dict, values: dict) -> dict:
    keys = [k for k, v in t["variables"].items() if not v.get("hidden")] + list(t["derived"])
    return {k: values[k] for k in keys}


def var_decimals(t: dict, name: str, value) -> int:
    """Derived values use their declared decimals. Sampled values show only the decimals they
    need, up to the step's: 22 -> «22», 22.5 -> «22,5» (not «22,0»)."""
    if name in t["derived"]:
        return t["derived"][name]["decimals"]
    spec = t["variables"][name]
    if "choices" in spec:
        return 0
    return min(decimals_of(value), decimals_of(spec["step"]))


def render(t: dict, text: str, values: dict) -> str:
    def sub(m):
        name = m.group(1)
        if name in CONSTANTS:
            return format_number(CONSTANTS[name], 0)
        spec = t["variables"].get(name, {})
        if "labels" in spec:
            return spec["labels"][values[name]]
        return format_number(values[name], var_decimals(t, name, values[name]))

    return checks.PLACEHOLDER.sub(sub, text).strip()


def extreme_render_errors(t: dict) -> list[str]:
    """§4.5 / §8: render every wording at min, max and two middle values of every variable."""
    errs = []
    for frac in (0.0, 1 / 3, 2 / 3, 1.0):
        sampled = {n: grid_value(s, int((grid_size(s) - 1) * frac + 0.5)) for n, s in t["variables"].items()}
        try:
            values = with_derived(t, sampled)
        except (ZeroDivisionError, ValueError, KeyError) as e:
            errs.append(f"{t['id']}: derive failed at {frac:.2f}: {e!r}")
            continue
        for i, w in enumerate(t["wordings"]):
            for e in checks.render_errors(render(t, w, values)):
                errs.append(f"{t['id']} wording {i} at {frac:.2f}: {e}")
    return errs


# ---------------------------------------------------------------- items


def item_errors(t: dict, question: str, answer: float, values: dict) -> list[str]:
    errs = checks.render_errors(question)
    lo, hi = t["answer_range"]
    if not lo <= answer <= hi:
        errs.append("answer outside realistic range")
    if checks.answer_in_question(question, answer, t["round"]):
        errs.append("answer stated in question")
    if violated(t["id"], values):
        errs.append("constraint violated")
    errs += checks.rounding_errors(question, t["round"])
    errs += checks.unit_errors(question, t["unit"])
    errs += checks.avoid_errors(question)
    return errs


def make_item(t: dict, wording: int, seed: int, new_terms: list[dict]) -> tuple[dict | None, list[str], int]:
    rng = random.Random(seed)
    values, rejected = sample_values(t, rng)
    params = shown_params(t, values)
    question = render(t, t["wordings"][wording], values)
    answer, steps = SOLVERS[t["solver"]](params)
    errs = item_errors(t, question, answer, values)
    if errs:
        return None, errs, rejected
    item = {
        "id": None,
        "track": "B",
        "topic": t["topic"],
        "template_id": t["id"],
        "wording": wording,
        "difficulty": t["difficulty"],
        "question": question,
        "answer": format_answer(answer, t["round"], t["unit"]),
        "answer_numeric": answer,
        "unit": t["unit"],
        "round": t["round"],
        "tolerance": t["tolerance"],
        "params": params,
        "seed": seed,
        "solution_steps": steps,
        "source": f"template:{t['id']}",
        "warnings": checks.warnings_for(question, new_terms, wording in t["paraphrase_wordings"]),
        "split": None,
    }
    return item, [], rejected


def topic_sizes(templates: list[dict], total: int) -> dict[str, int]:
    """Equal items per topic, except a topic whose templates need more than the equal share to
    reach MIN_PER_TEMPLATE each; it gets exactly that floor and the rest is shared equally."""
    floors = {tp: MIN_PER_TEMPLATE * sum(t["topic"] == tp for t in templates) for tp in TOPICS}
    sizes, open_topics, left = {}, list(TOPICS), total
    while True:
        fair = left / len(open_topics)
        big = [tp for tp in open_topics if floors[tp] > fair]
        if not big:
            break
        for tp in big:
            sizes[tp] = floors[tp]
            open_topics.remove(tp)
            left -= floors[tp]
    for i, tp in enumerate(open_topics):
        sizes[tp] = left // len(open_topics) + (1 if i < left % len(open_topics) else 0)
    return sizes


def quotas(templates: list[dict], total: int) -> dict[str, int]:
    """Every template gets MIN_PER_TEMPLATE items, so no template (e.g. NPV, IRR) is left with
    one or two after filtering. The remaining items of a topic go one at a time to the
    difficulty furthest below its ~30/40/30 target, and within it to the template with the
    fewest items. No template above MAX_TEMPLATE_SHARE of the total."""
    order = list(DIFFICULTY_SHARE)
    out = {}
    for tp, n in topic_sizes(templates, total).items():
        by_diff = {d: [t["id"] for t in templates if t["topic"] == tp and t["difficulty"] == d] for d in order}
        want = {d: round(n * DIFFICULTY_SHARE[d]) for d in ("easy", "hard")}
        want["medium"] = n - want["easy"] - want["hard"]
        have = {d: MIN_PER_TEMPLATE * len(ids) for d, ids in by_diff.items()}
        for ids in by_diff.values():
            out.update({tid: MIN_PER_TEMPLATE for tid in ids})
        for _ in range(n - sum(have.values())):
            d = max((d for d in order if by_diff[d]), key=lambda d: (want[d] - have[d], -order.index(d)))
            tid = min(by_diff[d], key=lambda t: (out[t], by_diff[d].index(t)))
            out[tid] += 1
            have[d] += 1
    cap = math.floor(total * MAX_TEMPLATE_SHARE)
    over = {k: v for k, v in out.items() if v > cap}
    if over:
        raise ValueError(f"templates over the {MAX_TEMPLATE_SHARE:.0%} cap: {over}")
    if sum(out.values()) != total:
        raise ValueError(f"quotas sum to {sum(out.values())}, not {total}")
    return out


def generate(total: int = TOTAL, seed: int = BASE_SEED, templates=None, new_terms=None):
    if templates is None:
        templates, new_terms = load_templates()
    errs = validate_templates(templates)
    if errs:
        raise ValueError("template errors:\n  " + "\n  ".join(errs))
    master = random.Random(seed)
    quota = quotas(templates, total)
    items, seen = [], set()
    dropped, rejected_samples = Counter(), Counter()
    for t in templates:
        need = quota[t["id"]]
        made = 0
        for _ in range(MAX_ATTEMPTS):
            if made == need:
                break
            wording = made % len(t["wordings"])
            item_seed = master.randrange(2**31)
            item, errs, rejected = make_item(t, wording, item_seed, new_terms)
            rejected_samples[t["id"]] += rejected
            if item is None:
                for e in errs:
                    dropped[e.split(":")[0].split(" near ")[0]] += 1
                continue
            key = (t["id"], item["question"])
            if key in seen:
                dropped["duplicate question"] += 1
                continue
            seen.add(key)
            items.append(item)
            made += 1
        if made < need:
            raise RuntimeError(f"{t['id']}: made {made} of {need} items")
    for i, item in enumerate(items, start=1):
        item["id"] = f"B-{i:04d}"
    return items, {"dropped": dropped, "rejected_samples": rejected_samples}


# ---------------------------------------------------------------- real data


def load_real_data(path: Path = REAL_DATA) -> list[dict]:
    return yaml.safe_load(path.read_text(encoding="utf-8"))["items"]


def real_items(start_index: int, new_terms: list[dict], path: Path = REAL_DATA) -> list[dict]:
    out = []
    for k, e in enumerate(load_real_data(path)):
        solver = e["solver"]
        digits = SOLVER_ROUND[solver]
        decimals = e.get("decimals", {})
        params = e["params"]
        values = {n: format_number(v, decimals.get(n, 0)) for n, v in params.items()}
        question = checks.PLACEHOLDER.sub(lambda m: values[m.group(1)], e["question"]).strip()
        answer, steps = SOLVERS[solver](params)
        errs = checks.render_errors(question) + checks.rounding_errors(question, digits)
        errs += checks.unit_errors(question, e["unit"]) + checks.avoid_errors(question)
        if checks.answer_in_question(question, answer, digits):
            errs.append("answer stated in question")
        if errs:
            raise ValueError(f"real_data {e['id']}: " + "; ".join(errs))
        out.append(
            {
                "id": f"B-{start_index + k:04d}",
                "track": "B",
                "topic": e["topic"],
                "template_id": solver,
                "wording": None,
                "difficulty": e["difficulty"],
                "question": question,
                "answer": format_answer(answer, digits, e["unit"]),
                "answer_numeric": answer,
                "unit": e["unit"],
                "round": digits,
                "tolerance": tolerance_for(digits),
                "params": params,
                "seed": None,
                "solution_steps": steps,
                "source": f"{e['source_id']} p.{e['page']}",
                "table": e["table"],
                "needs_manual_check": not e.get("pdf_checked"),
                "real_data_id": e["id"],
                "warnings": checks.warnings_for(question, new_terms, False),
                "split": None,
            }
        )
    return out


# ---------------------------------------------------------------- output


def write_jsonl(items: list[dict], path: Path) -> None:
    with path.open("w", encoding="utf-8", newline="\n") as f:
        for item in items:
            f.write(json.dumps(item, ensure_ascii=False, sort_keys=False) + "\n")


def summary(items: list[dict], stats: dict, templates: list[dict]) -> str:
    lines = []
    tmpl = [i for i in items if i["source"].startswith("template:")]
    real = [i for i in items if not i["source"].startswith("template:")]
    lines.append(f"Track B: {len(tmpl)} template items + {len(real)} real-data items = {len(items)}\n")
    diffs = list(DIFFICULTY_SHARE)
    lines.append(f"{'topic':<18}" + "".join(f"{d:>8}" for d in diffs) + f"{'total':>8}")
    grid_ = Counter((i["topic"], i["difficulty"]) for i in tmpl)
    for tp in TOPICS:
        row = [grid_[(tp, d)] for d in diffs]
        lines.append(f"{tp:<18}" + "".join(f"{n:>8}" for n in row) + f"{sum(row):>8}")
    col = [sum(grid_[(tp, d)] for tp in TOPICS) for d in diffs]
    lines.append(f"{'total':<18}" + "".join(f"{n:>8}" for n in col) + f"{sum(col):>8}")
    lines.append("share             " + "".join(f"{n / max(1, sum(col)):>8.0%}" for n in col))
    per_t = Counter(i["template_id"] for i in tmpl)
    lines.append(f"\nTemplates: {len(templates)}; items per template {min(per_t.values())}–{max(per_t.values())}")
    lines.append("\nDropped (error checks):")
    lines += [f"  {n:>5}  {reason}" for reason, n in stats["dropped"].most_common()] or ["  none"]
    lines.append(f"Constraint resamples (not errors): {sum(stats['rejected_samples'].values())}")
    lines.append("\nWarnings by type (items affected):")
    w = Counter(x.split(":")[0] for i in items for x in i["warnings"])
    lines += [f"  {n:>5}  {k}" for k, n in w.most_common()] or ["  none"]
    return "\n".join(lines)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--total", type=int, default=TOTAL)
    ap.add_argument("--seed", type=int, default=BASE_SEED)
    ap.add_argument("--out", type=Path, default=OUT)
    ap.add_argument("--no-real-data", action="store_true")
    args = ap.parse_args(argv)
    templates, new_terms = load_templates()
    items, stats = generate(args.total, args.seed, templates, new_terms)
    if not args.no_real_data:
        items += real_items(len(items) + 1, new_terms)
    write_jsonl(items, args.out)
    print(summary(items, stats, templates))
    print(f"\nWrote {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
