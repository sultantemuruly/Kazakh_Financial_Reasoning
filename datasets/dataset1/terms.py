"""Legal definitions from the laws, the Tax Code and the Social Code (no LLM, no network).

    uv run python dataset1/terms.py            # writes dataset1/out/terms_legal.jsonl

Two patterns (DESIGN.md §1):

  numbered   items of a «негізгі ұғымдар» article: «1) X – …;» (– or —). An item runs to the
             next numbered item, so sub-paragraphs of a long definition stay with it.
  деп        sentences «X деп … түсініледі». X is the clause before «деп», with a preamble such
             as «Осы баптың мақсаттары үшін» or «Осы Кодексте» removed. Sentences where nothing
             stands between «деп» and «түсініледі» («… X деп түсініледі») name the term after
             its definition with no clear left edge, so only a term in «» is taken from them.

Each row: term_kk, definition_kk, passage_id, source_id, field, term_origin: legal_definition,
pattern. Terms over `terms.max_words` words or with a digit are dropped here; reject patterns
and dedup are applied later by term_queue.py. Output is sorted and byte-identical on rerun.
"""

from __future__ import annotations

import argparse
import re
import sys
from collections import Counter
from pathlib import Path

if str(Path(__file__).resolve().parent) not in sys.path:  # as a script it is sys.path[0] already
    sys.path.insert(0, str(Path(__file__).resolve().parent))

from common import clean_term, load_config, load_passages, out_dir, word_count, write_jsonl  # noqa: E402

DASH = "–—"
# «1) X – definition» at the start of a line; the definition runs to the next «N)» line.
NUMBERED = re.compile(rf"(?m)^\s*(\d{{1,3}})\)\s+([^\n{DASH}]{{2,120}}?)\s+[{DASH}]\s+(.+?)(?=^\s*\d{{1,3}}\)\s|\Z)", re.S)
DEP_BETWEEN = re.compile(r"([^.;:!?\n]{2,200}?)\s+деп\s+([^;!?]{10,700}?)\s+түсініледі", re.S)
DEP_BEFORE = re.compile(r"«([^»]{2,80})»\s+деп\s+түсініледі")
PREAMBLE = re.compile(
    r"^(?:.*?(?:мақсаттары|мақсаты|мақсатында|мақсатымен)\s+(?:үшін\s+)?|"
    r"осы\s+(?:кодексте|заңда|бапта|тарауда|бөлімде|тармақта|тармақшада)\s+|"
    r"бұл\s+ретте\s+|сондай-ақ\s+|бұдан\s+басқа\s+)",
    re.I,
)
UGYM_HEADING = re.compile(r"ұғымдар", re.I)
UGYM_INTRO = re.compile(r"(мынадай|негізгі)\s+ұғымдар\s+(пайдаланылады|қолданылады)", re.I)


def _definition(text: str) -> str:
    d = re.sub(r"\s*\n\s*", " ", text).strip()
    d = re.sub(r"\s+", " ", d)
    return d.rstrip(" ;.")


def term_ok(term: str, max_words: int) -> bool:
    if not term or len(term) < 3 or word_count(term) > max_words:
        return False
    if re.search(r"\d", term):
        return False
    return bool(re.search(r"[а-яәғқңөұүһі]", term, re.I))


# «X (бұдан әрі – Y) – definition»: NUMBERED stops the term at the dash inside the brackets, so
# the definition starts with «Y) – ». That remainder is cut off (pilot-01: «әлеуметтік аударымдарды
# төлеуші (бұдан әрі – төлеуші)»).
BRACKET_REST = re.compile(rf"^[^{DASH}()\n]{{0,80}}\)\s*[{DASH}]\s*")


def numbered_definitions(text: str, max_words: int = 6) -> list[tuple[str, str]]:
    out = []
    for m in NUMBERED.finditer(text):
        term = clean_term(m.group(2))
        definition = m.group(3)
        if "(" in m.group(2) and m.group(2).count("(") > m.group(2).count(")"):
            definition = BRACKET_REST.sub("", definition, count=1)
        if term_ok(term, max_words):
            out.append((term, _definition(definition)))
    return out


def dep_definitions(text: str, max_words: int = 6) -> list[tuple[str, str]]:
    out = []
    for m in DEP_BETWEEN.finditer(text):
        left = m.group(1).strip()
        if left.endswith("»") and "«" in left:  # «X» деп ...
            left = left[left.rfind("«") :]
        left = PREAMBLE.sub("", left).strip()
        # the clause after the last comma is the term («…, сондай-ақ X деп …»)
        left = left.split(",")[-1].strip()
        term = clean_term(left)
        if len(term) > 1 and term[0].isupper() and term[1].islower():  # sentence start, not an abbreviation
            term = term[0].lower() + term[1:]
        if term_ok(term, max_words):
            out.append((term, _definition(m.group(2))))
    for m in DEP_BEFORE.finditer(text):
        term = clean_term(m.group(1))
        if term_ok(term, max_words):
            out.append((term, ""))  # definition precedes; left empty rather than guessed
    return out


def is_definition_article(p: dict) -> bool:
    return bool(UGYM_HEADING.search(p.get("section_title") or "") or UGYM_INTRO.search(p["text"]))


def extract(passages: list[dict], cfg: dict) -> list[dict]:
    legal = set(cfg["legal_sources"])
    fields = cfg["source_fields"]
    max_words = cfg["terms"]["max_words"]
    rows = []
    for p in passages:
        if p["source_id"] not in legal:
            continue
        found: list[tuple[str, str, str]] = []
        if is_definition_article(p):
            found += [(t, d, "numbered") for t, d in numbered_definitions(p["text"], max_words)]
        found += [(t, d, "dep") for t, d in dep_definitions(p["text"], max_words)]
        seen = set()
        for term, definition, pattern in found:
            key = term.lower()
            if key in seen:
                continue
            seen.add(key)
            rows.append({
                "term_kk": term, "definition_kk": definition, "passage_id": p["passage_id"],
                "source_id": p["source_id"], "field": fields[p["source_id"]],
                "term_origin": "legal_definition", "pattern": pattern,
            })
    rows.sort(key=lambda r: (r["passage_id"], r["term_kk"]))
    return rows


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--config", default=None)
    ap.add_argument("--passages", default=None)
    a = ap.parse_args(argv)
    cfg = load_config(a.config)
    rows = extract(load_passages(cfg, a.passages), cfg)
    path = out_dir(cfg) / "terms_legal.jsonl"
    write_jsonl(path, rows)
    by_src = Counter((r["source_id"], r["pattern"]) for r in rows)
    print(f"{len(rows)} legal definitions -> {path}")
    print(f"{'source':28s} numbered  dep")
    for sid in sorted({s for s, _ in by_src}):
        print(f"{sid:28s} {by_src[(sid, 'numbered')]:8d} {by_src[(sid, 'dep')]:4d}")
    print("per field: " + ", ".join(f"{k} {v}" for k, v in sorted(Counter(r['field'] for r in rows).items())))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
