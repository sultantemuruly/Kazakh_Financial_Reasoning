"""Style-guide terms (§2) and Kazakh term stemming. No network, no LLM.

The style guide is the authority: this module only parses it. `prompt_section` returns the raw
text of a section marked [prompt] so code can paste it into prompts without retyping.
"""

from __future__ import annotations

import re
import unicodedata
from functools import lru_cache
from pathlib import Path

# Common Kazakh plural, possessive and case endings, longest first. Stripped repeatedly while the
# stem keeps at least MIN_STEM letters. A simple rule, not a morphological analyser: it only has
# to group «өтімділігі» with «өтімділік» and «капиталдың» with «капитал».
SUFFIXES = sorted(
    """
    лардың лердің дардың дердің тардың тердің ларының лерінің дарының дерінің тарының терінің
    ларын лерін дарын дерін тарын терін ларға лерге дарға дерге тарға терге
    ларда лерде дарда дерде тарда терде лардан лерден дардан дерден тардан терден
    лары лері дары дері тары тері лар лер дар дер тар тер
    ының інің ның нің дың дің тың тің
    ына іне на не ға ге қа ке а е
    ын ін н ды ді ты ті ны ні
    да де та те нда нде
    дан ден тан тен нан нен
    мен бен пен
    дағы дегі тағы тегі
    сы сі ы і
    """.split(),
    key=len,
    reverse=True,
)
MIN_STEM = 4
FINAL_VOICING = {"г": "к", "ғ": "қ", "б": "п"}  # өтімділігі -> өтімділіг -> өтімділік


def normalize_term(text: str) -> str:
    t = unicodedata.normalize("NFC", text).lower()
    t = re.sub(r"\([^)]*\)", " ", t)  # abbreviations in parentheses
    t = re.sub(r"[«»\"'“”„.,:;!?]", " ", t)
    return " ".join(t.split())


def _stem_word(w: str) -> str:
    changed = True
    while changed:
        changed = False
        for s in SUFFIXES:
            if w.endswith(s) and len(w) - len(s) >= MIN_STEM:
                w = w[: -len(s)]
                changed = True
                break
    if w and w[-1] in FINAL_VOICING:
        w = w[:-1] + FINAL_VOICING[w[-1]]
    return w


def term_stem(term: str) -> str:
    """Lowercase, NFC, strip quotes and parenthesised abbreviations, then strip common case,
    possessive and plural suffixes from each word."""
    return " ".join(_stem_word(w) for w in normalize_term(term).split())


# ---------------------------------------------------------------- style guide parsing


def _read(path: str | Path) -> str:
    return Path(path).read_text(encoding="utf-8")


def prompt_section(style_guide: str | Path, heading_number: str) -> str:
    """Raw text of the style-guide section with this number (e.g. '3.1', '2.3'), heading
    included, up to the next heading of the same or higher level."""
    text = _read(style_guide)
    lines = text.splitlines()
    pat = re.compile(rf"^(#+)\s+{re.escape(heading_number)}\.?\s")
    for i, line in enumerate(lines):
        m = pat.match(line)
        if m:
            level = len(m.group(1))
            out = [line]
            for nxt in lines[i + 1 :]:
                h = re.match(r"^(#+)\s", nxt)
                if h and len(h.group(1)) <= level:
                    break
                out.append(nxt)
            return "\n".join(out).strip()
    raise KeyError(f"style guide has no section {heading_number}")


def named_section(style_guide: str | Path, heading_text: str) -> str:
    """Raw text of the section whose heading contains `heading_text` (for unnumbered headings
    like '### Track A critic prompt block [prompt]')."""
    lines = _read(style_guide).splitlines()
    for i, line in enumerate(lines):
        m = re.match(r"^(#+)\s", line)
        if m and heading_text in line:
            level = len(m.group(1))
            out = [line]
            for nxt in lines[i + 1 :]:
                h = re.match(r"^(#+)\s", nxt)
                if h and len(h.group(1)) <= level:
                    break
                out.append(nxt)
            return "\n".join(out).strip()
    raise KeyError(heading_text)


def terms_block(style_guide: str | Path, subsections: list[str]) -> str:
    """§2 rule list plus the given §2.x tables, verbatim."""
    full = prompt_section(style_guide, "2")
    intro = full.split("\n### ", 1)[0].strip()
    return "\n\n".join([intro] + [prompt_section(style_guide, s) for s in subsections])


def _cells(row: str) -> list[str]:
    return [c.strip() for c in row.strip().strip("|").split("|")]


def _bold_terms(cell: str) -> list[str]:
    return [t.strip() for t in re.findall(r"\*\*(.+?)\*\*", cell)]


def _split_variants(cell: str) -> list[str]:
    cell = re.sub(r"\([^)]*\)", "", cell)
    return [v.strip(" *") for v in re.split(r"[;,]", cell) if v.strip(" *—-")]


@lru_cache(maxsize=4)
def load_terms(style_guide: str) -> list[dict]:
    """Rows of the §2 tables: {section, english, preferred, acceptable, note}."""
    text = prompt_section(style_guide, "2")
    rows, section = [], None
    for line in text.splitlines():
        h = re.match(r"^###\s+(2\.\d+)", line)
        if h:
            section = h.group(1)
            continue
        if not line.startswith("|") or section is None:
            continue
        cells = _cells(line)
        if len(cells) < 3 or cells[0] in ("English", "") or set(cells[0]) <= set("-: "):
            continue
        preferred = _bold_terms(cells[1]) or [cells[1]]
        rows.append(
            {
                "section": section,
                "english": cells[0],
                "preferred": preferred[0],
                "acceptable": _split_variants(cells[2]) if cells[2] != "—" else [],
                "note": cells[-1] if len(cells) >= 5 else "",
            }
        )
    return rows


def _stems_overlap(a: str, b: str) -> bool:
    sa, sb = term_stem(a).split(), term_stem(b).split()
    if not sa or not sb:
        return False
    short, long_ = (sa, sb) if len(sa) <= len(sb) else (sb, sa)
    return all(any(x.startswith(y) or y.startswith(x) for y in long_) for x in short)


def lookup_term(style_guide: str | Path, term: str) -> list[dict]:
    """Style-guide §2 rows whose preferred or acceptable Kazakh term matches `term` (by stem),
    or whose English name matches it."""
    out = []
    for r in load_terms(str(style_guide)):
        names = [r["preferred"], *r["acceptable"]]
        if any(_stems_overlap(term, n) for n in names) or term.strip().lower() == r["english"].lower():
            out.append(r)
    return out
