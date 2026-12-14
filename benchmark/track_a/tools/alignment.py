"""English reference sections for a kk passage (REFERENCE ONLY). No network, no LLM."""

from __future__ import annotations

import json
from pathlib import Path

MIN_CONFIDENCE = 0.5
HEADER = "REFERENCE ONLY. English section aligned to the Kazakh passage, to check meaning. Never copy or translate it."


def load_alignment(path: str | Path) -> dict[str, list[dict]]:
    """kk_section_id -> alignment rows, highest confidence first."""
    out: dict[str, list[dict]] = {}
    with open(path, encoding="utf-8") as f:
        for line in f:
            r = json.loads(line)
            out.setdefault(r["kk_section_id"], []).append(r)
    for rows in out.values():
        rows.sort(key=lambda r: (-r["confidence"], r["en_section_id"]))
    return out


def en_by_section(rows: list[dict]) -> dict[str, list[str]]:
    """English passage texts grouped by section id, in file order."""
    out: dict[str, list[str]] = {}
    for r in rows:
        if r["lang"] == "en":
            out.setdefault(r["section_id"], []).append(r["text"])
    return out


def get_en_reference(
    passage: dict,
    alignment: dict[str, list[dict]],
    en_sections: dict[str, list[str]],
    min_confidence: float = MIN_CONFIDENCE,
) -> str | None:
    """Text of the English sections aligned to the passage's section with confidence >= 0.5,
    headed REFERENCE ONLY, or None. `en_sections` comes from `en_by_section`."""
    links = [a for a in alignment.get(passage.get("section_id", ""), []) if a["confidence"] >= min_confidence]
    if not links:
        return None
    wanted = [a["en_section_id"] for a in links]
    parts = []
    for sid in wanted:
        texts = en_sections.get(sid, [])
        if texts:
            conf = next(a["confidence"] for a in links if a["en_section_id"] == sid)
            parts.append(f"[{sid}, confidence {conf:.2f}]\n" + "\n\n".join(texts))
    if not parts:
        return None
    return HEADER + "\n\n" + "\n\n".join(parts)
