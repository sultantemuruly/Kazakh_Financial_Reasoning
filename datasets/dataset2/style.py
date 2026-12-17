"""Style checks for rendered dataset2 examples (docs/kazakh_style_guide.md).

    uv run python dataset2/style.py        # checks out/dataset2.jsonl, prints a summary

Two levels:
  errors   – leftover {placeholders}, a missing or wrong rounding sentence, a broken solution
             layout, "-0" or "nan" in the text. generate.py must never produce these.
  warnings – rules a reviewer should look at but that are not always wrong: Latin letters
             inside a Cyrillic word, a case suffix glued to a bare number, sentences over
             35 words, terms the style guide asks to avoid.
"""

from __future__ import annotations

import json
import re
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "out" / "dataset2.jsonl"

ROUND_WORDS = {0: "бүтін санға", 1: "ондық үлеске", 2: "жүздік үлеске", 3: "мыңдық үлеске"}

LEFTOVER = re.compile(r"[{}]")
NEG_ZERO = re.compile(r"(?<![\d,])-0(?:,0+)?(?![\d,])")
NAN = re.compile(r"\b(?:nan|inf)\b", re.I)
MIXED_SCRIPT = re.compile(r"[а-яәғқңөұүһі][a-z]|[a-z][а-яәғқңөұүһі]", re.I)
# a bare number followed by a hyphenated case suffix, e.g. "450-ге"; ordinals ("3-жыл", "5-қадам")
# and percents ("12%-ға") are fine and are excluded below.
NUMBER_SUFFIX = re.compile(r"\d-(?:ге|ке|ға|қа|де|те|да|та|ден|тен|дан|тан|нен|нан|ні|ны|нің|ның)\b")
AVOID = ["ставка", "период", "генерациялайды", "қайтарым", "үшін берілді"]
SENTENCE = re.compile(r"[^.?!\n]+[.?!]")
MAX_WORDS = 35


def rounding_ok(question: str, rnd: int, round_sentence: bool = True) -> bool:
    """Exactly one §3.6 sentence, at the end, with the right precision (or none if the template opts out)."""
    n = question.count("дөңгелектеңіз")
    if not round_sentence:
        return n == 0
    tail = re.search(r"Жауапты (?:[^.?!]* беріп, )?(\S+ \S+) дейін дөңгелектеңіз\.$", question)
    return n == 1 and tail is not None and tail.group(1) == ROUND_WORDS[rnd]


def check_example(ex: dict) -> tuple[list[str], list[str]]:
    errors, warnings = [], []
    q, s = ex["question"], ex["solution"]
    for name, text in (("question", q), ("solution", s)):
        if LEFTOVER.search(text):
            errors.append(f"{name}: leftover brace")
        if NAN.search(text):
            errors.append(f"{name}: nan/inf")
        if NEG_ZERO.search(text):
            errors.append(f"{name}: negative zero")
        if MIXED_SCRIPT.search(text):
            warnings.append(f"{name}: Latin letter inside a Cyrillic word")
        m = NUMBER_SUFFIX.search(text)
        if m and not re.search(r"\d+-(?:жыл|ай|қадам|нұсқа|күн|тоқсан)", text[m.start() - 3 : m.end() + 6]):
            warnings.append(f"{name}: case suffix on a bare number «{m.group(0)}»")
        for term in AVOID:
            if term in text.lower():
                warnings.append(f"{name}: avoided term «{term}»")
    for sent in SENTENCE.findall(q):
        if len(sent.split()) > MAX_WORDS:
            warnings.append(f"question: sentence of {len(sent.split())} words")
    rs = ex.get("round_sentence", True)
    if not rounding_ok(q, ex["round"], rs):
        errors.append("question: rounding sentence missing or wrong")
    if not (s.startswith("**Берілгені:**") and "**Шешуі:**" in s and "**Жауабы:**" in s and "1-қадам." in s):
        errors.append("solution: layout")
    if not s.rstrip().endswith(f"**Жауабы:** {ex['answer_text']}."):
        errors.append("solution: answer line does not match answer_text")
    return errors, warnings


def check_rows(rows: list[dict]) -> tuple[Counter, Counter, dict]:
    err, warn, examples = Counter(), Counter(), {}
    for ex in rows:
        e, w = check_example(ex)
        for msg in e:
            err[(ex["template_id"], msg)] += 1
            examples.setdefault((ex["template_id"], msg), ex["id"])
        for msg in w:
            warn[(ex["template_id"], msg)] += 1
            examples.setdefault((ex["template_id"], msg), ex["id"])
    return err, warn, examples


def main() -> int:
    rows = [json.loads(line) for line in OUT.open(encoding="utf-8")]
    err, warn, examples = check_rows(rows)
    for (tid, msg), n in sorted(warn.items()):
        print(f"WARN  {tid}: {msg} ×{n} (e.g. {examples[(tid, msg)]})")
    for (tid, msg), n in sorted(err.items()):
        print(f"ERROR {tid}: {msg} ×{n} (e.g. {examples[(tid, msg)]})")
    print(f"{len(rows)} examples: {sum(err.values())} errors, {sum(warn.values())} warnings")
    return 1 if err else 0


if __name__ == "__main__":
    sys.exit(main())
