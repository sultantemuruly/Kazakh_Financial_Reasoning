"""Concepts already covered in a run (so the writer can avoid near-duplicates). No network."""

from __future__ import annotations

import json
from pathlib import Path


def list_covered_concepts(run_dir: str | Path, topic: str | None = None) -> list[dict]:
    """Accepted items so far in this run: term, subtype and question, sorted by item id.
    Limited to one topic if given."""
    path = Path(run_dir) / "candidates.jsonl"
    if not path.exists():
        return []
    out = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            r = json.loads(line)
            if topic is None or r["topic"] == topic:
                out.append(
                    {"id": r["id"], "key_terms_kk": r["key_terms_kk"], "subtype": r["subtype"], "question_kk": r["question_kk"]}
                )
    return sorted(out, key=lambda r: r["id"])
