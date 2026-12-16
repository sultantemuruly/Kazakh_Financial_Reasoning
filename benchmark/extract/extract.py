"""Extract running text and tables from the downloaded benchmark sources.

Reads ../sources/sources.yaml and ../sources/manifest.json, opens every file under
../sources/raw/<id>/<lang>.<ext>, and writes:

  out/<id>/<lang>.md                 readable text with <!-- page N --> markers
  out/<id>/<lang>.tables/pP_tN.csv   one CSV per table
  out/documents.json                 per-file statistics (used by align and report)
  out/report.md                      quality report
  passages.jsonl                     one row per passage
  tables.jsonl                       one row per table
  alignment.jsonl                    kk-to-en section links

Steps (run all by default):
  extract   parse the raw files; writes everything except alignment.jsonl
  align     rebuild alignment.jsonl and passages.en_ref from passages.jsonl
  report    rebuild out/report.md from the jsonl files

Deterministic: no network, no LLM calls, no timestamps in the output, and a fixed seed
for the sample passages in the report.
"""

from __future__ import annotations

import argparse
import bisect
import csv
import io
import json
import os
import random
import re
import shutil
import sys
import unicodedata
import zipfile
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass, field
from html.parser import HTMLParser
from pathlib import Path
from xml.etree import ElementTree as ET

import pymupdf
import yaml

HERE = Path(__file__).resolve().parent
SOURCES_DIR = HERE.parent / "sources"
SOURCES_YAML = SOURCES_DIR / "sources.yaml"
MANIFEST = SOURCES_DIR / "manifest.json"
OUT = HERE / "out"
PASSAGES = HERE / "passages.jsonl"
TABLES = HERE / "tables.jsonl"
ALIGNMENT = HERE / "alignment.jsonl"
DOCUMENTS = OUT / "documents.json"
REPORT = OUT / "report.md"
MANUAL_ALIGNMENT = HERE / "manual_alignment.yaml"
GENERATED_BY = "benchmark/extract/extract.py"


def configure(base: Path, sources_dir: Path, generated_by: str) -> None:
    """Point the extractor at another source folder and output folder.

    datasets/extract/extract.py uses this to reuse this module for the training pool.
    The benchmark's own defaults are unchanged. Worker processes get the paths through
    each job (see load_jobs), so this only has to run in the parent process.
    """
    global HERE, SOURCES_DIR, SOURCES_YAML, MANIFEST, OUT, PASSAGES, TABLES, ALIGNMENT
    global DOCUMENTS, REPORT, MANUAL_ALIGNMENT, GENERATED_BY
    HERE = Path(base).resolve()
    SOURCES_DIR = Path(sources_dir).resolve()
    SOURCES_YAML = SOURCES_DIR / "sources.yaml"
    MANIFEST = SOURCES_DIR / "manifest.json"
    OUT = HERE / "out"
    PASSAGES = HERE / "passages.jsonl"
    TABLES = HERE / "tables.jsonl"
    ALIGNMENT = HERE / "alignment.jsonl"
    DOCUMENTS = OUT / "documents.json"
    REPORT = OUT / "report.md"
    MANUAL_ALIGNMENT = HERE / "manual_alignment.yaml"
    GENERATED_BY = generated_by

LANG_ORDER = ("kk", "en")

# Passage sizes, in words.
MIN_WORDS = 150
MAX_WORDS = 400
MERGE_TAIL_LIMIT = 500   # a short last chunk is merged into the previous one if the result stays under this
MIN_PASSAGE_WORDS = 8    # shorter passages (stray labels, chart captions) are dropped and counted

# Headers and footers: lines whose text (digits masked) repeats on many pages.
REPEAT_MIN_PAGES = 3
REPEAT_MIN_SHARE = 0.10

NON_CYRILLIC_WARN = 0.5  # a kk passage is "mostly non-Cyrillic" when under half its letters are Cyrillic
REPORT_SEED = 20261209
REPORT_SAMPLES = 3

# --------------------------------------------------------------------------- text helpers

CYR = re.compile(r"[Ѐ-ӿ]")
LAT = re.compile(r"[A-Za-z]")
LETTER = re.compile(r"[^\W\d_]")
WORD = re.compile(r"\S+")

# Latin letters that look like Cyrillic ones. Inside a word that mixes the two scripts they are
# replaced towards the word's main script (see normalize_kk).
LAT_TO_CYR = {
    "i": "і", "I": "І", "a": "а", "A": "А", "e": "е", "E": "Е", "o": "о", "O": "О",
    "p": "р", "P": "Р", "c": "с", "C": "С", "x": "х", "X": "Х", "y": "у", "Y": "Ү",
    "h": "һ", "H": "Н", "K": "К", "M": "М", "T": "Т", "B": "В",
}
CYR_TO_LAT = {
    "і": "i", "І": "I", "а": "a", "А": "A", "е": "e", "Е": "E", "о": "o", "О": "O",
    "р": "p", "Р": "P", "с": "c", "С": "C", "х": "x", "Х": "X", "у": "y", "Ү": "Y",
    "һ": "h", "Н": "H", "К": "K", "М": "M", "Т": "T", "В": "B",
}
TOKEN = re.compile(r"[^\W\d_]+")
HYPHENATED = re.compile(r"[^\W\d_]+-[^\W\d_]+")
INVISIBLE = dict.fromkeys(map(ord, "­​‌‍⁠﻿"), None)
JUNK = re.compile(r"[\x00-\x08\x0b-\x1f\x7f-]")  # C0 controls, private-use glyphs


def clean(text: str) -> str:
    text = unicodedata.normalize("NFC", text).translate(INVISIBLE)
    text = JUNK.sub(" ", text).replace("ن", "•")  # Arabic noon used as a bullet glyph
    return text.replace(" ", " ").replace("\t", " ")


def normalize_kk(text: str) -> tuple[str, int]:
    """Fix words that mix Latin and Cyrillic look-alike letters. Returns (text, replacements).

    A word goes to Cyrillic unless it has more Latin-only letters than Cyrillic-only letters
    (then it is a Latin name like 'Нalyk' and goes to Latin). Pure-script words are untouched.
    """
    count = 0

    def fix(m: re.Match) -> str:
        nonlocal count
        w = m.group(0)
        if not CYR.search(w) or not LAT.search(w):
            return w
        lat_only = sum(1 for ch in w if LAT.match(ch) and ch not in LAT_TO_CYR)
        cyr_only = sum(1 for ch in w if CYR.match(ch) and ch not in CYR_TO_LAT)
        table = CYR_TO_LAT if lat_only > cyr_only else LAT_TO_CYR
        out = []
        for ch in w:
            rep = table.get(ch)
            if rep is not None:
                count += 1
                out.append(rep)
            else:
                out.append(ch)
        return "".join(out)

    return TOKEN.sub(fix, text), count


def word_count(text: str) -> int:
    return len(WORD.findall(text))


def cyrillic_share(text: str) -> float:
    letters = LETTER.findall(text)
    if not letters:
        return 0.0
    return sum(1 for c in letters if CYR.match(c)) / len(letters)


def letter_share(text: str) -> float:
    chars = [c for c in text if not c.isspace()]
    return len(LETTER.findall(text)) / len(chars) if chars else 0.0


SENT_END = re.compile(r"[.!?…]['\"»”)\]]*\s+")
UPPER_START = re.compile(r"['\"«“(\[]*[A-ZА-ЯЁӘҒҚҢӨҰҮҺІ0-9]")


def split_sentences(text: str) -> list[str]:
    """Split at sentence ends followed by a capital letter or digit; skip initials like 'А.'."""
    out, start = [], 0
    for m in SENT_END.finditer(text):
        end = m.end()
        if not UPPER_START.match(text, end):
            continue
        before = text[start:m.start() + 1].split()
        last = before[-1] if before else ""
        if len(last.rstrip(".")) <= 1 or re.fullmatch(r"(?:[A-ZА-ЯӘҒҚҢӨҰҮҺІ]\.)+", last):
            continue  # an initial, not a sentence end
        out.append(text[start:end].strip())
        start = end
    if text[start:].strip():
        out.append(text[start:].strip())
    return out


def ends_sentence(text: str) -> bool:
    return bool(re.search(r"[.!?:;…]['\"»”)\]]*\s*$", text))


def is_noise(text: str) -> bool:
    """Chart labels and number soup: no letters, or six or more tokens that are under 30% letters."""
    if not LETTER.search(text):
        return True
    return word_count(text) >= 6 and letter_share(text) < 0.3


# --------------------------------------------------------------------------- document model

@dataclass
class Element:
    kind: str                 # heading | para | table
    page: int | None
    text: str = ""
    rows: list[list[str]] | None = None
    table_name: str = ""      # pP_tN
    page_end: int | None = None
    y: float = 0.0            # tables: top of the table on its page

    def __post_init__(self) -> None:
        if self.page_end is None:
            self.page_end = self.page


@dataclass
class Parsed:
    elements: list[Element]
    pages: int | None
    norm_fixes: int = 0
    removed_edge_lines: int = 0
    tables_skipped_small: int = 0
    tables_skipped_layout: int = 0
    noise_paragraphs: int = 0
    image_only_pages: list[int] = field(default_factory=list)
    fallback_pages: list[int] = field(default_factory=list)


# --------------------------------------------------------------------------- PDF

BOLD_FONT = re.compile(r"bold|black|heavy|semibold|demi", re.I)
PAGE_NUMBER = re.compile(
    r"^\s*(?:[-–—]?\s*\d{1,4}\s*[-–—]?|\d{1,4}\s*/\s*\d{1,4}|\d{1,4}\s+\d{1,4}"
    r"|(?:page|стр\.?|бет)\s*\d{1,4}|\d{1,4}\s*(?:бет|page))\s*$",
    re.I,
)
LIST_MARKER = re.compile(r"^\s*(?:\d{1,3}[.)]\s|[a-zа-яә]\)\s|[•▪●■◦–—-]\s)")
# A heading that starts with a digit must look like numbering: "2.", "1.1", "15-бап", "3)".
NUMBERED_START = re.compile(r"^\d{1,3}(?:\.\d{1,3})*(?:\.|\)|-[^\W\d_])|^\d{1,3}\.\d")

EDGE_BAND = 0.10          # top/bottom band, tested on the line's centre
SIDE_BAND = 0.08          # left/right margin band (side tabs and chapter menus)
FALLBACK_RATIO = 0.7      # use plain-text blocks when the detailed mode reads under 70% of the words
IMAGE_ONLY_WORDS = 40


@dataclass
class Line:
    page: int
    block: int
    x0: float
    x1: float
    y0: float
    y1: float
    size: float               # 0.0 when unknown (plain-text fallback)
    bold: bool
    text: str
    edge: bool                # in the top/bottom band or a side margin


def _in_rect(x: float, y: float, r) -> bool:
    return r[0] - 1 <= x <= r[2] + 1 and r[1] - 1 <= y <= r[3] + 1


def _is_edge(page_rect, x0: float, x1: float, y0: float, y1: float) -> bool:
    w, h = page_rect.width, page_rect.height
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    return cy < h * EDGE_BAND or cy > h * (1 - EDGE_BAND) or x1 < w * SIDE_BAND or x0 > w * (1 - SIDE_BAND)


def _page_lines(page, pno: int, table_rects: list) -> tuple[list[Line], bool]:
    """Lines of running text on a page, and whether the plain-text fallback was used."""
    flags = pymupdf.TEXTFLAGS_DICT & ~pymupdf.TEXT_PRESERVE_IMAGES
    lines: list[Line] = []
    dict_words = 0  # every word the detailed mode sees, including tables and rotated text
    for bno, b in enumerate(page.get_text("dict", flags=flags)["blocks"]):
        if b.get("type") != 0:
            continue
        for ln in b["lines"]:
            dict_words += word_count("".join(s["text"] for s in ln["spans"]))
            if abs(ln["dir"][0] - 1) > 0.01:  # rotated text: chart axes, stamps
                continue
            spans = [s for s in ln["spans"] if s["text"]]
            if not spans:
                continue
            text = "".join(s["text"] for s in spans)
            if not text.strip():
                continue
            x0, y0, x1, y1 = ln["bbox"]
            cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
            if any(_in_rect(cx, cy, r) for r in table_rects):
                continue
            visible = [s for s in spans if s["text"].strip()]
            size = max(s["size"] for s in visible)
            bold = all((s["flags"] & 16) or BOLD_FONT.search(s["font"]) for s in visible)
            line = Line(pno, bno, x0, x1, y0, y1, round(size, 1), bool(bold), clean(text),
                        _is_edge(page.rect, x0, x1, y0, y1))
            prev = lines[-1] if lines else None
            # Justified text is often split into one span-line per word on the same baseline.
            if (
                prev and prev.block == bno and abs(prev.y1 - y1) < 1.5
                and 0 <= x0 - prev.x1 < 3 * max(size, 1)
            ):
                prev.text = prev.text.rstrip() + " " + line.text.lstrip()
                prev.x1 = x1
                prev.bold = prev.bold and line.bold
                prev.size = max(prev.size, line.size)
                continue
            lines.append(line)

    # Some exports (PowerPoint) have characters with zero-width boxes that the detailed mode drops.
    # When it reads clearly fewer words than plain-text mode, use plain-text blocks instead
    # (no font sizes, so these pages get no headings).
    blocks = [b for b in page.get_text("blocks", flags=flags) if b[6] == 0]
    plain_words = sum(word_count(b[4]) for b in blocks)
    if plain_words >= 20 and dict_words < FALLBACK_RATIO * plain_words:
        lines = []
        for bno, (x0, y0, x1, y1, text, _, _) in enumerate(blocks):
            cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
            if any(_in_rect(cx, cy, r) for r in table_rects):
                continue
            parts = [p for p in text.split("\n") if p.strip()]
            step = (y1 - y0) / max(len(parts), 1)
            for k, part in enumerate(parts):
                ly0 = y0 + k * step
                lines.append(Line(pno, bno, x0, x1, ly0, ly0 + step * 0.9, 0.0, False, clean(part),
                                  _is_edge(page.rect, x0, x1, ly0, ly0 + step)))
        return lines, True
    return lines, False


def _mask(text: str) -> str:
    return re.sub(r"\d+", "#", text.strip().lower())


def _edge_keys(text: str) -> set[str]:
    full = _mask(text)
    keys = {full}
    for part in re.split(r"\s*[|•·]\s*|\s{3,}", full):
        if len(part.replace("#", "").strip()) >= 8:
            keys.add(part.strip())
    return keys


def _pos_key(ln: Line) -> tuple:
    return (_mask(ln.text), round(ln.x0 / 5), round(ln.y0 / 5))


def _body_size(lines: list[Line]) -> float:
    c: Counter = Counter()
    for ln in lines:
        if ln.size > 0:
            c[round(ln.size * 2) / 2] += len(ln.text)
    return c.most_common(1)[0][0] if c else 10.0


def _heading_style(ln: Line, body: float) -> bool:
    """Looks like a heading by font: larger than the body text, all caps, or bold."""
    if ln.size <= 0:
        return False
    t = ln.text.strip()
    words = word_count(t)
    if ln.size >= body * 1.15 and ln.size >= body + 1 and words <= 25:
        return True
    if ln.size >= body + 0.75 and words <= 15:
        return True
    caps = [c for c in LETTER.findall(t) if c.upper() != c.lower()]
    if len(caps) >= 6 and sum(c.isupper() for c in caps) >= 0.9 * len(caps) and words <= 15 and ln.size >= body * 0.9:
        return True
    return ln.bold and ln.size >= body * 0.7 and words <= 20


def _heading_start(ln: Line) -> bool:
    """Text that can begin a heading: mostly letters, not lowercase, not a bare number or label."""
    t = ln.text.strip()
    letters = len(LETTER.findall(t))
    if letters < 2 or letters < 0.5 * len(t.replace(" ", "")) or len(t) > 200 or t.endswith(","):
        return False
    first = t[:1]
    if first.islower():
        return False
    if first.isdigit():
        return NUMBERED_START.match(t) is not None
    return first.isalpha() or first in "«\"“'"


def _same_style(a: Line, b: Line) -> bool:
    return a.page == b.page and abs(a.size - b.size) < 0.3 and a.bold == b.bold and 0 <= b.y0 - a.y1 < max(a.size, 1)


def _join(prev: str, nxt: str, vocab: set[str], hyph: set[str], hyph_heads: set[str]) -> str:
    """Join two wrapped lines.

    A line-end hyphen before a lowercase letter is removed (soft hyphenation), unless the
    hyphenated word is attested elsewhere in the document, or its first part starts other
    hyphenated compounds and the joined word is not attested.
    """
    prev, nxt = prev.rstrip(), nxt.strip()
    if prev.endswith("-") and len(prev) > 1 and LETTER.match(prev[-2]) and nxt and nxt[0].islower():
        head = TOKEN.findall(prev)
        tail = TOKEN.findall(nxt)
        if head and tail:
            h, t = head[-1].lower(), tail[0].lower()
            if f"{h}-{t}" in hyph or (h in hyph_heads and h + t not in vocab):
                return prev + nxt
        return prev[:-1] + nxt
    return prev + " " + nxt


def _table_rows(tab) -> list[list[str]]:
    """Cells as printed. A row whose filled cells all hold the same number (2+) of stacked
    lines is several rows merged by the detector, so it is split back."""
    out = []
    for r in tab.extract():
        cells = [clean(c or "") for c in r]
        filled = [c.split("\n") for c in cells if c.strip()]
        counts = {len(c) for c in filled}
        if len(filled) >= 2 and len(counts) == 1 and (k := counts.pop()) >= 2:
            split = [c.split("\n") if c.strip() else [""] * k for c in cells]
            for i in range(k):
                out.append([s[i].strip() for s in split])
        else:
            out.append([re.sub(r"\s*\n\s*", " ", c).strip() for c in cells])
    return [r for r in out if any(r)]


def _layout_table(rows: list[list[str]]) -> bool:
    """Text boxes or empty grids detected as tables."""
    cells = [c for r in rows for c in r]
    filled = [c for c in cells if c]
    if not cells or len(filled) < 0.4 * len(cells):
        return True
    return max(len(c) for c in filled) > 400 or sum(len(c) for c in filled) / len(filled) > 120


def parse_pdf(path: Path, lang: str) -> Parsed:
    doc = pymupdf.open(path)
    n_pages = doc.page_count
    all_lines: list[Line] = []
    page_tables: dict[int, list[Element]] = {}
    skipped_small = skipped_layout = 0
    image_only, fallback = [], []
    for i in range(n_pages):
        page = doc[i]
        pno = i + 1
        rects, found = [], []
        for tab in page.find_tables().tables:
            rows = _table_rows(tab)
            if len(rows) < 2 or max((len(r) for r in rows), default=0) < 2:
                skipped_small += 1
                continue
            if _layout_table(rows):
                skipped_layout += 1
                continue
            rects.append(tab.bbox)
            found.append((tab.bbox[1], rows))
        found.sort(key=lambda e: e[0])
        page_tables[pno] = [
            Element("table", pno, rows=rows, table_name=f"p{pno}_t{k}", y=y)
            for k, (y, rows) in enumerate(found, start=1)
        ]
        lines, used_fallback = _page_lines(page, pno, rects)
        if used_fallback:
            fallback.append(pno)
        if sum(word_count(l.text) for l in lines) < IMAGE_ONLY_WORDS and not found and page.get_images():
            image_only.append(pno)
        all_lines.extend(lines)
    doc.close()

    # Normalise before anything compares text, so header detection and the vocabulary see the final form.
    fixes = 0
    if lang == "kk":
        for ln in all_lines:
            ln.text, n = normalize_kk(ln.text)
            fixes += n
        for elems in page_tables.values():
            for e in elems:
                new_rows = []
                for r in e.rows:
                    row = []
                    for c in r:
                        c2, n = normalize_kk(c)
                        fixes += n
                        row.append(c2)
                    new_rows.append(row)
                e.rows = new_rows

    # Running headers, footers, side tabs and page numbers.
    #  - lines in the edge bands whose text (digits masked) repeats on many pages; running headers
    #    often combine a fixed part with a chapter name and page number ("Chapter | Report | 26"),
    #    so each part separated by | or wide spaces counts too;
    #  - short lines anywhere that repeat at the same position on many pages;
    #  - page-number-only lines in the edge bands.
    threshold = max(REPEAT_MIN_PAGES, REPEAT_MIN_SHARE * n_pages)
    pages_with: dict[str, set[int]] = defaultdict(set)
    pos_pages: dict[tuple, set[int]] = defaultdict(set)
    for ln in all_lines:
        if ln.edge:
            for key in _edge_keys(ln.text):
                pages_with[key].add(ln.page)
        if word_count(ln.text) <= 12:
            pos_pages[_pos_key(ln)].add(ln.page)
    repeated = {k for k, v in pages_with.items() if len(v) >= threshold}
    repeated_pos = {k for k, v in pos_pages.items() if len(v) >= threshold}
    kept, removed = [], 0
    for ln in all_lines:
        if (
            (ln.edge and (any(k in repeated for k in _edge_keys(ln.text)) or PAGE_NUMBER.match(ln.text)))
            or (word_count(ln.text) <= 12 and _pos_key(ln) in repeated_pos)
        ):
            removed += 1
            continue
        kept.append(ln)

    body = _body_size(kept)
    vocab = {w.lower() for ln in kept for w in TOKEN.findall(ln.text)}
    hyph = {w.lower() for ln in kept for w in HYPHENATED.findall(ln.text)}
    hyph_heads = {w.split("-")[0] for w in hyph}

    # Heading lines. A heading starts with a line in heading style that can begin a heading; the
    # following lines in the same style (including a lowercase wrap) belong to it. A run that is
    # long, reads as a full sentence, or flows on into lowercase body text is an emphasised
    # paragraph instead.
    style = [_heading_style(ln, body) for ln in kept]
    cand = [False] * len(kept)
    i = 0
    while i < len(kept):
        if not (style[i] and _heading_start(kept[i])):
            i += 1
            continue
        j = i
        while j + 1 < len(kept) and style[j + 1] and _same_style(kept[j], kept[j + 1]) and j - i < 4:
            j += 1
        run = " ".join(ln.text.strip() for ln in kept[i:j + 1])
        words = word_count(run)
        nxt = kept[j + 1] if j + 1 < len(kept) else None
        continues = (
            nxt is not None and nxt.page == kept[j].page and nxt.text.strip()[:1].islower()
            and not ends_sentence(run) and not style[j + 1]
        )
        if not (words > 30 or (re.search(r"[.:]$", run) and words > 8) or continues):
            for k in range(i, j + 1):
                cand[k] = True
        i = j + 1

    # Lines -> headings and paragraphs, with tables placed at their position on the page.
    elements: list[Element] = []
    pending_tables = {p: list(v) for p, v in page_tables.items()}
    cur: Element | None = None
    prev: Line | None = None

    def flush_tables(page: int, before_y: float | None) -> None:
        nonlocal cur
        queue = pending_tables.get(page, [])
        while queue and (before_y is None or queue[0].y <= before_y):
            elements.append(queue.pop(0))
            cur = None

    last_page = 0
    for idx, ln in enumerate(kept):
        if ln.page != last_page:
            for p in range(last_page, ln.page):
                flush_tables(p, None)
            last_page = ln.page
        flush_tables(ln.page, ln.y0)
        text = ln.text
        if cand[idx]:
            if cur is not None and cur.kind == "heading" and idx > 0 and cand[idx - 1] and _same_style(prev, ln):
                cur.text = _join(cur.text, text, vocab, hyph, hyph_heads)
            else:
                cur = Element("heading", ln.page, text.strip())
                elements.append(cur)
            prev = ln
            continue
        new_para = (
            cur is None or cur.kind != "para" or prev is None
            or re.match(r"^\s{2,}\S", text) is not None
            or LIST_MARKER.match(text) is not None
            or abs(prev.size - ln.size) > 0.5
        )
        if not new_para:
            if ln.page != prev.page:
                new_para = ends_sentence(cur.text) or not text.strip()[:1].islower()
            elif ln.y0 - prev.y1 > 0.7 * max(ln.y1 - ln.y0, 1) or ln.y0 < prev.y0 - 2:
                # a gap, or a jump back up the page (next column): a new paragraph unless mid-sentence
                new_para = ends_sentence(cur.text) or ln.y0 - prev.y1 > 2 * max(ln.y1 - ln.y0, 1)
            elif ln.block != prev.block:
                new_para = ends_sentence(cur.text)
        if new_para:
            cur = Element("para", ln.page, text.strip())
            elements.append(cur)
        else:
            cur.text = _join(cur.text, text, vocab, hyph, hyph_heads)
            cur.page_end = ln.page
        prev = ln
    for p in range(last_page, n_pages + 1):
        flush_tables(p, None)

    out, noise = [], 0
    for e in elements:
        if e.kind != "table":
            e.text = re.sub(r"\s+", " ", e.text).strip()
            if not e.text:
                continue
            if e.kind == "para" and is_noise(e.text):
                noise += 1
                continue
        out.append(e)
    return Parsed(out, n_pages, fixes, removed, skipped_small, skipped_layout, noise, image_only, fallback)


# --------------------------------------------------------------------------- DOCX

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def _docx_bool(el) -> bool:
    if el is None:
        return False
    return el.get(W + "val", "true") not in ("false", "0", "off")


def _docx_par(p) -> tuple[str, bool]:
    parts, bold_flags = [], []
    style = p.find(f"{W}pPr/{W}pStyle")
    styled_heading = style is not None and style.get(W + "val", "").lower().startswith("heading")
    for r in p.iter(W + "r"):
        rtext = "".join(
            (t.text or "") if t.tag == W + "t" else (" " if t.tag in (W + "tab", W + "br") else "")
            for t in r
        )
        if not rtext:
            continue
        parts.append(rtext)
        if rtext.strip():
            bold_flags.append(_docx_bool(r.find(f"{W}rPr/{W}b")))
    text = re.sub(r"\s+", " ", clean("".join(parts))).strip()
    bold = bool(bold_flags) and all(bold_flags)
    return text, styled_heading or (bold and word_count(text) <= 30)


def parse_docx(path: Path, lang: str) -> Parsed:
    with zipfile.ZipFile(path) as z:
        root = ET.fromstring(z.read("word/document.xml"))
    body = root.find(W + "body")
    elements: list[Element] = []
    fixes, n_tab = 0, 0
    skipped = 0
    for child in body:
        if child.tag == W + "p":
            text, heading = _docx_par(child)
            if not text:
                continue
            if lang == "kk":
                text, n = normalize_kk(text)
                fixes += n
            elements.append(Element("heading" if heading else "para", None, text))
        elif child.tag == W + "tbl":
            rows = []
            for tr in child.findall(W + "tr"):
                row = []
                for tc in tr.findall(W + "tc"):
                    cell = " ".join(t for t, _ in (_docx_par(p) for p in tc.findall(W + "p")) if t)
                    if lang == "kk":
                        cell, n = normalize_kk(cell)
                        fixes += n
                    row.append(cell)
                if any(row):
                    rows.append(row)
            if len(rows) < 2 or max(len(r) for r in rows) < 2:
                skipped += 1
                continue
            n_tab += 1
            elements.append(Element("table", None, rows=rows, table_name=f"doc_t{n_tab}"))
    return Parsed(elements, None, fixes, 0, skipped)


# --------------------------------------------------------------------------- HTML

SKIP_TAGS = {"script", "style", "noscript", "svg", "nav", "header", "footer", "aside", "form", "button", "select"}
BLOCK_TAGS = {"p", "li", "h1", "h2", "h3", "h4", "h5", "h6", "blockquote", "div", "section", "article", "tr", "br"}


class _HtmlExtractor(HTMLParser):
    """Collects the page title (h1) and the article body (div.inner-html, else <main>)."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.stack: list[str] = []
        self.skip = 0
        self.in_content = 0          # depth counter inside the content container
        self.content_depth = None
        self.h1: list[str] = []
        self.in_h1 = False
        self.blocks: list[tuple[str, str, bool]] = []  # (tag, text, all_strong)
        self.buf: list[str] = []
        self.strong_buf: list[str] = []
        self.strong = 0
        self.table: list[list[str]] | None = None
        self.row: list[str] | None = None
        self.cell: list[str] | None = None
        self.tables: list[tuple[int, list[list[str]]]] = []
        self.block_tag = "p"

    def _flush(self) -> None:
        text = "".join(self.buf).strip()
        strong = "".join(self.strong_buf).strip()
        if text:
            self.blocks.append((self.block_tag, text, strong == text))
        self.buf, self.strong_buf = [], []

    def handle_starttag(self, tag, attrs):
        if tag in ("br", "img", "hr", "meta", "link", "input"):
            if tag == "br" and self.in_content and self.cell is None:
                self._flush()
            return
        self.stack.append(tag)
        if tag in SKIP_TAGS:
            self.skip += 1
            return
        cls = dict(attrs).get("class") or ""
        if self.content_depth is None and tag == "div" and "inner-html" in cls.split():
            self.content_depth = len(self.stack)
            self.in_content = 1
            return
        if tag == "h1" and not self.in_content:
            self.in_h1 = True
        if not self.in_content:
            return
        if tag == "table":
            self._flush()
            self.table = []
        elif tag == "tr" and self.table is not None:
            self.row = []
        elif tag in ("td", "th") and self.row is not None:
            self.cell = []
        elif tag in BLOCK_TAGS and self.cell is None:
            self._flush()
            self.block_tag = tag
        elif tag in ("strong", "b"):
            self.strong += 1

    def handle_endtag(self, tag):
        if tag in ("br", "img", "hr", "meta", "link", "input"):
            return
        while self.stack:
            top = self.stack.pop()
            if top in SKIP_TAGS:
                self.skip -= 1
            if self.in_content and self.content_depth is not None and len(self.stack) < self.content_depth:
                self._flush()
                self.in_content = 0
            if top == tag:
                break
        if tag == "h1":
            self.in_h1 = False
        if not self.in_content:
            return
        if tag in ("td", "th") and self.cell is not None and self.row is not None:
            self.row.append(re.sub(r"\s+", " ", "".join(self.cell)).strip())
            self.cell = None
        elif tag == "tr" and self.row is not None and self.table is not None:
            if any(self.row):
                self.table.append(self.row)
            self.row = None
        elif tag == "table" and self.table is not None:
            self.tables.append((len(self.blocks), self.table))
            self.table = None
        elif tag in BLOCK_TAGS and self.cell is None:
            self._flush()
        elif tag in ("strong", "b"):
            self.strong = max(0, self.strong - 1)

    def handle_data(self, data):
        if self.skip:
            return
        if self.in_h1:
            self.h1.append(data)
        if not self.in_content:
            return
        if self.cell is not None:
            self.cell.append(data)
            return
        self.buf.append(data)
        if self.strong:
            self.strong_buf.append(data)


def parse_html(path: Path, lang: str) -> Parsed:
    return parse_html_text(path.read_text(encoding="utf-8", errors="replace"), lang)


def parse_html_text(html: str, lang: str) -> Parsed:
    p = _HtmlExtractor()
    p.feed(html)
    p.close()
    p._flush()
    if p.content_depth is None:
        raise ValueError("no div.inner-html content container found; add a selector for this site")
    elements: list[Element] = []
    fixes = 0

    def norm(t: str) -> str:
        nonlocal fixes
        t = re.sub(r"\s+", " ", clean(t)).strip()
        if lang == "kk":
            t, n = normalize_kk(t)
            fixes += n
        return t

    title = norm("".join(p.h1))
    if title:
        elements.append(Element("heading", 1, title))
    tables = dict()
    for idx, rows in p.tables:
        tables.setdefault(idx, []).append(rows)
    n_tab, skipped = 0, 0

    def add_tables(i: int) -> None:
        nonlocal n_tab, skipped
        for rows in tables.get(i, []):
            rows = [[norm(c) for c in r] for r in rows]
            if len(rows) < 2 or max(len(r) for r in rows) < 2:
                skipped += 1
                continue
            n_tab += 1
            elements.append(Element("table", 1, rows=rows, table_name=f"p1_t{n_tab}"))

    for i, (tag, text, all_strong) in enumerate(p.blocks):
        add_tables(i)
        text = norm(text)
        if not text:
            continue
        heading = tag in ("h2", "h3", "h4", "h5", "h6") or (all_strong and word_count(text) <= 20)
        elements.append(Element("heading" if heading else "para", 1, text))
    add_tables(len(p.blocks))
    return Parsed(elements, 1, fixes, 0, skipped)


# adilet.zan.kz API (JSON) ---------------------------------------------------

ADILET_DROP = [
    re.compile(r'<span class="note">.*?</span>', re.S),               # amendment notes ("Ескерту. ...")
    re.compile(r'<font color="#FF0000">.*?</font>', re.S | re.I),    # editor's notes (РҚАО-ның ескертпесі)
]
ADILET_JUNK_PARA = re.compile(
    r"^(МАЗМҰНЫ|Ескерту\b.*|РҚАО\b.*|(?:\d+(?:-\d+)*-бап\.\s*)?[\d.)\s–-]*Алып тасталды\b.*|[№\s\d\-–—.,;:()IVXLC]+|\(алғашқы ресми жарияланған.*|Заңдарымен\.?|Заңымен\.?)$",
    re.S,
)


def _kk_letters(text: str) -> int:
    return sum(ch in "әғқңөұүһіӘҒҚҢӨҰҮҺІ" for ch in text)


def parse_adilet_json(path: Path, lang: str) -> Parsed:
    """A law from the public adilet.zan.kz API: {"document": {"text_content": "<article>...", ...}}.

    The act's HTML is wrapped in the same container parse_html expects. Amendment notes,
    editor's notes and leftover note fragments are removed; they are not part of the law's text.
    Articles (<p><b>N-бап. ...</b></p>) become headings through parse_html's bold-paragraph rule.
    """
    doc = json.loads(path.read_text(encoding="utf-8"))["document"]
    html = doc.get("text_content") or ""
    if not html.strip():
        raise ValueError("adilet JSON has no text_content")
    for pat in ADILET_DROP:
        html = pat.sub(" ", html)
    titles = [t for t in (doc.get("title_kz"), doc.get("title_ru")) if t and _kk_letters(t)]
    title = min(titles, key=len) if titles else ""
    wrapped = f'<html><body><h1>{title}</h1><div class="inner-html">{html}</div></body></html>'
    parsed = parse_html_text(wrapped, lang)
    kept = []
    for e in parsed.elements:
        if e.kind == "heading" and e.text.strip() == "МАЗМҰНЫ":  # table-of-contents link
            continue
        if e.kind == "para" and ADILET_JUNK_PARA.match(e.text.strip()):
            parsed.noise_paragraphs += 1
            continue
        kept.append(e)
    parsed.elements = kept
    return parsed


# --------------------------------------------------------------------------- sections and passages

@dataclass
class Section:
    section_id: str
    title: str | None
    paras: list[tuple[int | None, int | None, str]] = field(default_factory=list)


def build_sections(elements: list[Element], sid: str, lang: str) -> list[Section]:
    sections: list[Section] = []
    cur = Section("", None)
    heading_run: list[str] = []
    for e in elements:
        if e.kind == "heading":
            if cur.paras or not sections:
                if cur.paras:
                    sections.append(cur)
                heading_run = []
            heading_run.append(e.text)
            title = " — ".join(heading_run)
            if len(title) > 300:
                title = title[-300:].lstrip(" —")
            cur = Section("", title)
        elif e.kind == "para":
            cur.paras.append((e.page, e.page_end, e.text))
    if cur.paras:
        sections.append(cur)
    for k, s in enumerate(sections, start=1):
        s.section_id = f"{sid}.{lang}.s{k:04d}"
    return sections


def _units(paras: list[tuple[int | None, int | None, str]]) -> list[tuple[int | None, int | None, str, int]]:
    """Paragraphs as chunking units; paragraphs over MAX_WORDS are cut at sentence ends.
    The pieces of a cut paragraph keep the paragraph's whole page range."""
    out = []
    for page, page_end, text in paras:
        n = word_count(text)
        if n <= MAX_WORDS:
            out.append((page, page_end, text, n))
            continue
        buf, bn = [], 0
        for s in split_sentences(text):
            sn = word_count(s)
            if buf and bn + sn > MAX_WORDS:
                out.append((page, page_end, " ".join(buf), bn))
                buf, bn = [], 0
            buf.append(s)
            bn += sn
        if buf:
            out.append((page, page_end, " ".join(buf), bn))
    return out


def chunk_section(sec: Section) -> list[dict]:
    chunks: list[list[tuple]] = []
    buf: list[tuple] = []
    bn = 0
    for u in _units(sec.paras):
        if buf and bn + u[3] > MAX_WORDS and bn >= MIN_WORDS:
            chunks.append(buf)
            buf, bn = [], 0
        elif buf and bn + u[3] > MERGE_TAIL_LIMIT:
            chunks.append(buf)
            buf, bn = [], 0
        buf.append(u)
        bn += u[3]
    if buf:
        if chunks and bn < MIN_WORDS and sum(u[3] for u in chunks[-1]) + bn <= MERGE_TAIL_LIMIT:
            chunks[-1].extend(buf)
        else:
            chunks.append(buf)
    out = []
    for ch in chunks:
        starts = [u[0] for u in ch if u[0] is not None]
        ends = [u[1] for u in ch if u[1] is not None]
        out.append({
            "text": "\n\n".join(u[2] for u in ch),
            "page_start": min(starts) if starts else None,
            "page_end": max(ends) if ends else None,
            "words": sum(u[3] for u in ch),
        })
    return out


# --------------------------------------------------------------------------- per-file extraction

def _write_csv(path: Path, rows: list[list[str]]) -> None:
    width = max(len(r) for r in rows)
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    for r in rows:
        w.writerow(r + [""] * (width - len(r)))
    path.write_text(buf.getvalue(), encoding="utf-8")


def extract_file(job: dict) -> dict:
    sid, lang, path = job["source_id"], job["lang"], Path(job["path"])
    ext = path.suffix.lower()
    if ext == ".pdf":
        parsed = parse_pdf(path, lang)
    elif ext == ".docx":
        parsed = parse_docx(path, lang)
    elif ext in (".html", ".htm"):
        parsed = parse_html(path, lang)
    elif ext == ".json":
        parsed = parse_adilet_json(path, lang)
    else:
        raise ValueError(f"unsupported file type {ext}")

    base = Path(job.get("base_dir", HERE))
    out_dir = Path(job.get("out_dir", OUT)) / sid
    out_dir.mkdir(parents=True, exist_ok=True)
    tdir = out_dir / f"{lang}.tables"
    if tdir.exists():
        shutil.rmtree(tdir)

    # Markdown, tables.
    md = [f"# {sid} ({lang})", "", f"<!-- source: {job['rel_path']} sha256: {job['sha256']} -->", ""]
    tables: list[dict] = []
    last_page = None
    heading_on_page: tuple[int | None, str] | None = None
    for e in parsed.elements:
        if e.page is not None and e.page != last_page:
            md += [f"<!-- page {e.page} -->", ""]
            last_page = e.page
        if e.kind == "heading":
            md += [f"## {e.text}", ""]
            heading_on_page = (e.page, e.text)
        elif e.kind == "para":
            md += [e.text, ""]
        else:
            tdir.mkdir(exist_ok=True)
            csv_path = tdir / f"{e.table_name}.csv"
            _write_csv(csv_path, e.rows)
            rel = csv_path.relative_to(base).as_posix()
            md += [f"<!-- table {e.table_name}: {csv_path.relative_to(out_dir).as_posix()} -->", ""]
            tables.append({
                "table_id": f"{sid}.{lang}.{e.table_name}",
                "source_id": sid,
                "lang": lang,
                "page": e.page,
                "caption": heading_on_page[1] if heading_on_page and heading_on_page[0] == e.page else None,
                "csv_path": rel,
                "n_rows": len(e.rows),
                "n_cols": max(len(r) for r in e.rows),
            })
    (out_dir / f"{lang}.md").write_text("\n".join(md).rstrip() + "\n", encoding="utf-8")

    # Passages.
    passages: list[dict] = []
    dropped = 0
    for sec in build_sections(parsed.elements, sid, lang):
        for ch in chunk_section(sec):
            if ch["words"] < MIN_PASSAGE_WORDS:
                dropped += 1
                continue
            passages.append({
                "passage_id": f"{sid}.{lang}.p{len(passages) + 1:05d}",
                "source_id": sid,
                "lang": lang,
                "topic": job["topic"],
                "license": job["license"],
                "section_id": sec.section_id,
                "section_title": sec.title,
                "page_start": ch["page_start"],
                "page_end": ch["page_end"],
                "text": ch["text"],
                "char_count": len(ch["text"]),
                "en_ref": None,
            })

    doc = {
        "source_id": sid,
        "lang": lang,
        "path": job["rel_path"],
        "sha256": job["sha256"],
        "pages": parsed.pages,
        "passages": len(passages),
        "passages_dropped_short": dropped,
        "sections": len({p["section_id"] for p in passages}),
        "tables": len(tables),
        "tables_skipped_small": parsed.tables_skipped_small,
        "tables_skipped_layout": parsed.tables_skipped_layout,
        "noise_paragraphs_dropped": parsed.noise_paragraphs,
        "image_only_pages": parsed.image_only_pages,
        "plain_text_fallback_pages": parsed.fallback_pages,
        "norm_fixes": parsed.norm_fixes,
        "edge_lines_removed": parsed.removed_edge_lines,
        "words": sum(word_count(p["text"]) for p in passages),
    }
    return {"doc": doc, "passages": passages, "tables": tables}


# --------------------------------------------------------------------------- jsonl io

def read_jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    with path.open(encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def write_jsonl(path: Path, rows: list[dict]) -> None:
    with path.open("w", encoding="utf-8", newline="\n") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def load_jobs(only: set[str] | None) -> tuple[list[dict], list[tuple[str, str]]]:
    sources = yaml.safe_load(SOURCES_YAML.read_text(encoding="utf-8"))["sources"]
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))["files"]
    jobs, order = [], []
    for s in sources:
        if s.get("needs_manual_check"):
            continue
        for lang in LANG_ORDER:
            spec = s["files"].get(lang)
            if spec is None:
                continue
            order.append((s["id"], lang))
            rec = manifest.get(s["id"], {}).get(lang)
            if rec is None:
                print(f"  ! {s['id']}/{lang}: not in manifest.json; run sources/download.py first", file=sys.stderr)
                continue
            path = SOURCES_DIR / rec["path"]
            if not path.exists():
                print(f"  ! {s['id']}/{lang}: {rec['path']} is missing; run sources/download.py", file=sys.stderr)
                continue
            if only and s["id"] not in only:
                continue
            lic = spec.get("license") if isinstance(spec, dict) else None
            jobs.append({
                "source_id": s["id"],
                "lang": lang,
                "topic": s["topic"],
                "license": lic or s["license"],
                "path": str(path),
                "rel_path": "sources/" + rec["path"],
                "sha256": rec["sha256"],
                "base_dir": str(HERE),
                "out_dir": str(OUT),
            })
    return jobs, order


# --------------------------------------------------------------------------- step: extract

def step_extract(only: set[str] | None, jobs_n: int) -> None:
    jobs, order = load_jobs(only)
    rank = {k: i for i, k in enumerate(order)}
    OUT.mkdir(exist_ok=True)
    print(f"Extracting {len(jobs)} files with {jobs_n} worker(s)...")
    results = []
    if jobs_n > 1 and len(jobs) > 1:
        # Largest files first, so the long ones don't end up running alone at the end.
        by_size = sorted(jobs, key=lambda j: -Path(j["path"]).stat().st_size)
        with ProcessPoolExecutor(max_workers=jobs_n) as ex:
            for job, res in zip(by_size, ex.map(extract_file, by_size)):
                print(f"  {job['source_id']}/{job['lang']}: {res['doc']['passages']} passages, {res['doc']['tables']} tables")
                results.append(res)
    else:
        for job in jobs:
            res = extract_file(job)
            print(f"  {job['source_id']}/{job['lang']}: {res['doc']['passages']} passages, {res['doc']['tables']} tables")
            results.append(res)

    done = {(r["doc"]["source_id"], r["doc"]["lang"]) for r in results}
    valid = set(order)

    def merge(existing: list[dict], new: list[dict]) -> list[dict]:
        keep = [r for r in existing if (r["source_id"], r["lang"]) in valid and (r["source_id"], r["lang"]) not in done]
        return keep + new

    passages = merge(read_jsonl(PASSAGES), [p for r in results for p in r["passages"]])
    passages.sort(key=lambda p: (rank[(p["source_id"], p["lang"])], p["passage_id"]))
    tables = merge(read_jsonl(TABLES), [t for r in results for t in r["tables"]])
    tables.sort(key=lambda t: (rank[(t["source_id"], t["lang"])], _table_key(t)))
    docs_old = json.loads(DOCUMENTS.read_text(encoding="utf-8"))["files"] if DOCUMENTS.exists() else []
    docs = merge(docs_old, [r["doc"] for r in results])
    docs.sort(key=lambda d: rank[(d["source_id"], d["lang"])])

    # Remove output folders of sources no longer in sources.yaml.
    ids = {sid for sid, _ in order}
    for d in sorted(OUT.iterdir()):
        if d.is_dir() and d.name not in ids:
            shutil.rmtree(d)

    write_jsonl(PASSAGES, passages)
    write_jsonl(TABLES, tables)
    DOCUMENTS.write_text(json.dumps({"files": docs}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _table_key(t: dict) -> tuple:
    m = re.search(r"\.(?:p(\d+)|doc)_t(\d+)$", t["table_id"])
    return (int(m.group(1) or 0), int(m.group(2))) if m else (0, 0)


# --------------------------------------------------------------------------- step: align

NUMBERING = [
    ("article", re.compile(r"(\d+)\s*-\s*бап\b", re.I), re.compile(r"\bArticle\s+(\d+)\b", re.I)),
    ("paragraph", re.compile(r"(\d+)\s*-\s*параграф\b", re.I), re.compile(r"\bParagraph\s+(\d+)\b", re.I)),
    ("chapter", re.compile(r"(\d+)\s*-\s*тарау\b", re.I), re.compile(r"\bChapter\s+(\d+)\b", re.I)),
    ("section", re.compile(r"(\d+)\s*-\s*бөлім\b", re.I), re.compile(r"\bSection\s+(\d+)\b", re.I)),
    ("note", re.compile(r"(\d+)\s*-\s*ескертпе\b", re.I), re.compile(r"\bNote\s+(\d+)\b", re.I)),
]
# Outline numbering: "2.", "2.1", "2.1.3" (optionally followed by a dot), then a letter.
OUTLINE = re.compile(r"^\s*(\d{1,2}(?:\.\d{1,2}){1,3}|\d{1,2}(?=\.))\.?\s*[^\W\d_]")
MAX_PAGE_DEVIATION = 0.15  # heading matches further than this (share of the document) from the expected page are dropped


def numbering_key(title: str | None, lang: str) -> tuple | None:
    """The most specific numbering in a section title, e.g. ('article', '15') or ('outline', '2.3')."""
    if not title:
        return None
    last = title.split(" — ")[-1]
    best = None
    for kind, kk_re, en_re in NUMBERING:
        rx = kk_re if lang == "kk" else en_re
        m = None
        for m in rx.finditer(last):
            pass
        if m:
            best = (kind, m.group(1))
            break  # NUMBERING is ordered most specific first
    if best:
        return best
    m = OUTLINE.match(last)
    if m:
        return ("outline", m.group(1))
    return None


def _sections(passages: list[dict]) -> dict[tuple[str, str], list[dict]]:
    out: dict[tuple[str, str], dict[str, dict]] = defaultdict(dict)
    for p in passages:
        secs = out[(p["source_id"], p["lang"])]
        s = secs.get(p["section_id"])
        if s is None:
            s = secs[p["section_id"]] = {
                "id": p["section_id"], "title": p["section_title"],
                "page_start": p["page_start"], "page_end": p["page_end"],
            }
        if p["page_start"] is not None:
            s["page_start"] = min(s["page_start"], p["page_start"])
            s["page_end"] = max(s["page_end"], p["page_end"])
    return {k: list(v.values()) for k, v in out.items()}


def _interp(anchors: list[tuple[float, float]], x: float) -> float:
    xs = [a[0] for a in anchors]
    i = bisect.bisect_right(xs, x) - 1
    i = max(0, min(i, len(anchors) - 2))
    (x0, y0), (x1, y1) = anchors[i], anchors[i + 1]
    return y0 if x1 == x0 else y0 + (y1 - y0) * (x - x0) / (x1 - x0)


def align_pair(kk: list[dict], en: list[dict], kk_pages: int | None, en_pages: int | None) -> list[dict]:
    links: list[dict] = []
    matched: set[str] = set()

    # 1. Numbering in headings. Same key on both sides; when a key repeats (e.g. 'Note 3' in two
    #    statements), pair the occurrences in order.
    en_by_key: dict[tuple, list[dict]] = defaultdict(list)
    for s in en:
        k = numbering_key(s["title"], "en")
        if k:
            en_by_key[k].append(s)
    seen: Counter = Counter()
    for s in kk:
        k = numbering_key(s["title"], "kk")
        if not k or k not in en_by_key:
            continue
        idx = seen[k]
        seen[k] += 1
        if idx >= len(en_by_key[k]):
            continue
        conf = 0.95 if k[0] != "outline" else 0.8
        if len(en_by_key[k]) > 1 or seen[k] > 1:
            conf -= 0.15
        links.append({"kk_section_id": s["id"], "en_section_id": en_by_key[k][idx]["id"],
                      "method": "heading_match", "confidence": round(conf, 2)})
        matched.add(s["id"])

    # 2. Page ranges, for documents that have pages on both sides. Heading matches act as anchors
    #    for a piecewise-linear page mapping; without anchors the page counts are scaled.
    if kk_pages and en_pages:
        en_by_id = {s["id"]: s for s in en}
        kk_by_id = {s["id"]: s for s in kk}
        # A number match far from where the page scale puts it is a coincidence ("1." in the
        # risk chapter vs "1." in the IFRS notes): drop it.
        kept_links = []
        for ln in links:
            ks, es = kk_by_id[ln["kk_section_id"]]["page_start"], en_by_id[ln["en_section_id"]]["page_start"]
            if ks is not None and es is not None:
                expected = 1 + (ks - 1) * en_pages / kk_pages
                if abs(es - expected) / en_pages > MAX_PAGE_DEVIATION:
                    matched.discard(ln["kk_section_id"])
                    continue
            kept_links.append(ln)
        links = kept_links
        anchors = [(1.0, 1.0)]
        for ln in sorted(links, key=lambda l: kk_by_id[l["kk_section_id"]]["page_start"]):
            x = kk_by_id[ln["kk_section_id"]]["page_start"]
            y = en_by_id[ln["en_section_id"]]["page_start"]
            if x > anchors[-1][0] and y >= anchors[-1][1]:
                anchors.append((float(x), float(y)))
        anchors.append((kk_pages + 1.0, en_pages + 1.0))
        similarity = min(kk_pages, en_pages) / max(kk_pages, en_pages)
        for s in kk:
            if s["id"] in matched or s["page_start"] is None:
                continue
            a = _interp(anchors, s["page_start"])
            b = _interp(anchors, s["page_end"] + 1)
            scored = []
            for e in en:
                if e["page_start"] is None:
                    continue
                es, ee = e["page_start"], e["page_end"] + 1
                inter = min(b, ee) - max(a, es)
                if inter <= 0:
                    continue
                score = inter / max(b - a, ee - es)
                if score >= 0.2:
                    scored.append((score, e["id"]))
            for score, eid in sorted(scored, key=lambda t: (-t[0], t[1]))[:3]:
                links.append({"kk_section_id": s["id"], "en_section_id": eid,
                              "method": "page_range", "confidence": round(0.6 * score * similarity, 2)})
    return links


def step_align() -> None:
    passages = read_jsonl(PASSAGES)
    if not passages:
        sys.exit("passages.jsonl is empty; run the extract step first")
    docs = {(d["source_id"], d["lang"]): d for d in json.loads(DOCUMENTS.read_text(encoding="utf-8"))["files"]}
    secs = _sections(passages)
    order = list(dict.fromkeys(p["source_id"] for p in passages))

    manual: dict[str, list[str]] = {}
    if MANUAL_ALIGNMENT.exists():
        for m in yaml.safe_load(MANUAL_ALIGNMENT.read_text(encoding="utf-8")) or []:
            manual.setdefault(m["kk_section_id"], []).append(m["en_section_id"])

    links: list[dict] = []
    for sid in order:
        kk, en = secs.get((sid, "kk")), secs.get((sid, "en"))
        if not kk or not en:
            continue
        pair = align_pair(kk, en, docs[(sid, "kk")]["pages"], docs[(sid, "en")]["pages"])
        kk_ids = {s["id"] for s in kk}
        en_ids = {s["id"] for s in en}
        pair = [l for l in pair if l["kk_section_id"] not in manual]
        for kid, eids in manual.items():
            if kid in kk_ids:
                for eid in eids:
                    if eid not in en_ids:
                        print(f"  ! manual_alignment.yaml: {eid} is not a section of {sid}/en", file=sys.stderr)
                        continue
                    pair.append({"kk_section_id": kid, "en_section_id": eid, "method": "manual", "confidence": 1.0})
        pair.sort(key=lambda l: (l["kk_section_id"], -l["confidence"], l["en_section_id"]))
        links.extend(pair)

    refs: dict[str, list[str]] = defaultdict(list)
    for l in links:
        refs[l["kk_section_id"]].append(l["en_section_id"])
    for p in passages:
        p["en_ref"] = sorted(set(refs[p["section_id"]])) if p["lang"] == "kk" and refs.get(p["section_id"]) else None
    write_jsonl(PASSAGES, passages)
    write_jsonl(ALIGNMENT, links)
    print(f"Alignment: {len(links)} links "
          f"({sum(l['method'] == 'heading_match' for l in links)} heading_match, "
          f"{sum(l['method'] == 'page_range' for l in links)} page_range, "
          f"{sum(l['method'] == 'manual' for l in links)} manual)")


# --------------------------------------------------------------------------- step: report

def _ranges(pages: list[int]) -> str:
    out, start, prev = [], None, None
    for p in pages + [None]:
        if start is None:
            start = prev = p
        elif p is not None and p == prev + 1:
            prev = p
        else:
            out.append(str(start) if start == prev else f"{start}–{prev}")
            start = prev = p
    return ", ".join(out)


def step_report() -> str:
    passages = read_jsonl(PASSAGES)
    tables = read_jsonl(TABLES)
    links = read_jsonl(ALIGNMENT)
    docs = json.loads(DOCUMENTS.read_text(encoding="utf-8"))["files"]

    by_file: dict[tuple[str, str], list[dict]] = defaultdict(list)
    for p in passages:
        by_file[(p["source_id"], p["lang"])].append(p)
    kk_secs = defaultdict(set)
    for p in passages:
        if p["lang"] == "kk":
            kk_secs[p["source_id"]].add(p["section_id"])
    aligned = defaultdict(set)
    for l in links:
        aligned[l["kk_section_id"].split(".")[0]].add(l["kk_section_id"])

    lines = [
        "# Extraction report",
        "",
        f"Generated by `{GENERATED_BY}`. Pages are physical PDF pages (1-based); "
        "the docx file has no pages. *Non-Cyrillic* is the share of kk passages where under half the "
        "letters are Cyrillic: a high value suggests a broken font mapping, an English section, or chart noise.",
        "",
        "*Image-only* pages have no text layer (scans or pictures of tables) and are not extracted: "
        "their content is missing from the passages. *Noise dropped* counts paragraphs removed as chart "
        "labels or number soup.",
        "",
        "| source | lang | pages | sections | passages | words | tables | norm fixes | header/footer lines removed | noise dropped | image-only pages | non-Cyrillic (kk) | kk sections aligned |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    warnings = []
    for d in docs:
        ps = by_file[(d["source_id"], d["lang"])]
        if d["lang"] == "kk":
            bad = sum(1 for p in ps if cyrillic_share(p["text"]) < NON_CYRILLIC_WARN)
            share = bad / len(ps) if ps else 0.0
            noncyr = f"{share:.1%}"
            if share > 0.10:
                warnings.append(f"- `{d['source_id']}/kk`: {share:.1%} of passages are mostly non-Cyrillic ({bad} of {len(ps)}).")
            n_sec = len(kk_secs[d["source_id"]])
            al = f"{len(aligned[d['source_id']])}/{n_sec}" if any(x["source_id"] == d["source_id"] and x["lang"] == "en" for x in docs) else "–"
        else:
            noncyr, al = "–", "–"
        if not ps:
            warnings.append(f"- `{d['source_id']}/{d['lang']}`: no passages extracted.")
        img = d.get("image_only_pages", [])
        if img:
            warnings.append(f"- `{d['source_id']}/{d['lang']}`: {len(img)} image-only page(s) not extracted: {_ranges(img)}.")
        fb = d.get("plain_text_fallback_pages", [])
        if fb:
            warnings.append(f"- `{d['source_id']}/{d['lang']}`: {len(fb)} page(s) read in plain-text mode (no headings): {_ranges(fb)}.")
        lines.append(
            f"| {d['source_id']} | {d['lang']} | {d['pages'] if d['pages'] is not None else '–'} | {d['sections']} | "
            f"{d['passages']} | {d['words']} | {d['tables']} | {d['norm_fixes']} | {d['edge_lines_removed']} | "
            f"{d.get('noise_paragraphs_dropped', 0)} | {len(img)} | {noncyr} | {al} |"
        )
    total_p = len(passages)
    lines += [
        "",
        f"Totals: {len(docs)} files, {total_p} passages "
        f"({sum(1 for p in passages if p['lang'] == 'kk')} kk, {sum(1 for p in passages if p['lang'] == 'en')} en), "
        f"{len(tables)} tables, {len(links)} alignment links.",
        "",
        "## Warnings",
        "",
        *(warnings or ["None."]),
        "",
        f"## Sample kk passages (seed {REPORT_SEED})",
        "",
    ]
    kk = [p for p in passages if p["lang"] == "kk"]
    rng = random.Random(REPORT_SEED)
    for p in rng.sample(kk, min(REPORT_SAMPLES, len(kk))):
        pages = p["page_start"] if p["page_start"] == p["page_end"] else f"{p['page_start']}–{p['page_end']}"
        lines += [
            f"### {p['passage_id']} (pages {pages})",
            "",
            f"Section: {p['section_title'] or '(none)'}",
            "",
            *("> " + para if para else ">" for para in p["text"].replace("\n\n", "\n\n").split("\n")),
            "",
        ]
    text = "\n".join(lines).rstrip() + "\n"
    REPORT.write_text(text, encoding="utf-8")
    return text


# --------------------------------------------------------------------------- CLI

def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("step", nargs="?", default="all", choices=["all", "extract", "align", "report"])
    ap.add_argument("--only", nargs="+", metavar="ID", help="re-extract only these source ids (others are kept)")
    ap.add_argument("--jobs", type=int, default=min(4, os.cpu_count() or 1), help="parallel workers (default 4)")
    args = ap.parse_args(argv)
    if args.step in ("all", "extract"):
        step_extract(set(args.only) if args.only else None, args.jobs)
    if args.step in ("all", "align"):
        step_align()
    if args.step in ("all", "report"):
        print()
        print(step_report())
    return 0


if __name__ == "__main__":
    sys.exit(main())
