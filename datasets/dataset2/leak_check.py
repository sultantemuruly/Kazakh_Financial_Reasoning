"""Leak check of dataset2 against the frozen Track B benchmark.

    uv run python dataset2/leak_check.py                 # checks out/dataset2.jsonl, writes report.md
    uv run python dataset2/leak_check.py --no-report     # check only

Track B is read only to avoid it. Every rendered question and every rendered solution is
compared with every Track B item (benchmark/track_b/items.jsonl) and every Track B wording
template (benchmark/track_b/templates_kk.yaml), after the same normalisation:

    lowercase; drop the rounding sentence («Жауапты ... дөңгелектеңіз.»); numbers and
    {placeholders} -> one placeholder token; punctuation -> space.

A text is flagged when
  - it shares a word 8-gram with Track B, except 8-grams that occur in two or more distinct
    Track B templates (shared stock phrases, not one item's wording), or
  - its char 6-gram Jaccard similarity with any single Track B item or template is >= 0.30.

A flagged template must be reworded (DESIGN.md §Checks); this script exits 1 if anything is
flagged. Thresholds are the ones calibrated on 2026-12-17 and are fixed here, not options.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
TRACK_B = REPO / "benchmark" / "track_b"
OUT = HERE / "out" / "dataset2.jsonl"
REPORT = HERE / "report.md"

WORD_N = 8
CHAR_N = 6
JACCARD_MAX = 0.30
NUM = "0"

ROUNDING = re.compile(r"жауапты[^.?!]*?дөңгелектеңіз[.!]?")
PLACEHOLDER = re.compile(r"\{[^}]*\}")
NUMBER = re.compile(r"\d+(?:[ \u00a0]\d{3})*(?:[.,]\d+)?")
PUNCT = re.compile(r"[^\w\s]|_")
SPACES = re.compile(r"\s+")


def normalize(text: str) -> str:
    t = text.lower()
    t = ROUNDING.sub(" ", t)
    t = PLACEHOLDER.sub(f" {NUM} ", t)
    t = NUMBER.sub(f" {NUM} ", t)
    t = PUNCT.sub(" ", t)
    return SPACES.sub(" ", t).strip()


def word_ngrams(norm: str, n: int = WORD_N) -> set[tuple[str, ...]]:
    toks = norm.split()
    return {tuple(toks[i : i + n]) for i in range(len(toks) - n + 1)}


def char_ngrams(norm: str, n: int = CHAR_N) -> set[str]:
    return {norm[i : i + n] for i in range(len(norm) - n + 1)}


def jaccard(a: set, b: set) -> float:
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


# ------------------------------------------------------------------ Track B corpus


def track_b_docs(track_b: Path = TRACK_B) -> list[tuple[str, str, str]]:
    """(ref, template_id, text) for every Track B item and wording template."""
    docs = []
    with (track_b / "items.jsonl").open(encoding="utf-8") as fh:
        for line in fh:
            it = json.loads(line)
            docs.append((it["id"], it["template_id"], it["question"]))
    tpl = yaml.safe_load((track_b / "templates_kk.yaml").read_text(encoding="utf-8"))
    for t in tpl["templates"]:
        for i, w in enumerate(t.get("wordings") or []):
            docs.append((f"template:{t['id']}#{i}", t["id"], w))
    return docs


class TrackBIndex:
    def __init__(self, docs: list[tuple[str, str, str]]):
        gram_templates: dict[tuple, set[str]] = defaultdict(set)
        gram_ref: dict[tuple, str] = {}
        self.char_docs: dict[str, tuple[str, set[str]]] = {}  # normalized text -> (ref, char grams)
        for ref, tid, text in docs:
            norm = normalize(text)
            for g in word_ngrams(norm):
                gram_templates[g].add(tid)
                gram_ref.setdefault(g, ref)
            if norm not in self.char_docs:
                self.char_docs[norm] = (ref, char_ngrams(norm))
        self.exempt = {g for g, tids in gram_templates.items() if len(tids) >= 2}
        self.grams = {g: gram_ref[g] for g in gram_templates if g not in self.exempt}

    def check(self, text: str) -> dict:
        norm = normalize(text)
        shared = sorted(g for g in word_ngrams(norm) if g in self.grams)
        cg = char_ngrams(norm)
        best, best_ref = 0.0, None
        for ref, grams in self.char_docs.values():
            j = jaccard(cg, grams)
            if j > best:
                best, best_ref = j, ref
        return {
            "shared_8grams": [(" ".join(g), self.grams[g]) for g in shared],
            "jaccard": best,
            "jaccard_ref": best_ref,
            "flagged": bool(shared) or best >= JACCARD_MAX,
        }


# ------------------------------------------------------------------ dataset2


def check_rows(rows: list[dict], index: TrackBIndex | None = None) -> dict[str, dict]:
    """Per template: max Jaccard and shared 8-grams for questions and solutions separately."""
    index = index or TrackBIndex(track_b_docs())
    cache: dict[str, dict] = {}
    out: dict[str, dict] = {}
    for r in rows:
        t = out.setdefault(r["template_id"], {
            "skill": r["skill"], "kind": r["kind"], "area": r["area"], "n": 0, "flagged": 0,
            "q_jaccard": 0.0, "q_ref": None, "s_jaccard": 0.0, "s_ref": None, "shared": set(),
            "flagged_wordings": set(),
        })
        t["n"] += 1
        row_flag = False
        for part, key in (("question", "q"), ("solution", "s")):
            norm = normalize(r[part])
            res = cache.get(norm)
            if res is None:
                res = cache[norm] = index.check(r[part])
            if res["jaccard"] > t[f"{key}_jaccard"]:
                t[f"{key}_jaccard"], t[f"{key}_ref"] = res["jaccard"], res["jaccard_ref"]
            for g, ref in res["shared_8grams"]:
                t["shared"].add((part, g, ref))
            row_flag |= res["flagged"]
        if row_flag:
            t["flagged"] += 1
            t["flagged_wordings"].add(r["wording"])
    return out


def file_hashes(data: Path) -> dict[str, str]:
    """SHA-256 of the checked file and of train.jsonl / dev.jsonl next to it, when they exist."""
    out = {}
    for name in (data.name, "train.jsonl", "dev.jsonl"):
        f = data.parent / name
        if f.exists() and name not in out:
            out[name] = hashlib.sha256(f.read_bytes()).hexdigest()
    return out


def write_report(rows: list[dict], result: dict[str, dict], path: Path = REPORT, n_docs: int = 0,
                 hashes: dict[str, str] | None = None) -> None:
    from collections import Counter

    by_area = Counter()
    tpl_area: dict[str, tuple] = {}
    for r in rows:
        tpl_area[r["template_id"]] = (r["area"], r["skill"], r["kind"], r["difficulty"])
    for area, skill, kind, diff in tpl_area.values():
        by_area[(area, skill)] += 1
    areas = sorted({a for a, _ in by_area})
    split = Counter(r["split"] for r in rows)
    lines = [
        "# dataset2 report",
        "",
        "Written by `leak_check.py` from `out/dataset2.jsonl` (rebuilt with `generate.py`, which is gitignored).",
        "",
        f"- Templates: {len(tpl_area)} ({sum(1 for v in tpl_area.values() if v[1] == 'seen')} seen, "
        f"{sum(1 for v in tpl_area.values() if v[1] == 'new')} new, of which "
        f"{sum(1 for v in tpl_area.values() if v[2] == 'variant')} variant).",
        f"- Examples: {len(rows)} ({split['train']} train, {split['dev']} dev).",
        f"- Difficulty (templates): " + ", ".join(
            f"{d} {sum(1 for v in tpl_area.values() if v[3] == d)}" for d in ("easy", "medium", "hard")),
        *([f"- SHA-256 of the checked files: " + ", ".join(f"`{k}` {v}" for k, v in hashes.items()) + "."]
          if hashes else []),
        "",
        "## Templates per area",
        "",
        "| Area | seen | new | total |",
        "|---|---|---|---|",
    ]
    for a in areas:
        s, n = by_area[(a, "seen")], by_area[(a, "new")]
        lines.append(f"| {a} | {s} | {n} | {s + n} |")
    lines.append(f"| **total** | {sum(v for (a, k), v in by_area.items() if k == 'seen')} | "
                 f"{sum(v for (a, k), v in by_area.items() if k == 'new')} | {len(tpl_area)} |")
    n_flag = sum(t["flagged"] for t in result.values())
    lines += [
        "",
        "## Leak check against Track B",
        "",
        f"Every question and solution ({len(rows)} each) against all {n_docs} Track B items "
        f"and wording templates. Word {WORD_N}-grams shared with Track B (except those in two or more Track B "
        f"templates) and char {CHAR_N}-gram Jaccard ≥ {JACCARD_MAX:.2f} are flagged.",
        "",
        f"**Flagged examples: {n_flag}.**",
        "",
    ]
    for skill in ("seen", "new"):
        lines += [f"### {skill} templates", "",
                  "| Template | Max Jaccard (question) | Closest Track B | Max Jaccard (solution) | Shared 8-grams | Flagged |",
                  "|---|---|---|---|---|---|"]
        for tid, t in sorted(result.items(), key=lambda kv: -kv[1]["q_jaccard"]):
            if t["skill"] != skill:
                continue
            lines.append(f"| `{tid}` | {t['q_jaccard']:.3f} | {t['q_ref']} | {t['s_jaccard']:.3f} | "
                         f"{len(t['shared'])} | {t['flagged']} |")
        lines.append("")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def load_rows(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as fh:
        return [json.loads(line) for line in fh]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--input", type=Path, default=OUT)
    ap.add_argument("--no-report", action="store_true")
    args = ap.parse_args()
    rows = load_rows(args.input)
    docs = track_b_docs()
    result = check_rows(rows, TrackBIndex(docs))
    if not args.no_report:
        write_report(rows, result, n_docs=len(docs), hashes=file_hashes(args.input))
    flagged = {tid: t for tid, t in result.items() if t["flagged"]}
    top = sorted(result.items(), key=lambda kv: -max(kv[1]["q_jaccard"], kv[1]["s_jaccard"]))[:8]
    for tid, t in top:
        print(f"{tid:32s} q={t['q_jaccard']:.3f} ({t['q_ref']}) s={t['s_jaccard']:.3f} 8g={len(t['shared'])}")
    if flagged:
        print(f"\nFLAGGED {sum(t['flagged'] for t in flagged.values())} examples in {len(flagged)} templates:")
        for tid, t in flagged.items():
            print(f"  {tid}: wordings {sorted(t['flagged_wordings'])}, jaccard q={t['q_jaccard']:.3f} "
                  f"s={t['s_jaccard']:.3f}")
            for part, g, ref in sorted(t["shared"])[:5]:
                print(f"     {part}: «{g}» ({ref})")
        return 1
    print(f"\nNo example flagged ({len(rows)} questions and {len(rows)} solutions checked).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
