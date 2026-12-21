"""Render dataset2 from templates_kk.yaml and solvers.py, with fixed seeds.

    uv run python dataset2/generate.py             # writes dataset2/out/dataset2.jsonl (+ train/dev)
    uv run python dataset2/generate.py --fills 30 --seed 20261218 --out /tmp/d2

Every number in a question, step or answer comes from sampling (questions) or from the
template's solver (steps, answer). The answer is rounded once, half up (style guide §5.5).

Template syntax (see the header of templates_kk.yaml):
    {name}        a variable, derived value or constant, shown as in the question
    {name:d}      any value (variable or solver step) shown with d decimals
    {=name:d}     "= value" if showing d decimals is exact, else "≈ value"
"""

from __future__ import annotations

import argparse
import json
import math
import random
import re
from pathlib import Path

import yaml

from numfmt import decimals_of, format_answer, format_number, is_exact, round_half_up, rounded_float, tolerance_for
from solvers import CONSTANTS, SOLVERS, annuity, annuity_factor, balance_after

HERE = Path(__file__).resolve().parent
TEMPLATES = HERE / "templates_kk.yaml"
OUT = HERE / "out"
SEED = 20261218
FILLS = 30
DEV_PER_TEMPLATE = 2  # 2 of 30 fills = 6.7% (5% at 40 fills; the count was cut to 30 on 2026-12-21)
MAX_TRIES = 20000

ROUND_SENTENCE = {
    0: "бүтін санға дейін",
    1: "ондық үлеске дейін",
    2: "жүздік үлеске дейін",
    3: "мыңдық үлеске дейін",
}
PLACEHOLDER = re.compile(r"\{(=?)([A-Za-z_][A-Za-z0-9_]*)(?::(\d))?\}")


def rounding_sentence(rnd: int, hint: str | None) -> str:
    """The four fixed sentences of style guide §3.6, with the unit folded in when given."""
    if hint:
        return f"Жауапты {hint} беріп, {ROUND_SENTENCE[rnd]} дөңгелектеңіз."
    return f"Жауапты {ROUND_SENTENCE[rnd]} дөңгелектеңіз."


def load_templates(path: Path = TEMPLATES) -> list[dict]:
    return yaml.safe_load(path.read_text(encoding="utf-8"))["templates"]


# ------------------------------------------------------------------ sampling


def _eval_ns(values: dict) -> dict:
    ns = {
        "r": rounded_float,
        "ceil": math.ceil,
        "floor": math.floor,
        "min": min,
        "max": max,
        "abs": abs,
        "log": math.log,
        "int": int,
        "str": str,
        "annuity": annuity,
        "annuity_factor": annuity_factor,
        "balance_after": balance_after,
    }
    ns.update(CONSTANTS)
    ns.update(values)
    return ns


def _eval(expr: str, values: dict):
    return eval(expr, {"__builtins__": {}}, _eval_ns(values))  # noqa: S307 (expressions come from our own YAML)


def sample_vars(tpl: dict, rng: random.Random) -> dict:
    values: dict = {}
    for name, spec in (tpl.get("vars") or {}).items():
        if "choices" in spec:
            values[name] = rng.choice(spec["choices"])
        else:
            dec = decimals_of(spec["step"])
            k = rng.randint(0, int(round_half_up((spec["max"] - spec["min"]) / spec["step"], 0)))
            v = rounded_float(spec["min"] + k * spec["step"], dec)
            values[name] = int(v) if dec == 0 else v
    return add_derived(tpl, values)


def add_derived(tpl: dict, values: dict) -> dict:
    """Evaluate the template's derived values (in order) on top of the sampled variables."""
    for name, spec in (tpl.get("derived") or {}).items():
        v = _eval(spec["expr"], values)
        if not spec.get("text"):
            dec = spec.get("dec", 0)
            v = rounded_float(v, dec)
            v = int(v) if dec == 0 else v
        values[name] = v
    return values


def solve(tpl: dict, values: dict) -> tuple[float, dict]:
    return SOLVERS[tpl["solver"] if "solver" in tpl else tpl["id"]](values)


def checks_pass(tpl: dict, values: dict, answer: float, steps: dict) -> bool:
    ns = dict(values)
    ns.update({f"s_{k}": v for k, v in steps.items()})
    ns["ans"] = answer
    return all(bool(_eval(c, ns)) for c in tpl.get("checks") or [])


# ------------------------------------------------------------------ rendering


def var_decimals(tpl: dict, name: str) -> int | None:
    spec = (tpl.get("vars") or {}).get(name)
    if spec is not None and "step" in spec:
        return decimals_of(spec["step"])
    spec = (tpl.get("derived") or {}).get(name)
    if spec is not None and not spec.get("text"):
        return spec.get("dec", 0)
    return None


def _trim(text: str) -> str:
    """Question values drop trailing zeros of the sampling grid: 14,50 -> 14,5; 16,0 -> 16."""
    if "," not in text:
        return text
    return text.rstrip("0").rstrip(",")


def show_value(tpl: dict, name: str, values: dict) -> str:
    """A variable, derived value or constant as the question shows it."""
    vspec = (tpl.get("vars") or {}).get(name)
    if vspec is not None and "choices" in vspec:
        labels = vspec.get("labels")
        if labels:
            return labels[vspec["choices"].index(values[name])]
        v = values[name]
        return v if isinstance(v, str) else _trim(format_number(v, decimals_of(v)))
    dspec = (tpl.get("derived") or {}).get(name)
    if dspec is not None and dspec.get("text"):
        return str(values[name])
    if name in values:
        return _trim(format_number(values[name], var_decimals(tpl, name) or 0))
    if name in CONSTANTS:
        c = CONSTANTS[name]
        return format_number(c, 0 if float(c).is_integer() else decimals_of(c))
    raise KeyError(name)


def tie_safe_digits(v: float, d: int, final: tuple[float, int] | None) -> int:
    """Decimals to show the unrounded answer with, so that rounding the shown value gives the answer.

    A step that shows the unrounded answer at d decimals can show a tie that the true value is not:
    0.834960 at 4 decimals is «0,8350», which reads as 0,84 while the answer is 0,83. In that case
    show more decimals (at most 6 more) until the shown value rounds to the answer (audit 2026-12-21, M1).
    """
    if final is None:
        return d
    raw, rnd = final
    if d <= rnd or abs(float(v) - raw) > 1e-12 * max(1.0, abs(raw)):
        return d
    want = round_half_up(raw, rnd)
    while d < rnd + 6 and round_half_up(round_half_up(v, d), rnd) != want:
        d += 1
    return d


def render(text: str, tpl: dict, values: dict, steps: dict | None = None,
           final: tuple[float, int] | None = None) -> str:
    """Fill placeholders. "{=x:d}" shows "=" only if x is exact at d decimals AND every number
    shown earlier in the same sentence was exact; otherwise "≈" (a rounded operand makes the
    displayed arithmetic approximate even when the result happens to be a round number).
    `final` = (unrounded answer, answer digits): a step value equal to the answer gets more
    decimals when its display would show a misleading tie (see tie_safe_digits)."""
    steps = steps or {}
    rounded_before = [False]

    def sub(m: re.Match) -> str:
        approx, name, digits = m.group(1), m.group(2), m.group(3)
        if digits is None and not approx:
            return show_value(tpl, name, values)
        if name in steps:
            v = steps[name]
        elif name in values:
            v = values[name]
        else:
            v = CONSTANTS[name]
        d = int(digits) if digits is not None else 0
        if isinstance(v, (int, float)):
            d = tie_safe_digits(v, d, final)
        exact = is_exact(v, d)
        num = format_number(v, d)
        if exact:
            num = _trim(num)  # 175 000,00 -> 175 000; 1,3750 -> 1,375
        if approx:
            sign = "= " if exact and not rounded_before[0] else "≈ "
            rounded_before[0] = rounded_before[0] or not exact
            return sign + num
        rounded_before[0] = rounded_before[0] or not exact
        return num

    # sentences inside one step ("...; ...") are rendered together; a new sentence after ". "
    # starts fresh, so a later exact equation is not marked "≈" because of an earlier one.
    parts = re.split(r"(?<=[.;]) (?=\S)", text)
    out = []
    for part in parts:
        rounded_before[0] = False
        out.append(PLACEHOLDER.sub(sub, part))
    return " ".join(out)


def first_placeholder_pos(line: str, wording: str) -> int:
    m = PLACEHOLDER.search(line)
    if not m:
        return 10**9
    pos = wording.find("{" + m.group(2))
    return pos if pos >= 0 else 10**9 - 1


def build_question(tpl: dict, w: int, values: dict) -> str:
    wording = tpl["wordings"][w].strip()
    q = render(wording, tpl, values)
    if tpl.get("round_sentence", True):
        hint = tpl.get("unit_hint") if q.rstrip().endswith(".") else None
        q = q.rstrip() + " " + rounding_sentence(tpl["round"], hint)
    return re.sub(r"[ \t]+\n", "\n", q)


def build_solution(tpl: dict, w: int, values: dict, steps: dict, answer: float,
                   raw: float | None = None) -> str:
    wording = tpl["wordings"][w]
    given = sorted(tpl["given"], key=lambda line: first_placeholder_pos(line, wording))
    final = (raw, tpl["round"]) if raw is not None else None
    given_lines = [render(g, tpl, values, steps) for g in given]
    given_text = "\n".join(
        f"- {g}{'.' if i == len(given_lines) - 1 else ';'}" for i, g in enumerate(given_lines)
    )
    step_text = "\n".join(
        f"{i}-қадам. {render(s, tpl, values, steps, final)}" for i, s in enumerate(tpl["steps"], start=1)
    )
    ans = format_answer(answer, tpl["round"], tpl["unit"])
    return f"**Берілгені:**\n{given_text}\n\n**Шешуі:**\n{step_text}\n\n**Жауабы:** {ans}."


def make_example(tpl: dict, w: int, values: dict) -> dict:
    raw, steps = solve(tpl, values)
    answer = rounded_float(raw, tpl["round"])
    question = build_question(tpl, w, values)
    solution = build_solution(tpl, w, values, steps, answer, raw)
    return {
        "template_id": tpl["id"],
        "wording": w,
        "area": tpl["area"],
        "skill": tpl["skill"],
        "kind": tpl["kind"],
        "track_b_family": tpl.get("track_b_family"),
        "difficulty": tpl["difficulty"],
        "question": question,
        "solution": solution,
        "answer": answer,
        "answer_text": format_answer(answer, tpl["round"], tpl["unit"]),
        "unit": tpl["unit"],
        "round": tpl["round"],
        "round_sentence": bool(tpl.get("round_sentence", True)),
        "tolerance": tolerance_for(tpl["round"]),
        "params": {k: v for k, v in values.items()},
        "steps": {k: rounded_float(v, 6) if isinstance(v, float) else v for k, v in steps.items()},
        "messages": [{"role": "user", "content": question}, {"role": "assistant", "content": solution}],
        "source": f"template:{tpl['id']}",
    }


def sample_valid(tpl: dict, rng: random.Random, seen: set) -> dict:
    hidden = {n for n, s in (tpl.get("vars") or {}).items() if s.get("hidden")}
    for _ in range(MAX_TRIES):
        values = sample_vars(tpl, rng)
        key = tuple(sorted((k, v) for k, v in values.items() if k not in hidden))
        if key in seen:
            continue
        try:
            raw, steps = solve(tpl, values)
        except (ValueError, ZeroDivisionError, OverflowError):
            continue
        if not checks_pass(tpl, values, raw, steps):
            continue
        seen.add(key)
        return values
    raise RuntimeError(f"{tpl['id']}: no valid sample in {MAX_TRIES} tries")


def generate_template(tpl: dict, fills: int = FILLS, seed: int = SEED) -> list[dict]:
    rng = random.Random(f"{seed}:{tpl['id']}")
    seen: set = set()
    dev = set(rng.sample(range(fills), DEV_PER_TEMPLATE)) if fills >= 20 else set()
    rows = []
    for f in range(fills):
        values = sample_valid(tpl, rng, seen)
        ex = make_example(tpl, f % len(tpl["wordings"]), values)
        ex["fill"] = f
        ex["split"] = "dev" if f in dev else "train"
        rows.append(ex)
    return rows


def generate(templates: list[dict] | None = None, fills: int = FILLS, seed: int = SEED) -> list[dict]:
    templates = templates if templates is not None else load_templates()
    rows = []
    for tpl in templates:
        rows.extend(generate_template(tpl, fills, seed))
    for i, row in enumerate(rows, start=1):
        row["id"] = f"D2-{i:05d}"
    return rows


KEYS = ["id", "template_id", "wording", "fill", "split", "area", "skill", "kind", "track_b_family",
        "difficulty", "question", "solution", "answer", "answer_text", "unit", "round", "round_sentence",
        "tolerance", "params", "steps", "messages", "source"]


def write_outputs(rows: list[dict], out_dir: Path = OUT) -> dict[str, list[dict]]:
    """dataset2.jsonl (all), train.jsonl and dev.jsonl. Same rows -> byte-identical files."""
    out_dir.mkdir(parents=True, exist_ok=True)
    files = {"dataset2.jsonl": rows,
             "train.jsonl": [r for r in rows if r["split"] == "train"],
             "dev.jsonl": [r for r in rows if r["split"] == "dev"]}
    for name, subset in files.items():
        with (out_dir / name).open("w", encoding="utf-8", newline="\n") as fh:
            for r in subset:
                fh.write(json.dumps({k: r[k] for k in KEYS}, ensure_ascii=False) + "\n")
    return files


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--fills", type=int, default=FILLS)
    ap.add_argument("--seed", type=int, default=SEED)
    ap.add_argument("--out", type=Path, default=OUT, help="output folder (default dataset2/out)")
    args = ap.parse_args()
    rows = generate(fills=args.fills, seed=args.seed)
    files = write_outputs(rows, args.out)
    n_tpl = len({r["template_id"] for r in rows})
    print(f"{len(rows)} examples from {n_tpl} templates "
          f"({len(files['train.jsonl'])} train, {len(files['dev.jsonl'])} dev) -> {args.out}")


if __name__ == "__main__":
    main()
