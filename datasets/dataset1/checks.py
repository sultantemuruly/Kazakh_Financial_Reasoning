"""Code checks on written dataset1 tasks, run before the critic (DESIGN.md §3.2). A task that
fails any error check goes to rejected.jsonl with the reasons, and no critic call is paid for it.

Errors: task type not assigned or repeated; term missing (or, for name_term, given away in the
question); for distinguish no second term or a second term missing from the question; length
limits; more than `max_copy_words` consecutive words copied from a supporting passage; lettered
options; and dataset2 `style.py` errors that apply to prose (leftover braces, nan/inf, negative
zero) plus style guide §8's error «no Latin letters inside Cyrillic words».
Warnings (kept with the example): case suffix on a bare number, style guide «Avoid» terms,
sentences over 35 words — dataset2 `style.py` warnings.
"""

from __future__ import annotations

import re

from common import d2_style, longest_shared_run, term_in_text, term_stem, word_count, WORD

# A lettered option: «A)», «B.», «Б)», at a line start or after a space, at least twice.
LETTERED = re.compile(r"(?:^|\s)[A-DАБВГабвгa-d][).]\s", re.M)
# Sentence ends: . ! ? … followed by space/end; ignores decimal commas and abbreviations with a dot
# followed by a lowercase letter.
SENT_END = re.compile(r"[.!?…](?=\s+[«\"(]?[A-ZА-ЯӘҒҚҢӨҰҮҺІЁ0-9]|\s*$)")
MARKDOWN = re.compile(r"(^|\n)\s*(#|[-*•]\s|\d+[.)]\s)|\*\*")


def sentence_count(text: str) -> int:
    t = text.strip()
    if not t:
        return 0
    n = len(SENT_END.findall(t))
    return n if n else 1


# Words of the question frames in writer_v2 («Қаржыда ... не дейді?»): never a giveaway (batch-01:
# «қаржыда» matched the head word of «тұрақты қаржыландыру»).
FRAME_WORDS = {"қаржыда"}


def _uses_term_words(term: str, text: str) -> bool:
    """The name_term question gives the answer away: it contains the term's head word (its last
    content word) or more than half of its content words (by stem, 4+ letters). One generic word
    of a multi-word term («банк» in «банк холдингі») is allowed (decision after pilot-01)."""
    ws = [w for w in term_stem(term).split() if len(w) >= 4]
    if not ws:
        return term.strip().lower() in text.lower()
    have = {term_stem(w) for w in WORD.findall(text.lower()) if len(w) >= 3 and w not in FRAME_WORDS}

    def hit(w: str) -> bool:
        return any(h == w or h.startswith(w) or (len(h) >= 4 and w.startswith(h)) for h in have)

    hits = [hit(w) for w in ws]
    return hits[-1] or sum(hits) * 2 > len(ws)


def style_issues(text: str, where: str) -> tuple[list[str], list[str]]:
    st = d2_style()
    errors, warnings = [], []
    if st.LEFTOVER.search(text):
        errors.append(f"{where}: leftover brace")
    if st.NAN.search(text):
        errors.append(f"{where}: nan/inf")
    if st.NEG_ZERO.search(text):
        errors.append(f"{where}: negative zero")
    if st.MIXED_SCRIPT.search(text):
        errors.append(f"{where}: Latin letter inside a Cyrillic word")
    m = st.NUMBER_SUFFIX.search(text)
    if m:
        warnings.append(f"{where}: case suffix on a bare number «{m.group(0)}»")
    for term in st.AVOID:
        # «қайтарым» is avoided, «қайтарымсыз» (non-repayable) is not: no -сыз/-сіз after the match
        if re.search(re.escape(term) + r"(?!с[ыі]з)", text.lower()):
            warnings.append(f"{where}: avoided term «{term}»")
    for sent in st.SENTENCE.findall(text):
        if len(sent.split()) > st.MAX_WORDS:
            warnings.append(f"{where}: sentence of {len(sent.split())} words")
    return errors, warnings


def check_task(task: dict, term: str, assigned: list[str], seen_types: list[str], passages: list[str],
               limits: dict) -> tuple[list[str], list[str]]:
    """`task` has task_type, term2_kk, user (the full user turn, excerpt included), question (the
    writer's part) and assistant. `passages`: full texts of the supporting passages."""
    errors: list[str] = []
    warnings: list[str] = []
    tt, user, q, ans = task["task_type"], task["user"], task.get("question", task["user"]), task["assistant"]
    if tt not in assigned:
        errors.append(f"task type {tt} not assigned")
    elif tt in seen_types:
        errors.append(f"task type {tt} repeated")
    if not q.strip() or not ans.strip():
        errors.append("empty turn")
        return errors, warnings
    with_passage = tt in ("explain_in_context", "passage_question")

    # term present
    if tt == "name_term":
        if not term_in_text(term, ans):
            errors.append("name_term: term not in the answer")
        if _uses_term_words(term, q):
            errors.append("name_term: the question contains the term")
    elif not term_in_text(term, q + " " + ans):
        errors.append("term not in the task")
    if tt == "distinguish":
        t2 = (task.get("term2_kk") or "").strip()
        if not t2:
            errors.append("distinguish: no second term")
        elif not term_in_text(t2, q):
            errors.append("distinguish: second term not in the question")
        if not term_in_text(term, q):
            errors.append("distinguish: term not in the question")

    # length
    lim_user = limits["user_words_with_passage"] if with_passage else limits["user_words_without_passage"]
    if word_count(user) > lim_user:
        errors.append(f"user turn {word_count(user)} words > {lim_user}")
    if word_count(ans) > limits["assistant_words"]:
        errors.append(f"answer {word_count(ans)} words > {limits['assistant_words']}")
    lo, hi = limits["assistant_sentences"]
    ns = sentence_count(ans)
    if not lo <= ns <= hi:
        errors.append(f"answer has {ns} sentences (allowed {lo}-{hi})")

    # copying
    run = max((longest_shared_run(ans, p) for p in passages), default=0)
    if run > limits["max_copy_words"]:
        errors.append(f"answer copies {run} consecutive passage words > {limits['max_copy_words']}")

    # format
    for where, text in (("user", q), ("assistant", ans)):
        if len(LETTERED.findall(text)) >= 2:
            errors.append(f"{where}: lettered options")
        if MARKDOWN.search(text):
            errors.append(f"{where}: list or Markdown")
        e, w = style_issues(text, where)
        errors += e
        warnings += w
    return errors, warnings
