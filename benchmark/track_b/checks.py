"""Automatic QA checks from style guide §8.

Errors reject an item (or, at template level, stop generation). Warnings are written into the
item for the native-speaker reviewer and never reject it. The rules themselves are defined in
docs/kazakh_style_guide.md; this module only implements them.
"""

from __future__ import annotations

import re

from numfmt import format_number, tolerance_for

KK = "а-яәғқңөұүһі"  # Kazakh Cyrillic lowercase; patterns use re.I for capitals

# §8: no Latin letter touching a Cyrillic one inside a word.
LATIN_IN_CYRILLIC = re.compile(rf"[{KK}][a-z]|[a-z][{KK}]", re.I)

# §3.3 Rule 1/3: no hyphen-suffix right after a bare placeholder, except ordinals («{n}-жылы»).
PLACEHOLDER_SUFFIX = re.compile(rf"\}}-([{KK}]+)", re.I)
ORDINAL_UNITS = ("жыл", "ай", "тоқсан")

PLACEHOLDER = re.compile(r"\{([a-z_][a-z0-9_]*)\}")

# §3.6: the four fixed rounding sentences, optionally with the answer unit folded in.
ROUND_PHRASES = {0: "бүтін санға", 1: "ондық үлеске", 2: "жүздік үлеске", 3: "мыңдық үлеске"}
ROUNDING_SENTENCE = re.compile(
    r"Жауапты (?:[^.?!\n]*? беріп, )?(бүтін санға|ондық үлеске|жүздік үлеске|мыңдық үлеске) дейін дөңгелектеңіз\."
)

# §3.6 / §5.5: the answer unit must be fixed by the question or stated in the rounding sentence.
UNIT_MARKERS = {
    "%": [r"қанша пайыз", r"пайызбен беріп"],
    "теңге": [r"қанша теңге", r"(?<!млн )(?<!млрд )теңгемен беріп"],
    "млн теңге": [r"қанша млн теңге", r"млн теңгемен беріп"],
    "млрд теңге": [r"қанша млрд теңге", r"млрд теңгемен беріп"],
    "жыл": [r"неше жыл", r"жылмен беріп"],
    "ratio": [r"коэффициент", r"қатынас", r"әр теңгесіне", r"неше есе"],
}

# §3.4, §3.5 Avoid list and §5.1 (ЖТСМ never names a computed compounding rate).
AVOID = [
    (r"генерация", "calque «генерациялайды»"),
    (r"\bставка", "calque «ставка»"),
    (r"\bбаланс(?!тық)", "«баланс» for a remaining balance"),
    (r"\bпериод", "calque «период»"),
    (r"қайтарым", "calque «қайтарым»"),
    (r"үшін берілді", "«… үшін берілді» for a loan term"),
    (r"сатылым", "«сатылымдар» for revenue"),
    (r"құндылығ", "«құндылығы» for value"),
    (r"процент", "«процент(тік)»"),
    (r"ЖТСМ|СЖТМ|тиімді сыйақы мөлшерлеме", "ЖТСМ used for a computed rate (§5.1)"),
]

# §2 Acceptable column (allowed; logged so the reviewer can check).
ACCEPTABLE = [
    (r"таза табыс", "таза табыс"),
    (r"жалпы табыс", "жалпы табыс"),
    (r"операциялық табыс", "операциялық табыс"),
    (r"\bшығындар", "шығындар"),
    (r"\bкредит", "кредит"),
    (r"қарыз сомасы", "қарыз сомасы"),
    (r"негізгі қарыз", "негізгі қарыз"),
    (r"өтеу кестесі", "өтеу кестесі"),
    (r"аннуитетті\b", "аннуитетті"),
    (r"сыйақы мөлшерлеме", "сыйақы мөлшерлемесі"),
    (r"номинал мөлшерлеме", "номинал мөлшерлеме"),
    (r"(?<!пайыздық )\bтиімді мөлшерлеме", "тиімді мөлшерлеме"),
    (r"\bсалым(?!шы)", "салым"),
    (r"дисконт мөлшерлемесі|дисконт нормасы", "дисконт мөлшерлемесі / нормасы"),
    (r"дисконтталған құн", "дисконтталған құн"),
    (r"ағымдағы құн", "ағымдағы құн"),
    (r"таза дисконтталған кіріс|таза ағымдағы құн", "NPV variant"),
    (r"кірістіліктің ішкі нормасы|ішкі пайдалылық нормасы|ішкі табыстылық нормасы", "IRR variant"),
    (r"табыстылы", "табыстылық"),
    (r"рентабельділік коэффициенті", "рентабельділік коэффициенті"),
    (r"ROE көрсеткіші", "ROE көрсеткіші"),
    (r"(?<!ағымдағы )өтімділік коэффициенті", "өтімділік коэффициенті"),
    (r"жылдық инфляция", "жылдық инфляция"),
    (r"\bтозу", "тозу"),
    (r"айналым қаражаты", "айналым қаражаты"),
    (r"қарапайым пайыз", "қарапайым пайыз"),
    (r"өзін-өзі ақтау", "өзін-өзі ақтау мерзімі"),
    (r"салық салғанға дейінгі", "салық салғанға дейінгі пайда"),
]

# §8 warning: the same concept named two ways within one item.
SYNONYM_GROUPS = [
    [("несие", r"\bнесие"), ("кредит", r"\bкредит")],
    [("депозит", r"\bдепозит"), ("салым", r"\bсалым(?!шы)")],
    [("таза пайда", r"таза пайда"), ("таза табыс", r"таза табыс")],
    [("келтірілген құн", r"келтірілген құн"), ("дисконтталған құн", r"дисконтталған құн")],
    [("аннуитеттік", r"аннуитеттік"), ("аннуитетті", r"аннуитетті\b")],
    [("пайыздық мөлшерлеме", r"пайыздық мөлшерлеме"), ("сыйақы мөлшерлемесі", r"сыйақы мөлшерлеме")],
    [("тарату құны", r"тарату құн"), ("жою құны", r"жою құн")],
    [("рентабельділік", r"рентабельділі"), ("табыстылық", r"табыстылы")],
    [("кірістілік", r"кірістілі"), ("табыстылық", r"табыстылы")],
    [("баланстық құн", r"баланстық құн"), ("теңгерімдік құн", r"теңгерімдік құн")],
]

BUREAUCRATIC = [r"болып табыл", r"жүзеге асыру барысында", r"көлемінде"]
MAX_SENTENCE_WORDS = 35


def _find(pattern: str, text: str) -> bool:
    return re.search(pattern, text, re.I) is not None


# ---------------------------------------------------------------- template-level


def placeholders(text: str) -> set[str]:
    return set(PLACEHOLDER.findall(text))


def template_errors(t: dict, solver_round: dict, constants: dict) -> list[str]:
    """Checks on the template text itself. Any error stops generation."""
    errs = []
    tid = t["id"]
    wordings = t["wordings"]
    if not 2 <= len(wordings) <= 3:
        errs.append(f"{tid}: needs 2 to 3 wordings, has {len(wordings)}")
    if not t.get("paraphrase_wordings"):
        errs.append(f"{tid}: needs at least one paraphrase wording (§2)")
    for i in t.get("paraphrase_wordings", []):
        if not 0 <= i < len(wordings):
            errs.append(f"{tid}: paraphrase_wordings index {i} out of range")
    if t["solver"] not in solver_round:
        errs.append(f"{tid}: unknown solver {t['solver']}")
    elif solver_round[t["solver"]] != t["round"]:
        errs.append(f"{tid}: round {t['round']} differs from solver round {solver_round[t['solver']]}")
    if abs(t["tolerance"] - tolerance_for(t["round"])) > 1e-12:
        errs.append(f"{tid}: tolerance {t['tolerance']} must be {tolerance_for(t['round'])} (§5.5)")
    if t["unit"] not in UNIT_MARKERS:
        errs.append(f"{tid}: unknown unit {t['unit']!r}")

    shown = {k for k, v in t["variables"].items() if not v.get("hidden")} | set(t.get("derived") or {})
    hidden = {k for k, v in t["variables"].items() if v.get("hidden")}
    sets = []
    for i, w in enumerate(wordings):
        ph = placeholders(w)
        sets.append(ph)
        for m in PLACEHOLDER_SUFFIX.finditer(w):
            if not m.group(1).lower().startswith(ORDINAL_UNITS):
                errs.append(f"{tid} wording {i}: suffix after a bare placeholder: '}}-{m.group(1)}' (§3.3)")
        unknown = ph - shown - set(constants)
        if unknown:
            errs.append(f"{tid} wording {i}: unknown placeholders {sorted(unknown)}")
        if ph & hidden:
            errs.append(f"{tid} wording {i}: hidden variables shown {sorted(ph & hidden)}")
        missing = shown - ph
        if missing:
            errs.append(f"{tid} wording {i}: shown variables missing {sorted(missing)}")
        errs += [f"{tid} wording {i}: {e}" for e in rounding_errors(w, t["round"])]
        errs += [f"{tid} wording {i}: {e}" for e in unit_errors(w, t["unit"])]
    if any(s != sets[0] for s in sets):
        errs.append(f"{tid}: wordings use different placeholders, so they may not describe the same problem (§4.1)")
    return errs


# ---------------------------------------------------------------- item-level errors


def render_errors(text: str) -> list[str]:
    errs = []
    if "{" in text or "}" in text:
        errs.append("leftover brace")
    m = LATIN_IN_CYRILLIC.search(text)
    if m:
        errs.append(f"latin letter in a Cyrillic word near '{text[max(0, m.start() - 10):m.end() + 10]}'")
    if re.search(r"\d\.\d", text):
        errs.append("decimal point instead of comma (§3.2)")
    for m in re.finditer(r"\d{4,}", text):
        is_year = re.fullmatch(r"(19|20)\d\d", m.group()) and re.match(r"\s*ж", text[m.end():])
        if not is_year:
            errs.append(f"number without thousands separator: {m.group()} (§3.2)")
    return errs


def rounding_errors(text: str, digits: int) -> list[str]:
    found = ROUNDING_SENTENCE.findall(text)
    if len(found) != 1:
        return [f"expected exactly one rounding sentence, found {len(found)} (§3.6)"]
    if found[0] != ROUND_PHRASES[digits]:
        return [f"rounding sentence says «{found[0]}» but round = {digits}"]
    return []


def unit_errors(text: str, unit: str) -> list[str]:
    markers = UNIT_MARKERS.get(unit, [])
    if not any(_find(p, text) for p in markers):
        return [f"answer unit {unit!r} is not stated or fixed by the question (§3.6)"]
    return []


def avoid_errors(text: str) -> list[str]:
    return [f"avoid term: {why}" for pat, why in AVOID if _find(pat, text)]


def answer_in_question(text: str, answer: float, digits: int) -> bool:
    num = format_number(abs(answer), digits)
    return re.search(rf"(?<![\d,]){re.escape(num)}(?!\d|,\d)", text) is not None


# ---------------------------------------------------------------- warnings


def sentences(text: str) -> list[str]:
    parts = re.split(r"(?<=[.?!])\s+|\n", text)
    return [p for p in parts if p.strip()]


def warnings_for(text: str, new_terms: list[dict], paraphrase: bool) -> list[str]:
    out = []
    if paraphrase:
        out.append("paraphrase: wording describes the quantity instead of naming it; check it defines the same quantity")
    acc = sorted({label for pat, label in ACCEPTABLE if _find(pat, text)})
    if acc:
        out.append("acceptable_term: " + ", ".join(acc))
    new = [nt["term"] for nt in new_terms if _find(nt["match"], text)]
    if new:
        out.append("term_not_in_style_guide: " + "; ".join(new))
    for group in SYNONYM_GROUPS:
        hits = [name for name, pat in group if _find(pat, text)]
        if len(hits) > 1:
            out.append("two_names_one_concept: " + " / ".join(hits))
    for s in sentences(text):
        n = len(s.split())
        if n > MAX_SENTENCE_WORDS:
            out.append(f"long_sentence: {n} words: «{s[:60]}…»")
    bur = [p for p in BUREAUCRATIC if _find(p, text)]
    if bur:
        out.append("bureaucratic: " + ", ".join(bur))
    return out
