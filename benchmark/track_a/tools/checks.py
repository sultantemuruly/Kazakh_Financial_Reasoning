"""Code checks run by `validate` (DESIGN §2). Errors send the draft back to the writer and count
as an attempt; warnings travel with the item to the reviewer. The rules come from DESIGN §2 and
style guide §3.1, §3.6 and §8; this module only implements them.
"""

from __future__ import annotations

import re

from schemas import MCQDraft
from tools.passages import WORD, normalize_ws, split_sentences
from tools.terms import lookup_term, prompt_section, term_stem

KK = "а-яәғқңөұүһі"
# Same pattern as track_b/checks.py LATIN_IN_CYRILLIC (style guide §8); a test keeps them equal.
LATIN_IN_CYRILLIC = re.compile(rf"[{KK}][a-z]|[a-z][{KK}]", re.I)

# "All / none of the above" in Kazakh.
ALL_NONE = re.compile(
    r"жоғарыда(ғы|ғылар)|барлығы дұрыс|бәрі дұрыс|барлық жауап|ешқайсысы|ешбірі дұрыс емес|дұрыс жауап жоқ",
    re.I,
)
# Absolute or extreme words that mark an option as wrong (gen_v2 distractor rules; the pilot's
# reference critic flagged «тек», «барлық», «жойылады», «нөлге тең» as giveaways).
ABSOLUTE = re.compile(r"(?<!\w)(тек|барлы[қғ]\w*|ешқашан|әрқашан|мүлдем|жойыл\w*|нөлге)(?!\w)", re.I)
MIN_IMPLICATION_WORDS = 3  # term_implication options state effects on two quantities, never one word
# Track A question ending: a question mark, or a polite imperative (style guide §3.6:
# «… есептеңіз.», «… анықтаңыз.», «… табыңыз.», «… көрсетіңіз.»).
GOOD_ENDING = re.compile(r"(\?|[а-яәғқңөұүһі]+(ңыз|ңіз)\.)$", re.I)

MAX_EXCERPT_WORDS = 60
MAX_QUOTE_WORDS = 60
MAX_QUESTION_WORDS = 35
LENGTH_RATIO = 1.30
LONGEST_RATIO = 1.20
MIN_LONGEST_GAP = 4  # characters; below this a "longer" key is one letter of a short term
STOPWORDS = {
    "және", "немесе", "бойынша", "үшін", "қандай", "қай", "қайсысы", "қалай", "қанша", "болып", "болса", "болады",
    "жағдайда", "кезде", "осы", "сол", "бұл", "оның", "мен", "бен", "пен", "деген", "дегеніміз", "туралы",
    "арқылы", "кейін", "дейін", "сияқты", "ретінде", "тиіс", "керек", "мүмкін", "өзгереді", "аталады",
}


def _norm_quote(s: str) -> str:
    return normalize_ws(s).strip(" «»\"“”„")


def quote_in_passage(quote: str, text: str) -> bool:
    """The quote is an exact substring of the passage, ignoring whitespace differences and
    surrounding quotation marks."""
    q = _norm_quote(quote)
    return bool(q) and q in normalize_ws(text)


def _norm_option(s: str) -> str:
    return re.sub(r"[^\w]+", " ", s.lower()).strip()


def _stems(text: str) -> set[str]:
    return {term_stem(w) for w in WORD.findall(text.lower()) if len(w) >= 3 and not w.isdigit()}


# Derivational suffixes stripped for the leak check only (term lookup keeps term_stem as is):
# «банктік» -> «банк», «өтімділік» -> «өтімді» -> handled by term_stem's case rules.
DERIVATIONAL = ("лық", "лік", "дық", "дік", "тық", "тік")
MIN_ROOT = 4        # «банк» is a root
MIN_INFIX_ROOT = 5  # a root found inside a compound («мерзім» in «ұзақмерзімді»)


# Generic and auxiliary roots that say nothing about the answer (pilot-04 false positives:
# «бағалағысы келеді» vs «болып келетін», and «қаржы» in every finance item). Matched by root.
GENERIC_ROOT_WORDS = (
    "келеді", "келетін", "болып", "болады", "болатын", "етеді", "ететін", "жасайды", "береді", "алады",
    "тұрады", "қаржы", "қаржылық", "қаражат", "көрсетеді", "мүмкіндік", "негізгі", "жалпы", "белгілі",
    # pilot-05: «есеп» and «зейнетақы» run through whole topics, not one answer
    "есеп", "зейнетақы",
)
# Roots too short for prefix matching (pilot-05: «етілс» from «рұқсат етілсе» vs «қамтамасыз
# етілген», «елдек» from «елдегі»): the auxiliary verb «ет-/етіл-» and «ел» (country) with
# case endings.
GENERIC_ROOT_RE = re.compile(r"^(?:ет(?:іл)?\w{0,4}|ел(?:де|ге|ді|дер|ін|і)\w{0,4}|ел)$")


# An abbreviation in brackets after an option, e.g. «(ННШ)» (pilot-05: made up for distractors).
BRACKET_ABBR = re.compile(r"\(([А-ЯӘҒҚҢӨҰҮҺІЁ]{2,8})\)")


def made_up_abbreviations(options: list[str], passage_text: str, terms_section: str) -> list[str]:
    """Bracketed abbreviations in options that appear in neither the passage nor style guide
    §2 (§8 TERM_WRONG: an invented abbreviation teaches a false term). Pass §2 only: §8 quotes
    the made-up ones as examples."""
    known = passage_text + "\n" + terms_section
    found = {m.group(1) for o in options for m in BRACKET_ABBR.finditer(o)}
    return sorted(a for a in found if not re.search(rf"(?<![\w]){re.escape(a)}(?![\w])", known))


def _terms_section(style_guide: str) -> str:
    try:
        return prompt_section(style_guide, "2")
    except KeyError:  # a style guide without §2
        return style_guide


def _root(w: str) -> str:
    r = term_stem(w)
    for suf in DERIVATIONAL:
        if r.endswith(suf) and len(r) - len(suf) >= MIN_ROOT:
            return term_stem(r[: -len(suf)])
    return r


def _roots(text: str) -> set[str]:
    return {_root(w) for w in WORD.findall(text.lower()) if len(w) >= MIN_ROOT and not w.isdigit()}


def term_roots(text: str) -> set[str]:
    """Content roots of a term or text, without generic and auxiliary roots."""
    generic = {_root(g) for g in GENERIC_ROOT_WORDS}
    return {
        r for r in _roots(text)
        if not GENERIC_ROOT_RE.match(r) and not any(_root_same(r, g) for g in generic)
    }


def same_concept(a: str, b: str) -> bool:
    """Two Kazakh terms name the same concept family: they share at least two content roots and
    those cover at least two thirds of the shorter term («мемлекеттік бюджет балансы» ~
    «мемлекеттік бюджет тапшылығы»). A one-word term matches only the same root."""
    ra, rb = term_roots(a), term_roots(b)
    if not ra or not rb:
        return False
    short, long_ = sorted((ra, rb), key=len)
    shared = {r for r in short if any(_root_same(r, o) for o in long_)}
    if len(short) == 1:
        return len(shared) == 1 and len(long_) == 1
    return len(shared) >= 2 and len(shared) * 3 >= len(short) * 2


def _root_same(a: str, b: str) -> bool:
    """Same root: one is a prefix of the other (both >= 4 letters), or the shorter (>= 5
    letters) sits inside the longer, as in a compound written as one word."""
    short, long_ = sorted((a, b), key=len)
    if len(short) < MIN_ROOT:
        return False
    return long_.startswith(short) or (len(short) >= MIN_INFIX_ROOT and short in long_)


def excerpt_text(draft: MCQDraft, passage_text: str) -> str | None:
    """Cut the cited excerpt from the passage by sentence indices (code, not the writer)."""
    if draft.excerpt_span is None:
        return None
    sents = split_sentences(passage_text)
    s, e = draft.excerpt_span.start, draft.excerpt_span.end
    if not (0 <= s <= e < len(sents)):
        return None
    return " ".join(sents[s : e + 1])


def term_present(term: str, text: str) -> bool:
    """At least half of the term's words appear (by stem) in the text."""
    words = [w for w in term_stem(term).split() if len(w) >= 3]
    if not words:
        return False
    have = _stems(text)
    hits = sum(1 for w in words if any(_same(w, h) or w == h for h in have))
    return hits * 2 >= len(words)


ABBREVIATION = re.compile(r"^[A-ZА-ЯӘҒҚҢӨҰҮҺІЁ]{2,8}$")


def abbreviation_spelled_out(abbr: str, text: str, passage_text: str) -> bool:
    """The mined term is an abbreviation («ККЗ», «ETF») and the item spells it out instead
    (style guide §8: no bracketed abbreviation on one option only). Accepted if consecutive
    words of the text have the abbreviation's initials («Күтілетін кредиттік зиян»), or if the
    text contains the words the passage puts before «(ABBR)» («биржалық инвестициялық
    қорлардың (ETF)»)."""
    abbr = abbr.strip()
    if not ABBREVIATION.match(abbr):
        return False
    words = WORD.findall(text)
    n = len(abbr)
    if any("".join(w[0] for w in words[i : i + n]).upper() == abbr for i in range(len(words) - n + 1)):
        return True
    for m in re.finditer(rf"((?:\w+\s+){{{n}}})\(\s*{re.escape(abbr)}\s*\)", passage_text):
        if term_present(m.group(1), text):
            return True
    return False


def _same(a: str, b: str) -> bool:
    """Two stems match if one is a prefix of the other (the stemmer is simple, so «қабілеті»
    and «қабілетін» can stem one letter apart)."""
    return min(len(a), len(b)) >= 4 and (a.startswith(b) or b.startswith(a))


def leaked_words(draft: MCQDraft, source: str | None = None) -> list[str]:
    """Roots of `source` (the question by default; not stopwords) shared by the correct option
    and by no distractor (style guide §8 ANSWER_LEAK: a shared root, not a synonym). Roots are
    matched after stripping case and derivational suffixes («банк» ~ «Банктік») and inside
    compounds («мерзімдегі» ~ «Ұзақмерзімді»)."""
    stop = {_root(s) for s in STOPWORDS}
    q = {w for w in term_roots(draft.question_kk if source is None else source) if w not in stop}
    correct = _roots(draft.correct_option_kk)
    others = set().union(*(_roots(d.text_kk) for d in draft.distractors))
    return sorted(
        w for w in q if any(_root_same(w, c) for c in correct) and not any(_root_same(w, o) for o in others)
    )


def key_clearly_longest(draft: MCQDraft) -> bool:
    """The key is over LONGEST_RATIO times and at least MIN_LONGEST_GAP characters longer than
    every distractor (batch-01: five accepted items where the key was the longest option)."""
    others = [len(d.text_kk) for d in draft.distractors]
    key_len = len(draft.correct_option_kk)
    return bool(others) and key_len > LONGEST_RATIO * max(others) and key_len - max(others) >= MIN_LONGEST_GAP


# Loan words (style guide §2: «несие», «кредит», «қарыз»; never two in one item). Fixed terms and
# derived adjectives and verbal nouns («кредиттеу», lending) are not the loan noun: «бюджеттік кредит», «қарыз алушы», «кредиттік
# тәуекел», «несиелік», «кредитор», «қарыздық», state or external «қарыз» (debt).
LOAN_FIXED = re.compile(
    r"бюджеттік\s+кредит\w*|қарыз\s+алушы\w*|(?:мемлекеттік|сыртқы|ішкі)\s+қарыз\w*", re.I
)
LOAN_FAMILIES = {
    "несие": re.compile(r"^несие(?!лік|леу)\w*$"),
    "кредит": re.compile(r"^кредит(?!тік|ор|теу)\w*$"),
    "қарыз": re.compile(r"^қарыз(?!дық)\w*$"),
}


def mixed_loan_words(texts: list[str]) -> list[str]:
    """Loan-noun families used in the item, if there are two or more."""
    words = WORD.findall(LOAN_FIXED.sub(" ", " ".join(texts).lower()))
    found = [name for name, pat in LOAN_FAMILIES.items() if any(pat.match(w) for w in words)]
    return found if len(found) >= 2 else []


def run_checks(draft: MCQDraft, passage: dict, term_kk: str, style_guide: str) -> tuple[list[str], list[str]]:
    """Return (errors, warnings) for a draft. Error and warning texts are English."""
    errors: list[str] = []
    warnings: list[str] = []
    options = [draft.correct_option_kk] + [d.text_kk for d in draft.distractors]
    kazakh_text = [draft.question_kk, *options]

    if not quote_in_passage(draft.evidence_quote, passage["text"]):
        errors.append("evidence_quote is not an exact substring of the passage")
    elif len(WORD.findall(draft.evidence_quote)) > MAX_QUOTE_WORDS:
        errors.append(f"evidence_quote is over {MAX_QUOTE_WORDS} words")

    normed = [_norm_option(o) for o in options]
    if len(set(normed)) < 4 or any(not o for o in normed):
        errors.append("options are not four distinct non-empty texts")
    if any(ALL_NONE.search(o) for o in options):
        errors.append("an option is 'all of the above' / 'none of the above'")
    absolute = sorted({m.group(1).lower() for o in options for m in ABSOLUTE.finditer(o)})
    if absolute:
        errors.append(f"an option uses absolute or extreme wording ({', '.join(absolute)}); reviewers read it as a giveaway")
    if draft.subtype == "term_implication":
        short = [o for o in options if len(WORD.findall(o)) < MIN_IMPLICATION_WORDS or "," not in o]
        if short:
            errors.append(
                f"term_implication options must state the effect on two related quantities, as two "
                f"comma-separated parts (e.g. «ROE төмендейді, ROA өзгермейді»), not a single word: {' | '.join(short)}"
            )

    abbr = made_up_abbreviations(options, passage["text"], _terms_section(style_guide))
    if abbr:
        errors.append(
            f"an option carries an abbreviation found in neither the passage nor style guide §2 "
            f"({', '.join(abbr)}); drop it (style guide §8 TERM_WRONG: no made-up abbreviations)"
        )

    for t in kazakh_text:
        m = LATIN_IN_CYRILLIC.search(t)
        if m:
            errors.append(f"Latin letter inside a Kazakh word near «{t[max(0, m.start() - 10) : m.end() + 10]}»")

    if not GOOD_ENDING.search(draft.question_kk.strip()):
        errors.append("question must end with '?' or a polite imperative such as «… анықтаңыз.» (style guide §3.6)")

    if not term_present(term_kk, " ".join(kazakh_text)) and not abbreviation_spelled_out(
        term_kk, " ".join(kazakh_text), passage["text"]
    ):
        errors.append(f"the key term «{term_kk}» appears in neither the question nor the options")

    leak = leaked_words(draft)
    if leak:
        errors.append(f"only the correct option repeats question word(s): {', '.join(leak)}")

    if draft.subtype == "interpret_in_context":
        ex = excerpt_text(draft, passage["text"])
        # No excerpt is allowed: the question then sets out a scenario that uses the term.
        if draft.excerpt_span is None:
            pass
        elif ex is None:
            errors.append("excerpt_span is outside the passage's sentence list")
        elif len(WORD.findall(ex)) > MAX_EXCERPT_WORDS:
            errors.append(f"excerpt is over {MAX_EXCERPT_WORDS} words")
        else:
            if LATIN_IN_CYRILLIC.search(ex):
                warnings.append("the cited excerpt contains a Latin letter inside a Kazakh word (source text)")
            term_roots = _roots(term_kk)
            ex_leak = [w for w in leaked_words(draft, ex) if not any(_root_same(w, t) for t in term_roots)]
            if ex_leak:
                errors.append(
                    f"only the correct option repeats excerpt word(s): {', '.join(ex_leak)}; the excerpt "
                    f"must not state the key (drop the excerpt or use a scenario)"
                )
    elif draft.excerpt_span is not None:
        warnings.append(f"excerpt_span ignored for subtype {draft.subtype}")

    others = [len(d.text_kk) for d in draft.distractors]
    key_len = len(draft.correct_option_kk)
    if key_clearly_longest(draft):
        errors.append("the correct option is clearly the longest (over 20% and at least "
                      f"{MIN_LONGEST_GAP} characters longer than every distractor): a single-out leak "
                      "(style guide §8 ANSWER_LEAK); make the four options similar in length")
    elif others and key_len > LENGTH_RATIO * (sum(others) / len(others)):
        warnings.append("the correct option is more than 30% longer than the distractors on average")
    mixed = mixed_loan_words(kazakh_text)
    if mixed:
        warnings.append(f"the item mixes words for a loan ({', '.join(mixed)}); style guide §2: one term per item")
    if len(WORD.findall(draft.question_kk)) > MAX_QUESTION_WORDS:
        warnings.append(f"the question is over {MAX_QUESTION_WORDS} words")
    if not lookup_term(style_guide, term_kk):
        warnings.append(f"«{term_kk}» is not in style guide §2")
    return errors, warnings
