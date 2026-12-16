"""N-gram overlap check: drop training-pool passages that repeat benchmark text.

Compares every passage in datasets/extract/passages.jsonl with:

  items  every benchmark item: Track A final items (question, context, options, evidence
         quote) and all Track B items (question text) plus the Track B wording templates.
         A passage that shares any ITEM_N-word sequence with an item is dropped.
  docs   the text of every blocklisted benchmark document (benchmark/extract/passages.jsonl,
         kk only). A passage is dropped when at least DOC_SHARE of its DOC_N-word sequences
         also occur in those documents.

Text is compared after NFC, lower-casing, Latin/Cyrillic look-alike fixes and masking every
number as 0, so Track B wording matches whatever figures it was filled with.

Writes (from datasets/):
  overlap/passages.clean.jsonl   the passages that passed (gitignored)
  overlap/dropped.jsonl          dropped passage ids, reason and the matching n-gram (gitignored)
  overlap/report.md              counts per source and the most frequent matches (committed)

Usage (from datasets/):
    uv run python overlap/overlap.py
    uv run python overlap/overlap.py --item-n 8 --doc-n 13 --doc-share 0.1

No network, no LLM calls; deterministic.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
DATASETS = HERE.parent
BENCH = DATASETS.parent / "benchmark"

POOL_PASSAGES = DATASETS / "extract/passages.jsonl"
TRACK_A = BENCH / "track_a/final/items.jsonl"
TRACK_B = BENCH / "track_b/items.jsonl"
TRACK_B_TEMPLATES = BENCH / "track_b/templates_kk.yaml"
BENCH_PASSAGES = BENCH / "extract/passages.jsonl"
BLOCKLIST = BENCH / "sources/benchmark_blocklist.yaml"

CLEAN = HERE / "passages.clean.jsonl"
DROPPED = HERE / "dropped.jsonl"
REPORT = HERE / "report.md"

# Clean documents already extracted by the benchmark (never used by an item, see PLAN.md).
# They join the pool from benchmark/extract/passages.jsonl and go through the same check.
BENCHMARK_CLEAN_DOCS = ("tax_code_2026", "kmg_ar_2024", "kegoc_fs_2024", "kdif_fs_2023", "kdif_ar_2023")

ITEM_N = 8
DOC_N = 13
DOC_SHARE = 0.10
TOP_MATCHES = 25

TOKEN = re.compile(r"[^\W_]+")
NUMBER = re.compile(r"\d+(?:[   .,]\d+)*")
PLACEHOLDER = re.compile(r"\{[^{}]*\}")
BREAK = "‖"  # splits n-grams at template placeholders
# Latin look-alikes inside Cyrillic words (the extractor fixes these too; items may not be fixed).
LOOKALIKE = str.maketrans({"a": "а", "e": "е", "o": "о", "p": "р", "c": "с", "x": "х", "y": "у", "i": "і", "h": "һ"})


def tokens(text: str) -> list[str]:
    """Normalised word tokens. Numbers become '0'; BREAK survives as its own token."""
    t = unicodedata.normalize("NFC", text).lower()
    t = NUMBER.sub(" 0 ", t)
    out = []
    for raw in t.split():
        if raw == BREAK:
            out.append(BREAK)
            continue
        for w in TOKEN.findall(raw):
            if re.search(r"[а-яёәғқңөұүһі]", w) and re.search(r"[a-z]", w):
                w = w.translate(LOOKALIKE)
            out.append(w)
    return out


def ngrams(toks: list[str], n: int) -> list[tuple[str, ...]]:
    grams = []
    for i in range(len(toks) - n + 1):
        g = tuple(toks[i : i + n])
        if BREAK not in g:
            grams.append(g)
    return grams


# --------------------------------------------------------------------------- benchmark text

def read_jsonl(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def item_texts() -> list[tuple[str, str]]:
    """(item id, text) for every benchmark item and Track B template wording."""
    out: list[tuple[str, str]] = []
    for it in read_jsonl(TRACK_A):
        parts = [it.get("question_kk", ""), it.get("context_kk", "")]
        parts += list((it.get("options_kk") or {}).values())
        parts.append((it.get("source") or {}).get("evidence_quote", ""))
        for p in parts:
            if p:
                out.append((it["id"], p))
    for it in read_jsonl(TRACK_B):
        out.append((it["id"], it["question"]))
    out += template_texts(yaml.safe_load(TRACK_B_TEMPLATES.read_text(encoding="utf-8")))
    return out


def template_texts(doc: dict) -> list[tuple[str, str]]:
    """Track B wording templates, with {placeholders} turned into n-gram breaks."""
    out: list[tuple[str, str]] = []
    for t in doc.get("templates", []):
        for i, w in enumerate(t.get("wordings", [])):
            out.append((f"template:{t['id']}:{i}", PLACEHOLDER.sub(f" {BREAK} ", w)))
    return out


def benchmark_doc_texts() -> list[tuple[str, str]]:
    blocked = {d["source_id"] for d in yaml.safe_load(BLOCKLIST.read_text(encoding="utf-8"))["documents"]}
    if not BENCH_PASSAGES.exists():
        raise SystemExit(
            f"{BENCH_PASSAGES} is missing. Build it first: cd benchmark && uv run python extract/extract.py"
        )
    rows = [p for p in read_jsonl(BENCH_PASSAGES) if p["source_id"] in blocked and p["lang"] == "kk"]
    missing = blocked - {p["source_id"] for p in rows}
    if missing:
        raise SystemExit(f"benchmark passages lack blocklisted documents {sorted(missing)}; re-run the benchmark extract")
    return [(p["passage_id"], p["text"]) for p in rows]


# --------------------------------------------------------------------------- check

def build_index(texts: list[tuple[str, str]], n: int) -> dict[tuple[str, ...], str]:
    index: dict[tuple[str, ...], str] = {}
    for tid, text in texts:
        for g in ngrams(tokens(text), n):
            index.setdefault(g, tid)
    return index


def check_passage(text: str, item_idx: dict, doc_idx: dict, item_n: int, doc_n: int, doc_share: float) -> dict | None:
    """None if the passage is clean, else {reason, match, benchmark_ref, share}."""
    toks = tokens(text)
    for g in ngrams(toks, item_n):
        if g in item_idx:
            return {"reason": "item", "match": " ".join(g), "benchmark_ref": item_idx[g], "share": None}
    grams = ngrams(toks, doc_n)
    if grams and doc_idx:
        hits = [g for g in grams if g in doc_idx]
        share = len(hits) / len(grams)
        if share >= doc_share:
            refs = Counter(doc_idx[g] for g in hits).most_common(1)[0][0]
            return {"reason": "doc", "match": " ".join(hits[0]), "benchmark_ref": refs, "share": round(share, 3)}
    return None


def write_jsonl(path: Path, rows: list[dict]) -> None:
    with path.open("w", encoding="utf-8", newline="\n") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def run(item_n: int, doc_n: int, doc_share: float) -> str:
    if not POOL_PASSAGES.exists():
        raise SystemExit(f"{POOL_PASSAGES} is missing. Run extract/extract.py first.")
    pool = read_jsonl(POOL_PASSAGES)
    pool_ids = {p["source_id"] for p in pool}
    pool += [
        p for p in read_jsonl(BENCH_PASSAGES)
        if p["source_id"] in BENCHMARK_CLEAN_DOCS and p["lang"] == "kk" and p["source_id"] not in pool_ids
    ]
    items = item_texts()
    docs = benchmark_doc_texts()
    item_idx = build_index(items, item_n)
    doc_idx = build_index(docs, doc_n)

    kept, dropped = [], []
    per_source: dict[str, Counter] = defaultdict(Counter)
    top = Counter()
    for p in pool:
        res = check_passage(p["text"], item_idx, doc_idx, item_n, doc_n, doc_share)
        per_source[p["source_id"]]["passages"] += 1
        if res is None:
            kept.append(p)
            per_source[p["source_id"]]["kept"] += 1
        else:
            dropped.append({"passage_id": p["passage_id"], "source_id": p["source_id"], **res})
            per_source[p["source_id"]][f"dropped_{res['reason']}"] += 1
            top[(res["reason"], res["match"], res["benchmark_ref"])] += 1

    write_jsonl(CLEAN, kept)
    write_jsonl(DROPPED, dropped)

    lines = [
        "# Overlap check: training pool vs benchmark",
        "",
        "Generated by `datasets/overlap/overlap.py`. A passage is dropped when it shares any "
        f"{item_n}-word sequence with a benchmark item or Track B template (*item*), or when at least "
        f"{doc_share:.0%} of its {doc_n}-word sequences occur in a blocklisted benchmark document (*doc*). "
        "Numbers are masked before comparing.",
        "",
        f"Pool: `datasets/extract/passages.jsonl` plus the clean documents already extracted by the benchmark "
        f"({', '.join(BENCHMARK_CLEAN_DOCS)}).",
        "",
        f"Benchmark side: {len(items)} item and template texts ({len(item_idx)} distinct {item_n}-grams), "
        f"{len(docs)} benchmark document passages ({len(doc_idx)} distinct {doc_n}-grams).",
        "",
        "| source | passages | kept | dropped (item) | dropped (doc) |",
        "|---|---:|---:|---:|---:|",
    ]
    for sid in sorted(per_source):
        c = per_source[sid]
        lines.append(f"| {sid} | {c['passages']} | {c['kept']} | {c['dropped_item']} | {c['dropped_doc']} |")
    lines += [
        "",
        f"Totals: {len(pool)} passages, {len(kept)} kept, "
        f"{sum(1 for d in dropped if d['reason'] == 'item')} dropped for item overlap, "
        f"{sum(1 for d in dropped if d['reason'] == 'doc')} dropped for document overlap.",
        "",
        f"## Most frequent matches (top {TOP_MATCHES})",
        "",
        "The matching n-gram is shown normalised (lower case, numbers as 0). Item matches quote benchmark text, "
        "which is public; document matches are short spans.",
        "",
        "| reason | count | n-gram | benchmark ref |",
        "|---|---:|---|---|",
    ]
    for (reason, match, ref), n in top.most_common(TOP_MATCHES):
        lines.append(f"| {reason} | {n} | {match} | `{ref}` |")
    if not top:
        lines.append("| – | 0 | – | – |")
    text = "\n".join(lines) + "\n"
    REPORT.write_text(text, encoding="utf-8")
    return text


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--item-n", type=int, default=ITEM_N, help=f"n-gram size for items (default {ITEM_N})")
    ap.add_argument("--doc-n", type=int, default=DOC_N, help=f"n-gram size for benchmark documents (default {DOC_N})")
    ap.add_argument("--doc-share", type=float, default=DOC_SHARE, help=f"drop share for documents (default {DOC_SHARE})")
    args = ap.parse_args(argv)
    print(run(args.item_n, args.doc_n, args.doc_share))
    return 0


if __name__ == "__main__":
    sys.exit(main())
