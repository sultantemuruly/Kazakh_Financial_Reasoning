"""Render dataset2 v2: the v1 questions with solutions that use the calculator.

    uv run python dataset2/generate_v2.py            # writes dataset2/out/v2/ (gitignored)
    uv run python dataset2/generate_v2.py --show 4   # prints 4 examples per template, writes nothing

Questions, given lines, answers and the train/dev split are those of v1 (same templates, solvers and
seed), so a v1 dev question is never a v2 training question. Only the steps are new: they come from
templates_v2_kk.yaml, and calculator.py fills in every result:

    <calc>12500000*16/100</calc> = 2000000

The calculator works with the numbers as shown (10 significant digits), exactly as it will when the
model answers. check_solution() then compares the last result with the answer of the v1 solver.
The final answer has no spaces between digits (100902, not 100 902).
"""

from __future__ import annotations

import argparse
import json
import math
import re
from pathlib import Path

import yaml

import generate as v1
from calculator import calculate, show
from numfmt import rounded_float
from solvers import CONSTANTS

HERE = Path(__file__).resolve().parent
TEMPLATES = HERE / "templates_v2_kk.yaml"
TYPES = HERE.parent / "v2_types.yaml"
OUT = HERE / "out" / "v2"
KEYS = [*v1.KEYS[:2], "solver", *v1.KEYS[2:]]

# Whole periods needed: the last calculation is rounded up, and the last step says so in words.
ROUNDED_UP = {"loan_months_to_repay", "deposit_years_to_goal"}

# v1 rows left out of v2 (template, fill): with the calculator's 10 digits the last result rounds to
# 1 tenge more than the v1 answer, e.g. 6092772.499772 is shown as 6092772.5.
LEFT_OUT = {("pension_fv_monthly", 7), ("pension_fv_with_balance", 8), ("pension_fv_with_balance", 10),
            ("present_value_goal", 27)}

STEPS_HEADER = "**Шешуі:**\n"
CALC_SLOT = re.compile(r"\[\[(\w+)\|(.*?)\]\]")
CALC = re.compile(r"<calc>(.*?)</calc> = (-?\d+(?:\.\d+)?)")
PLAIN_EXPRESSION = re.compile(r"(?:[0-9.+\-*/^()]|ln|sqrt)+|irr\([0-9.+\-*/^(), ]+\)")
DIGIT_COMMA = re.compile(r"\d,\d")
SPACED_DIGITS = re.compile(r"\d[ \u00a0\u202f]\d")


def load_steps(path: Path = TEMPLATES) -> dict[str, list]:
    """Template id -> v2 steps. Refuses types that must stay out of training."""
    types = yaml.safe_load(TYPES.read_text(encoding="utf-8"))
    forbidden = {t["id"] for t in types["held_out"] + types["new_test"]}
    steps: dict[str, list[str]] = {}
    for t in yaml.safe_load(path.read_text(encoding="utf-8"))["templates"]:
        if t["id"] in forbidden:
            raise ValueError(f"{t['id']} is a held-out or new-test type")
        if t["id"] in steps:
            raise ValueError(f"{t['id']} appears twice")
        steps[t["id"]] = t["steps"]
    return steps


def choose_steps(steps: list, row: dict) -> list[str]:
    """Drop the conditional steps {when, text} whose condition is false for this row.

    Conditions use the names of the v1 checks: the variables, s_<solver step> and ans."""
    names = {**row["params"], **{f"s_{k}": v for k, v in row["steps"].items()}, "ans": row["answer"]}
    return [s if isinstance(s, str) else s["text"] for s in steps
            if isinstance(s, str) or v1._eval(s["when"], names)]


def render_steps(tpl: dict, steps: list[str], values: dict) -> list[str]:
    """The numbered step lines, with every [[name|expression]] calculated."""
    numbers = {k: show(v) for k, v in {**CONSTANTS, **values}.items() if isinstance(v, (int, float))}

    def number(m: re.Match) -> str:
        text = numbers[m[1]]
        return f"({text})" if text.startswith("-") else text

    lines = []
    for n, step in enumerate(steps, start=1):
        slots = list(CALC_SLOT.finditer(step))
        if len(slots) > 1:
            raise ValueError(f"{tpl['id']} step {n}: more than one calculation")
        if slots:
            slot = slots[0]
            expression = re.sub(r"\{(\w+)\}", number, slot[2])
            numbers[slot[1]] = show(calculate(expression))
            text = (v1.render(step[:slot.start()], tpl, values)
                    + f"<calc>{expression}</calc> = {numbers[slot[1]]}"
                    + v1.render(step[slot.end():], tpl, values))
        else:
            text = v1.render(step, tpl, values)
        lines.append(f"{n}-қадам. {text}")
    return lines


def check_solution(row: dict) -> None:
    """Recompute every <calc> from the finished text. Raises ValueError for the first problem."""
    def fail(why: str):
        raise ValueError(f"{row['id']}: {why}")

    text = row["solution"]
    calcs = CALC.findall(text)
    if not calcs or not len(calcs) == text.count("<calc>") == text.count("</calc>"):
        fail("a <calc> without a result, or no <calc> at all")
    for expression, result in calcs:
        if not PLAIN_EXPRESSION.fullmatch(expression) or DIGIT_COMMA.search(expression):
            fail(f"not a plain expression: {expression}")
        if show(calculate(expression)) != result:
            fail(f"{expression} is not {result}")
    last = float(calcs[-1][1])
    rounded = math.ceil(last) if row["template_id"] in ROUNDED_UP else rounded_float(last, row["round"])
    if rounded != row["answer"]:
        fail(f"last result {calcs[-1][1]} does not round to {row['answer']}")
    steps = text.split(STEPS_HEADER)[1].split("\n\n")[0].split("\n")
    if any(s.count("<calc>") > 1 for s in steps):
        fail("more than one calculation in a step")
    if row["difficulty"] == "easy" and len(steps) != 1:
        fail("an easy question has more than one step")
    if SPACED_DIGITS.search(text.rsplit("**Жауабы:**", 1)[1]):
        fail("spaces between digits in the final answer")


def convert(row: dict, tpl: dict, steps: list) -> dict:
    """A v1 row with its solution rewritten for the calculator."""
    given = row["solution"].split(STEPS_HEADER)[0]
    lines = "\n".join(render_steps(tpl, choose_steps(steps, row), row["params"]))
    answer_text = re.sub(r"(?<=\d) (?=\d)", "", row["answer_text"])
    solution = f"{given}{STEPS_HEADER}{lines}\n\n**Жауабы:** {answer_text}."
    new = {
        **row,
        "id": f"D2V2-{tpl['id']}-{row['fill']:02d}",
        "solver": tpl.get("solver", tpl["id"]),
        "solution": solution,
        "answer_text": answer_text,
        "messages": [{"role": "user", "content": row["question"]}, {"role": "assistant", "content": solution}],
    }
    check_solution(new)
    return new


def generate() -> list[dict]:
    """All v2 rows, train and dev, in the order of the v1 templates, without LEFT_OUT."""
    steps = load_steps()
    templates = [t for t in v1.load_templates() if t["id"] in steps]
    if unknown := set(steps) - {t["id"] for t in templates}:
        raise ValueError(f"not in templates_kk.yaml: {sorted(unknown)}")
    return [convert(row, tpl, steps[tpl["id"]]) for tpl in templates for row in v1.generate_template(tpl)
            if (tpl["id"], row["fill"]) not in LEFT_OUT]


def write_outputs(rows: list[dict], out_dir: Path = OUT) -> dict[str, int]:
    out_dir.mkdir(parents=True, exist_ok=True)
    files = {"dataset2_v2.jsonl": rows,
             "train.jsonl": [r for r in rows if r["split"] == "train"],
             "dev.jsonl": [r for r in rows if r["split"] == "dev"]}
    for name, subset in files.items():
        with (out_dir / name).open("w", encoding="utf-8", newline="\n") as fh:
            for r in subset:
                fh.write(json.dumps({k: r[k] for k in KEYS}, ensure_ascii=False) + "\n")
    return {name: len(subset) for name, subset in files.items()}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--show", type=int, default=0, metavar="N", help="print N examples per template, write nothing")
    args = ap.parse_args()
    rows = generate()
    if args.show:
        for r in rows:
            if r["fill"] < args.show:
                print(f"\n===== {r['id']} ({r['difficulty']}, {r['split']})\n{r['question']}\n\n{r['solution']}")
        return
    print(write_outputs(rows), "->", OUT)


if __name__ == "__main__":
    main()
