"""Shared helpers for the dataset1 scripts: paths, config, passages, term stems, excerpts, the
LLM client and the modules reused from Track A and dataset2.

Track A's `llm.py`, `schemas.py`, `prompts.py` and `tools/terms.py` are imported from
benchmark/track_a/ by path (that folder goes on sys.path), never copied or edited. dataset2's
`style.py` and `leak_check.py`, and `overlap/overlap.py`, are loaded by file path under their own
module names, because dataset1 also has a `leak_check.py` and a `generate.py`.
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import random
import re
import subprocess
import sys
import threading
import unicodedata
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
DATASETS = HERE.parent
REPO = DATASETS.parent
BENCH = REPO / "benchmark"
TRACK_A = BENCH / "track_a"

if str(TRACK_A) not in sys.path:
    sys.path.append(str(TRACK_A))  # appended: dataset1's own modules stay first

import llm  # noqa: E402  (benchmark/track_a/llm.py)
import schemas  # noqa: E402,F401  (benchmark/track_a/schemas.py)
from prompts import fill, load_prompt  # noqa: E402  (benchmark/track_a/prompts.py)
from tools.terms import normalize_term, prompt_section, term_stem, terms_block  # noqa: E402,F401

WORD = re.compile(r"\w+", re.UNICODE)
WITH_PASSAGE = ("explain_in_context", "passage_question")
EXCERPT_LEAD = "Мәтін үзіндісі:"  # first line of a user turn that shows an excerpt
SENTENCE_SPLIT = re.compile(r"(?<=[.!?;])\s+|\n+")
KK_LETTERS = "а-яәғқңөұүһі"


_LOAD_LOCK = threading.Lock()
_LOADED: dict[str, object] = {}


def load_module(name: str, path: Path):
    """Import a file under a module name of our choosing, once, thread-safe (generate.py checks
    tasks in worker threads)."""
    with _LOAD_LOCK:
        if name in _LOADED:
            return _LOADED[name]
        spec = importlib.util.spec_from_file_location(name, path)
        mod = importlib.util.module_from_spec(spec)
        sys.modules[name] = mod
        spec.loader.exec_module(mod)
        _LOADED[name] = mod
        return mod


def d2_style():
    return load_module("d2_style", DATASETS / "dataset2" / "style.py")


def d2_leak():
    return load_module("d2_leak_check", DATASETS / "dataset2" / "leak_check.py")


def overlap_mod():
    return load_module("d1_overlap", DATASETS / "overlap" / "overlap.py")


# ---------------------------------------------------------------- config and files


def load_config(path: str | Path | None = None) -> dict:
    return yaml.safe_load(Path(path or HERE / "config.yaml").read_text(encoding="utf-8"))


def dpath(cfg: dict, key: str) -> Path:
    p = Path(cfg["paths"][key])
    return p if p.is_absolute() else (DATASETS / p).resolve()


def run_dir(cfg: dict, run: str, create: bool = True) -> Path:
    d = dpath(cfg, "runs") / run
    if create:
        d.mkdir(parents=True, exist_ok=True)
    return d


def out_dir(cfg: dict) -> Path:
    d = dpath(cfg, "out")
    d.mkdir(parents=True, exist_ok=True)
    return d


def read_jsonl(path: Path) -> list[dict]:
    if not Path(path).exists():
        return []
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def write_jsonl(path: Path, rows: list[dict]) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def load_passages(cfg: dict, path: str | Path | None = None) -> list[dict]:
    p = Path(path) if path else dpath(cfg, "passages")
    if not p.exists():
        raise SystemExit(f"{p} is missing. Rebuild the pool with the commands in CLAUDE.md "
                         "(extract, overlap, quality).")
    return [r for r in read_jsonl(p) if r.get("lang", "kk") == "kk"]


def load_env() -> None:
    try:
        from dotenv import load_dotenv

        load_dotenv(REPO / ".env")
    except ImportError:
        pass


def git_commit() -> str:
    try:
        out = subprocess.run(["git", "rev-parse", "HEAD"], cwd=REPO, capture_output=True, text=True, check=True)
        dirty = subprocess.run(["git", "status", "--porcelain"], cwd=REPO, capture_output=True, text=True).stdout
        return out.stdout.strip() + ("-dirty" if dirty.strip() else "")
    except Exception:
        return "unknown"


def prompt_parts(cfg: dict, name: str) -> dict[str, str]:
    return load_prompt(str(dpath(cfg, "prompts")), cfg["prompts"][name])


def make_client(cfg: dict, run: str, *, mock_script=None, hard_stop: float | None = None,
                timeout_s: float = 240) -> llm.BaseClient:
    """OpenRouter client (or MockClient) logging to runs/<run>/llm_calls.jsonl, which is also the
    replay cache. `hard_stop`: no paid call once the run's logged spend reaches it."""
    log = llm.CallLog(run_dir(cfg, run) / "llm_calls.jsonl")
    if mock_script is not None:
        client = llm.MockClient(cfg["models"], log, run, mock_script)
        client.hard_stop = hard_stop
        return client
    load_env()
    return llm.OpenRouterClient(cfg["models"], log, run, hard_stop=hard_stop, timeout_s=timeout_s)


def seeded(seed: int, *parts: object) -> random.Random:
    return random.Random(":".join([str(seed), *map(str, parts)]))


def short_hash(text: str, n: int = 6) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:n]


# ---------------------------------------------------------------- text and terms


def nfc(text: str) -> str:
    return unicodedata.normalize("NFC", text)


def words(text: str) -> list[str]:
    return WORD.findall(text)


def word_count(text: str) -> int:
    return len(WORD.findall(text))


def clean_term(term: str) -> str:
    """Trim spaces, quotes and trailing punctuation; keep the passage's spelling and case."""
    t = nfc(term).strip()
    t = re.sub(r"\s+", " ", t)
    t = re.sub(r"\s*\(бұдан әрі\b.*$", "", t, flags=re.I)  # «X (бұдан әрі – Y)» keeps X
    if t.count("(") > t.count(")"):                         # cut at an unclosed bracket
        t = t[: t.rfind("(")]
    t = t.strip(" «»\"“”„'.,;:–—-")
    return t


def stem_key(term: str) -> str:
    """Track A's term_stem: one key for the case and possessive forms of a term."""
    return term_stem(term)


def text_stems(text: str) -> set[str]:
    return {term_stem(w) for w in WORD.findall(text.lower()) if len(w) >= 3 and not w.isdigit()}


def _stem_match(a: str, b: str) -> bool:
    if a == b:
        return True
    short, long_ = sorted((a, b), key=len)
    return len(short) >= 4 and long_.startswith(short)


FULL_TERM_SKIP = {"мен", "бен", "пен", "және", "немесе", "не", "мен/немесе"}
_VOICING = {"к": "[кг]", "қ": "[қғ]", "п": "[пб]", "г": "[гк]", "ғ": "[ғқ]", "б": "[бп]"}


def _full_term_words(term: str) -> list[str]:
    """The term's words that must all be found: stems of 3+ letters, hyphenated words split,
    conjunctions left out."""
    out = []
    for w in term_stem(term).split():
        for part in w.split("-"):
            if len(part) >= 3 and part not in FULL_TERM_SKIP:
                out.append(part)
    return out


def full_term_in_text(term: str, text: str) -> bool:
    """Every word of the term (3+ letters) appears in the text: a text stem that starts with it,
    or a text word that starts with it allowing the final consonant to alternate (рейтинк ~
    рейтинг-, белк ~ белгі) or a verbal noun's final vowel to drop (орналастыру ~
    орналастырылатын). Used where the text must really contain the term: the excerpt sentence, the
    miner's term-in-passage check and the queue's own-passage check (fix after batch-02,
    docs/archive/dataset1_reviews/batch-02.md §9 P1). A word with signs other than letters (P&A) is searched as is."""
    ws = _full_term_words(term)
    if not ws:
        return bool(term.strip()) and term.strip().lower() in text.lower()
    low = text.lower()
    have = text_stems(text)
    words = set(WORD.findall(low))
    for w in ws:
        if not w.replace("-", "").isalpha():
            if w not in low:
                return False
            continue
        # a text stem that extends the term's word, or one the stemmer cut at most 2 letters shorter;
        # never a short text word that is only a prefix of it («қаржы» is not «қаржыландыру»)
        if any(h.startswith(w) or (len(h) >= 4 and w.startswith(h) and len(h) >= len(w) - 2) for h in have):
            continue
        pat = re.compile(re.escape(w[:-1]) + _VOICING.get(w[-1], re.escape(w[-1])))
        if any(pat.match(x) for x in words):
            continue
        # a verbal noun in another verb form: орналастыру ~ орналастырылатын
        if len(w) >= 6 and w[-1] in "ую" and any(x.startswith(w[:-1]) for x in words):
            continue
        return False
    return True


def term_phrase_in(term: str, text: str, slack: int = 2) -> bool:
    """The whole term as a phrase: full_term_in_text on one window of the term's word count +
    `slack` words. full_term_in_text alone finds each word anywhere in the text, so an excerpt
    with «жеке» in one sentence and «тұлға» in another passes it. leak_check's «excerpt lacks
    the term» uses this (dataset1 audit, AUDIT.md: C1, C2, M1)."""
    n = len(words(term))
    toks = words(text)
    return any(full_term_in_text(term, " ".join(toks[i:i + n + slack])) for i in range(max(1, len(toks))))


def term_in_text(term: str, text: str) -> bool:
    """At least half of the term's words (3+ letters) appear in the text by stem. Loose on
    purpose: the task checks use it, where the writer may inflect or shorten the term."""
    ws = [w for w in term_stem(term).split() if len(w) >= 3]
    if not ws:
        # short terms and abbreviations: plain case-insensitive search
        return bool(term.strip()) and term.strip().lower() in text.lower()
    have = text_stems(text)
    hits = sum(1 for w in ws if any(_stem_match(w, h) for h in have))
    return hits * 2 >= len(ws)


# Shared-root dedup, after Track A's same_concept (tools/checks.py), which compares the content
# roots of two terms. Track A merges a whole concept family (two shared roots are enough), which
# would fold «борыштық бағалы қағаздар» into «эмиссиялық бағалы қағаздар»; for terminology data
# those are two terms worth teaching. So here two terms are the same term only when every content
# root of each matches a root of the other (or their stems are equal): «амортизацияланған құн» and
# «амортизацияланған құнын» merge, «бағалы қағаз» and «борыштық бағалы қағаздар» stay apart.
DERIVATIONAL = ("лық", "лік", "дық", "дік", "тық", "тік")
GENERIC_ROOTS = {"қаржы", "қаржылық", "қаражат", "негізгі", "жалпы", "өзге", "басқа", "тиісті", "белгілі"}


def _root(w: str) -> str:
    r = term_stem(w)
    for suf in DERIVATIONAL:
        if r.endswith(suf) and len(r) - len(suf) >= 4:
            return term_stem(r[: -len(suf)])
    return r


def term_roots(term: str) -> set[str]:
    generic = {_root(g) for g in GENERIC_ROOTS}
    return {_root(w) for w in WORD.findall(normalize_term(term)) if len(w) >= 3 and not w.isdigit()} - generic


def _root_same(a: str, b: str) -> bool:
    short, long_ = sorted((a, b), key=len)
    if len(short) < 3:
        return False
    return long_.startswith(short) or (len(short) >= 5 and short in long_)


def same_term(a: str, b: str) -> bool:
    if stem_key(a) == stem_key(b):
        return True
    ra, rb = term_roots(a), term_roots(b)
    if not ra or not rb:
        return False
    return all(any(_root_same(x, y) for y in rb) for x in ra) and all(any(_root_same(y, x) for x in ra) for y in rb)


def sentences(text: str) -> list[str]:
    return [s.strip() for s in SENTENCE_SPLIT.split(text) if s and s.strip()]


def excerpt(text: str, term: str, max_words: int = 150) -> str:
    """Whole sentences around the first sentence that contains the whole term (every word, see
    full_term_in_text), at most `max_words` words. Grows forward first, then backward. A single
    sentence over the limit is cut to the words around the term. The text is never edited
    otherwise (typos stay). Only when no sentence holds the whole term (a supporting passage that
    spreads it over two sentences) does it fall back to the first sentence with half of its words;
    term_queue.py drops a term whose own passage has no such sentence."""
    sents = sentences(text)
    if not sents:
        return ""
    hit = next((i for i, s in enumerate(sents) if full_term_in_text(term, s)), None)
    if hit is None:
        hit = next((i for i, s in enumerate(sents) if term_in_text(term, s)), 0)
    if word_count(sents[hit]) > max_words:
        toks = sents[hit].split()
        stems = [w for w in term_stem(term).split() if len(w) >= 3]
        pos = next((i for i, t in enumerate(toks) if stems and _stem_match(stems[0], term_stem(t))), 0)
        start = max(0, min(pos - max_words // 3, len(toks) - max_words))
        return " ".join(toks[start : start + max_words])
    lo = hi = hit
    total = word_count(sents[hit])
    grew = True
    while grew:
        grew = False
        if hi + 1 < len(sents) and total + word_count(sents[hi + 1]) <= max_words:
            hi += 1
            total += word_count(sents[hi])
            grew = True
        if lo - 1 >= 0 and total + word_count(sents[lo - 1]) <= max_words:
            lo -= 1
            total += word_count(sents[lo])
            grew = True
    return " ".join(sents[lo : hi + 1])


def norm_tokens(text: str) -> list[str]:
    """Tokens for copy checks: NFC, lower case, numbers as 0 (overlap.py's normalisation)."""
    return overlap_mod().tokens(text)


def longest_shared_run(a: str, b: str) -> int:
    """Length in words of the longest word sequence of `a` that also occurs in `b`."""
    ta, tb = norm_tokens(a), norm_tokens(b)
    if not ta or not tb:
        return 0
    # dynamic programming over a x b, fine for answers (<=120 words) against passages (<=1000)
    best = 0
    prev = [0] * (len(tb) + 1)
    for x in ta:
        cur = [0] * (len(tb) + 1)
        for j, y in enumerate(tb, start=1):
            if x == y:
                cur[j] = prev[j - 1] + 1
                if cur[j] > best:
                    best = cur[j]
        prev = cur
    return best


def env_key_present() -> bool:
    load_env()
    return bool(os.environ.get("OPENROUTER_API_KEY"))


# ---------------------------------------------------------------- excluded organisations


def source_of(passage_id: str) -> str:
    return passage_id.split(".kk.")[0] if ".kk." in passage_id else passage_id.split(".")[0]


def names_excluded(text: str, source_id: str, cfg: dict) -> str | None:
    """The excluded organisation a text names (config `excluded_names`), or None. Texts from an
    allowed source (the Social Code, which names the pension fund in its own definitions) pass."""
    ex = cfg.get("excluded_names") or {}
    if source_id in ex.get("allowed_sources", []):
        return None
    for pat in ex.get("patterns", []):
        m = re.search(pat, text)
        if m:
            return m.group(0)
    return None
