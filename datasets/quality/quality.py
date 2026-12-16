"""Quality filter: drop training-pool passages that are too short or made mostly of fragments.

Reads overlap/passages.clean.jsonl (the passages that passed the overlap check) and drops a
passage when either rule fires:

  short      it has fewer than MIN_WORDS words (whitespace-separated, as in the extract report) and
             is not complete text. Complete means: at least MIN_COMPLETE_WORDS words, under
             COMPLETE_FRAGMENT_SHARE of them in fragments, it starts like a sentence (not lower case,
             which marks the tail of a sentence cut at a page break) and does not end with ':' (an
             introduction to a table or list that was not kept). Short complete passages, such as
             one-sentence law articles and definitions, are kept.
  fragments  at least FRAGMENT_SHARE of its words sit in fragment units. Units are the passage's
             paragraphs, split again at bullet marks (•), with a unit that starts in lower case
             joined to the one before it when that one does not end a sentence (text cut by a page
             or column break). A unit is a fragment when it does not end like a sentence or a list
             item (. ! ? … : ;, optionally followed by a closing quote or bracket). Broken bullet
             lists, table rows read as text, running headers and lists of names end without
             punctuation; a short heading inside a normal passage only adds a few fragment words.

Before the rules run, a few characters left by broken PDF fonts are fixed (CHAR_FIXES, and
SOURCE_CHAR_FIXES for one document whose font maps ә to Ɛ and » to ¬). Bullet glyphs become •.
The kept passages carry the fixed text.

Writes (from datasets/):
  quality/passages.jsonl   the passages that passed (gitignored); later steps read this file
  quality/dropped.jsonl    dropped passage ids with the rule, word count and fragment share (gitignored)
  quality/report.md        counts per source, a threshold table and short samples (committed)

Usage (from datasets/):
    uv run python quality/quality.py
    uv run python quality/quality.py --min-words 40 --fragment-share 0.5

No network, no LLM calls; deterministic.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATASETS = HERE.parent

INPUT = DATASETS / "overlap/passages.clean.jsonl"
KEPT = HERE / "passages.jsonl"
DROPPED = HERE / "dropped.jsonl"
REPORT = HERE / "report.md"

MIN_WORDS = 30
FRAGMENT_SHARE = 0.5
MIN_COMPLETE_WORDS = 8
COMPLETE_FRAGMENT_SHARE = 0.2
SAMPLE_WORDS = 15  # samples in the committed report are short quotes
SAMPLES_PER_RULE = 8
GRID_MIN_WORDS = (20, 30, 40, 50)
GRID_FRAGMENT_SHARE = (0.4, 0.5, 0.6)

# Latin schwa for Cyrillic ә, and bullet glyphs (incl. C1 control characters) that fonts leave behind.
CHAR_FIXES = {"ə": "ә", "Ə": "Ә", **{c: "•" for c in "‣■◆▪●◦Ǹΐ"}, **{chr(c): "•" for c in range(0x80, 0xA0)}}
SOURCE_CHAR_FIXES = {"bcc_fs_2024": {"Ɛ": "ә", "¬": "»"}}

WORD = re.compile(r"\S+")
SENTENCE_END = re.compile(r"[.!?…:;]['\"»”’)\]]*$")
BULLET = re.compile(r"(?:^|\s)•\s*")
LOWER_START = re.compile(r"^['\"«“(]*[a-zа-яёәғқңөұүһі]")


def fix_chars(text: str, source_id: str) -> tuple[str, int]:
    """Apply the character fixes; return the text and the number of characters changed."""
    table = {**CHAR_FIXES, **SOURCE_CHAR_FIXES.get(source_id, {})}
    n = sum(1 for ch in text if ch in table)
    if n:
        text = "".join(table.get(ch, ch) for ch in text)
    return text, n


def word_count(text: str) -> int:
    return len(WORD.findall(text))


def units(text: str) -> list[str]:
    """Paragraphs split at bullet marks; a lower-case start continues an unfinished unit."""
    out: list[str] = []
    for para in text.split("\n\n"):
        for i, u in enumerate(BULLET.split(para)):
            u = u.strip()
            if not u:
                continue
            if out and i == 0 and not SENTENCE_END.search(out[-1]) and LOWER_START.match(u):
                out[-1] = f"{out[-1]} {u}"
            else:
                out.append(u)
    return out


def is_fragment(unit: str) -> bool:
    return not SENTENCE_END.search(unit.rstrip())


def measure(text: str) -> dict:
    """Word count, the share of words in fragment units, and how the passage starts and ends."""
    words = frag = 0
    for u in units(text):
        n = word_count(u)
        words += n
        if is_fragment(u):
            frag += n
    stripped = text.strip()
    return {
        "words": words,
        "fragment_share": round(frag / words, 3) if words else 1.0,
        "lower_start": bool(LOWER_START.match(stripped)),
        "colon_end": stripped.endswith(":"),
    }


def is_complete(m: dict) -> bool:
    return (
        m["words"] >= MIN_COMPLETE_WORDS
        and m["fragment_share"] < COMPLETE_FRAGMENT_SHARE
        and not m["lower_start"]
        and not m["colon_end"]
    )


def verdict(m: dict, min_words: int, fragment_share: float) -> str | None:
    """The rule that drops the passage, or None to keep it. 'short' is checked first."""
    if m["words"] < min_words and not is_complete(m):
        return "short"
    if m["fragment_share"] >= fragment_share:
        return "fragments"
    return None


def read_jsonl(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def write_jsonl(path: Path, rows: list[dict]) -> None:
    with path.open("w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def snippet(text: str, n: int = SAMPLE_WORDS) -> str:
    words = " ".join(text.split()).split(" ")
    s = " ".join(words[:n]) + (" …" if len(words) > n else "")
    return s.replace("|", "\\|")


def run(min_words: int, fragment_share: float) -> str:
    if not INPUT.exists():
        raise SystemExit(f"{INPUT} is missing. Run overlap/overlap.py first.")
    pool = sorted(read_jsonl(INPUT), key=lambda p: p["passage_id"])
    fixes: Counter = Counter()
    for p in pool:
        p["text"], n = fix_chars(p["text"], p["source_id"])
        p["char_count"] = len(p["text"])
        fixes[p["source_id"]] += n
    measured = [(p, measure(p["text"])) for p in pool]

    kept, dropped = [], []
    per_source: dict[str, Counter] = defaultdict(Counter)
    samples: dict[str, list[tuple[dict, dict]]] = defaultdict(list)
    for p, m in measured:
        c = per_source[p["source_id"]]
        c["passages"] += 1
        c["words"] += m["words"]
        rule = verdict(m, min_words, fragment_share)
        if rule is None:
            kept.append(p)
            c["kept"] += 1
            c["kept_words"] += m["words"]
            if m["words"] < min_words:
                samples["kept short"].append((p, m))
        else:
            dropped.append({"passage_id": p["passage_id"], "source_id": p["source_id"], "rule": rule, **m})
            c[rule] += 1
            samples[rule].append((p, m))

    write_jsonl(KEPT, kept)
    write_jsonl(DROPPED, dropped)

    total_words = sum(m["words"] for _, m in measured)
    kept_words = sum(c["kept_words"] for c in per_source.values())
    n_short = sum(1 for d in dropped if d["rule"] == "short")
    n_frag = len(dropped) - n_short
    lines = [
        "# Quality filter: training pool",
        "",
        "Generated by `datasets/quality/quality.py` from `overlap/passages.clean.jsonl`. A passage is dropped "
        f"when it has fewer than {min_words} words and is not a complete sentence or two (*short*), or when at "
        f"least {fragment_share:.0%} of its words are in paragraphs or bullet items that do not end like a sentence "
        "or list item (*fragments*: broken bullet lists, table rows read as text, headers). Short passages are "
        f"kept when they have at least {MIN_COMPLETE_WORDS} words, under {COMPLETE_FRAGMENT_SHARE:.0%} fragments, "
        "start like a sentence and do not end with a colon.",
        "",
        f"Totals: {len(pool)} passages ({total_words:,} words), {len(kept)} kept ({kept_words:,} words), "
        f"{n_short} dropped as short, {n_frag} dropped as fragments.",
        "",
        "## Per source",
        "",
        "*Char fixes* counts characters replaced before the rules ran (Latin ә look-alikes, broken font glyphs, bullet glyphs).",
        "",
        "| source | passages | kept | short | fragments | words kept | char fixes |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for sid in sorted(per_source):
        c = per_source[sid]
        share = c["kept_words"] / c["words"] if c["words"] else 0
        lines.append(
            f"| {sid} | {c['passages']} | {c['kept']} | {c['short']} | {c['fragments']} | "
            f"{c['kept_words']:,} ({share:.0%}) | {fixes[sid]} |"
        )

    lines += [
        "",
        "## Other thresholds",
        "",
        "Passages dropped (words lost) for other settings, to help pick the limits.",
        "",
        "| min words | " + " | ".join(f"fragments ≥ {s:.0%}" for s in GRID_FRAGMENT_SHARE) + " |",
        "|---:|" + "---:|" * len(GRID_FRAGMENT_SHARE),
    ]
    for mw in GRID_MIN_WORDS:
        cells = []
        for fs in GRID_FRAGMENT_SHARE:
            out = [m for _, m in measured if verdict(m, mw, fs)]
            cells.append(f"{len(out)} ({sum(m['words'] for m in out):,})")
        lines.append(f"| {mw} | " + " | ".join(cells) + " |")

    lines += ["", "## Samples of dropped passages", "", f"First {SAMPLE_WORDS} words of a spread of dropped passages per rule, and of short passages that were kept as complete.", ""]
    for rule in ("short", "fragments", "kept short"):
        rows = samples.get(rule, [])
        step = max(1, len(rows) // SAMPLES_PER_RULE)
        picked = rows[::step][:SAMPLES_PER_RULE]
        lines += [f"### {rule} ({len(rows)})", "", "| passage | words | fragment share | start |", "|---|---:|---:|---|"]
        for p, m in picked:
            lines.append(f"| `{p['passage_id']}` | {m['words']} | {m['fragment_share']:.0%} | {snippet(p['text'])} |")
        if not picked:
            lines.append("| – | – | – | – |")
        lines.append("")

    text = "\n".join(lines).rstrip() + "\n"
    REPORT.write_text(text, encoding="utf-8")
    return text


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--min-words", type=int, default=MIN_WORDS, help=f"drop passages below this many words (default {MIN_WORDS})")
    ap.add_argument("--fragment-share", type=float, default=FRAGMENT_SHARE,
                    help=f"drop passages with at least this share of words in fragments (default {FRAGMENT_SHARE})")
    args = ap.parse_args(argv)
    text = run(args.min_words, args.fragment_share)
    print(text.split("\n## ")[0].strip().splitlines()[-1])
    print(f"Report: {REPORT.relative_to(DATASETS)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
