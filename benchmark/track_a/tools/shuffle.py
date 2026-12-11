"""Seeded placement of the correct option and distractors into A-D (DESIGN §2 validate)."""

from __future__ import annotations

import random

from schemas import LETTERS, MCQDraft, RenderedItem


def place(seed: int) -> tuple[int, list[int]]:
    """(gold position, order of the three distractors) for this seed. The gold position is
    uniform over A-D, so letters balance across many items."""
    rng = random.Random(seed)
    gold = rng.randrange(4)
    order = [0, 1, 2]
    rng.shuffle(order)
    return gold, order


def render(draft: MCQDraft, seed: int, context_kk: str | None = None) -> RenderedItem:
    gold, order = place(seed)
    options, notes = {}, {}
    di = iter(order)
    for pos, letter in enumerate(LETTERS):
        if pos == gold:
            options[letter] = draft.correct_option_kk
            notes[letter] = "CORRECT"
        else:
            d = draft.distractors[next(di)]
            options[letter] = d.text_kk
            notes[letter] = d.why_wrong
    return RenderedItem(
        question_kk=draft.question_kk,
        context_kk=context_kk,
        options_kk=options,
        answer=LETTERS[gold],
        distractor_notes=notes,
    )
