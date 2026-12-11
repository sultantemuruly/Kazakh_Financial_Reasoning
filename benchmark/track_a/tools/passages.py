"""Passage loading, filtering, neighbours and BM25 search (DESIGN §2, §3). No network, no LLM."""

from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from functools import lru_cache
from pathlib import Path

from rank_bm25 import BM25Okapi

from tools.terms import term_stem

WORD = re.compile(r"\w+", re.UNICODE)
SENTENCE_END = re.compile(r"(?<=[.!?…])\s+(?=[«\"(]?[А-ЯӘҒҚҢӨҰҮҺІA-Z0-9])")
CHART_LABEL = re.compile(r"^[\d\s.,%()\-–—:/]+$")


def load_passages(path: str | Path, langs: tuple[str, ...] = ("kk", "en")) -> list[dict]:
    """Read passages.jsonl, keeping rows whose `lang` is in `langs`, in file order."""
    rows = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            r = json.loads(line)
            if r["lang"] in langs:
                rows.append(r)
    return rows


def word_count(text: str) -> int:
    return len(WORD.findall(text))


def cyrillic_share(text: str) -> float:
    """Share of letters that are Cyrillic."""
    letters = [c for c in text if c.isalpha()]
    if not letters:
        return 0.0
    cyr = sum(1 for c in letters if "CYRILLIC" in unicodedata.name(c, ""))
    return cyr / len(letters)


def digit_share(text: str) -> float:
    """Share of non-space characters that are digits."""
    chars = [c for c in text if not c.isspace()]
    return sum(c.isdigit() for c in chars) / len(chars) if chars else 0.0


def looks_like_chart_label(title: str | None) -> bool:
    """A section title that is mostly numbers, or very short with no letters, is a chart label."""
    if not title:
        return False
    t = title.strip()
    letters = sum(c.isalpha() for c in t)
    return bool(CHART_LABEL.match(t)) or letters < 3 or digit_share(t) > 0.4


def passes_filter(p: dict, pool: set[str], cfg: dict) -> bool:
    """DESIGN §2 filter_passages: kk, in the source pool, 80-450 words, >=70% Cyrillic letters,
    <25% digits, section title not a chart label."""
    if p["lang"] != "kk" or p["source_id"] not in pool:
        return False
    n = word_count(p["text"])
    if not cfg["min_words"] <= n <= cfg["max_words"]:
        return False
    if cyrillic_share(p["text"]) < cfg["min_cyrillic_share"]:
        return False
    if digit_share(p["text"]) >= cfg["max_digit_share"]:
        return False
    return not looks_like_chart_label(p.get("section_title"))


def filter_passages(rows: list[dict], pool: list[str], cfg: dict) -> list[dict]:
    pool_set = set(pool)
    return sorted((p for p in rows if passes_filter(p, pool_set, cfg)), key=lambda p: p["passage_id"])


def passage_sha256(p: dict) -> str:
    return hashlib.sha256(p["text"].encode("utf-8")).hexdigest()


def split_sentences(text: str) -> list[str]:
    """Split a passage into sentences (paragraph breaks always split)."""
    out = []
    for para in re.split(r"\n\s*\n", text):
        para = " ".join(para.split())
        if para:
            out.extend(s.strip() for s in SENTENCE_END.split(para) if s.strip())
    return out


def normalize_ws(text: str) -> str:
    return " ".join(text.split())


def truncate(text: str, limit: int) -> str:
    """Cut text to `limit` characters (~4 chars per token) and say so."""
    if len(text) <= limit:
        return text
    return text[:limit].rstrip() + "\n[… truncated]"


def tokenize(text: str) -> list[str]:
    return [term_stem(w) for w in WORD.findall(text.lower()) if not w.isdigit()]


class PassageIndex:
    """All passages by id, plus BM25 over the kk passages of the Track A pool."""

    def __init__(self, rows: list[dict], pool: list[str]):
        self.rows = rows
        self.by_id = {r["passage_id"]: r for r in rows}
        self.order: dict[str, list[str]] = {}
        for r in rows:
            self.order.setdefault(f'{r["source_id"]}.{r["lang"]}', []).append(r["passage_id"])
        pool_set = set(pool)
        self.searchable = sorted(
            (r for r in rows if r["lang"] == "kk" and r["source_id"] in pool_set), key=lambda r: r["passage_id"]
        )
        self._bm25 = BM25Okapi([tokenize(r["text"]) for r in self.searchable]) if self.searchable else None

    def get_passage(self, passage_id: str) -> dict:
        """Return the passage row with this id. Raises KeyError if unknown."""
        return self.by_id[passage_id]

    def get_neighbors(self, passage_id: str, before: int = 1, after: int = 1) -> list[dict]:
        """Passages just before and after `passage_id` in the same document (reading order)."""
        p = self.by_id[passage_id]
        ids = self.order[f'{p["source_id"]}.{p["lang"]}']
        i = ids.index(passage_id)
        return [self.by_id[x] for x in ids[max(0, i - before) : i] + ids[i + 1 : i + 1 + after]]

    def search_passages(self, query: str, topic: str | None = None, k: int = 3) -> list[dict]:
        """BM25 search over kk passages in the source pool, optionally limited to one topic.
        Ties keep passage-id order, so results are deterministic."""
        if self._bm25 is None:
            return []
        scores = self._bm25.get_scores(tokenize(query))
        ranked = sorted(
            (i for i, r in enumerate(self.searchable) if topic is None or r["topic"] == topic),
            key=lambda i: (-scores[i], i),
        )
        return [self.searchable[i] for i in ranked[:k] if scores[i] > 0]


@lru_cache(maxsize=2)
def cached_index(path: str, pool: tuple[str, ...]) -> PassageIndex:
    return PassageIndex(load_passages(path), list(pool))
