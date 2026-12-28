"""Leak check of the new calculation test against Track B, dataset2, dataset1 and any other rows.

    uv run --project datasets python eval/calc_test/check_leaks.py
    uv run --project datasets python eval/calc_test/check_leaks.py --rows datasets/dataset2/out/v2/dataset2.jsonl

A question is flagged when it shares a run of 8 words, or has a character 6-gram Jaccard similarity
of 0.30 or more, with one text (numbers count as equal). Same rules as datasets/dataset2/leak_check.py,
but stricter: no shared phrase is exempt. The comparison is symmetric, so it covers both directions.

It prints ids, types and scores only, never a question, so a session that writes training data can
run it. --show prints the shared words: only for the session that writes this test.
Exit code 1 if anything is flagged.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
DATASETS = REPO / "datasets"
_spec = importlib.util.spec_from_file_location("d2_leak_check", DATASETS / "dataset2" / "leak_check.py")
lk = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(lk)

ITEMS = HERE / "items.jsonl"


def read(path: Path) -> list[dict]:
    if not path.exists():
        sys.exit(f"{path} is missing: build it first, this check must not be skipped")
    with path.open(encoding="utf-8") as f:
        return [json.loads(line) for line in f]


def row_texts(rows: list[dict]) -> list[tuple[str, str, str]]:
    """(ref, group, text) for each question and each answer. One group: no phrase is exempt."""
    texts = []
    for i, r in enumerate(rows):
        parts = [r["question"], r["solution"]] if "solution" in r else [m["content"] for m in r["messages"]]
        texts += [(r.get("template_id") or r.get("id") or str(i), "all", p) for p in parts]
    return texts


def check(items: list[dict], texts: list[tuple[str, str, str]]) -> list[dict]:
    index = lk.TrackBIndex([(ref, "all", text) for ref, _, text in texts])
    return [{"id": i["id"], "type": i["type"], **index.check(i["question"])} for i in items]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--rows", type=Path, action="append", default=[], help="more training rows (.jsonl)")
    ap.add_argument("--show", action="store_true", help="print shared words (test authors only)")
    args = ap.parse_args()
    items = read(ITEMS)
    corpora = {
        "Track B": lk.track_b_docs(),
        "dataset2 v1": row_texts(read(DATASETS / "dataset2/out/dataset2.jsonl")),
        "dataset1": row_texts(read(DATASETS / "dataset1/out/dataset1.jsonl")),
        **{str(p): row_texts(read(p)) for p in args.rows},
    }
    flagged = 0
    for name, texts in corpora.items():
        results = check(items, texts)
        bad = [r for r in results if r["flagged"]]
        flagged += len(bad)
        top = max(results, key=lambda r: r["jaccard"])
        print(f"{name}: {len(texts)} texts, {len(bad)} of {len(items)} questions flagged, highest similarity "
              f"{top['jaccard']:.3f} ({top['type']} with {top['jaccard_ref']})")
        for r in bad:
            print(f"  {r['id']} {r['type']}: similarity {r['jaccard']:.3f}, {len(r['shared_8grams'])} shared 8-word runs")
            if args.show:
                print("     ", r["shared_8grams"][:4])
    return 1 if flagged else 0


if __name__ == "__main__":
    sys.exit(main())
