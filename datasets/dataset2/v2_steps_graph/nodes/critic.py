"""`critic_a`, `critic_b` (and optional extra role callers): blind solve batch -> review batch."""

from __future__ import annotations

import json

from prompts import fill

from ..common import prompt_section, ta_llm
from ..runtime import Runtime
from ..schemas import BlindBatch, CritiqueVerdict, Issue, ReviewOutput, WARNING_CODE_SET


def blind_matches(row: dict, value: float) -> bool:
    tol = float(row.get("tolerance") or 0.0) * 1.05 + 1e-9
    return abs(float(value) - float(row["answer"])) <= tol


def blind_messages(rt: Runtime, rows: list[dict]) -> list[dict]:
    p = rt.prompt("critic_blind")
    items = "\n\n".join(f"Item {i}:\n{r['question']}" for i, r in enumerate(rows, start=1))
    user = fill(p["user"], n_items=len(rows), items=items)
    return [{"role": "system", "content": p["system"]}, {"role": "user", "content": user}]


def review_system(rt: Runtime) -> str:
    sg = rt.style_guide
    p = rt.prompt("critic_review")
    return fill(
        p["system"],
        style_31=prompt_section(sg, "3.1"),
        style_54=prompt_section(sg, "5.4"),
        style_55=prompt_section(sg, "5.5"),
    )


def review_messages(rt: Runtime, state: dict, blind: BlindBatch) -> list[dict]:
    task = state["task"]
    tid = state["template_id"]
    rows = state["review_rows"]
    items = []
    for i, r in enumerate(rows, start=1):
        items.append(
            f"Item {i} (fill {r['fill']}):\n"
            f"Question:\n{r['question']}\n\n"
            f"Rendered solution (code filled every <calc> result):\n{r['solution']}\n\n"
            f"Python answer: {r['answer_text']}"
        )
    blind_lines = []
    by_num = {b.item_number: b for b in blind.answers}
    for i in range(1, len(rows) + 1):
        b = by_num.get(i)
        blind_lines.append(
            f"Item {i}: answer = {b.answer}, method = {b.method_en}" if b else f"Item {i}: no blind answer returned"
        )
    for i, r in enumerate(rows, start=1):
        b = by_num.get(i)
        if b is not None and not blind_matches(r, b.answer):
            blind_lines.append(
                f"Code note: on item {i} (fill {r['fill']}) your blind answer {b.answer} differs from Python's "
                f"{r['answer_text']}. During review decide whether your own blind arithmetic slipped (if the steps "
                "are correct, verdict can still be pass) or whether the question's method is genuinely ambiguous "
                f"(then report AMBIGUOUS_METHOD). Shown Python answer for item {i} is {r['answer_text']}."
            )
    from .generate import area_terms_text

    user = fill(
        rt.prompt("critic_review")["user"],
        template_id=tid,
        difficulty=task["difficulty"],
        answer_unit=task["unit"],
        step_template_json=json.dumps(state["steps_yaml"], ensure_ascii=False, indent=1),
        items="\n\n".join(items),
        blind_answers="\n".join(blind_lines),
        terms_block=area_terms_text(rt, task["area"]),
    )
    return [{"role": "system", "content": review_system(rt)}, {"role": "user", "content": user}]


def enforce_severity(review: ReviewOutput) -> ReviewOutput:
    """Warning-only codes never become ERROR; `revise` with no remaining ERROR becomes `pass`."""
    issues = [
        i.model_copy(update={"severity": "WARNING"})
        if i.severity == "ERROR" and i.code in WARNING_CODE_SET
        else i
        for i in review.issues
    ]
    verdict = review.verdict
    if verdict == "revise" and not any(i.severity == "ERROR" for i in issues):
        verdict = "pass"
    return review.model_copy(update={"issues": issues, "verdict": verdict})


def compute_blind_mismatches(rows: list[dict], blind: BlindBatch) -> list[int]:
    n = len(rows)
    by_num: dict[int, float] = {}
    bad = []
    for b in blind.answers:
        if b.item_number < 1 or b.item_number > n or b.item_number in by_num:
            bad.append(b.item_number)
        by_num[b.item_number] = b.answer
    mismatches = set(x for x in bad if isinstance(x, int))
    for i, r in enumerate(rows, start=1):
        if i not in by_num or not blind_matches(r, by_num[i]):
            mismatches.add(i)
    return sorted(mismatches)


def critic_node(state: dict, rt: Runtime, role: str) -> dict:
    tid = state["template_id"]
    attempt = state["attempt"]
    rows = state["review_rows"]
    extra = {"rows": rows, "template_id": tid}

    blind = rt.client.structured(
        role, blind_messages(rt, rows), BlindBatch,
        ta_llm.CallMeta(
            node=f"{role}_blind", concept_id=tid, attempt=attempt,
            prompt_version=rt.prompt_version("critic_blind"), extra=extra,
        ),
    )
    mismatches = compute_blind_mismatches(rows, blind)
    review = rt.client.structured(
        role, review_messages(rt, state, blind), ReviewOutput,
        ta_llm.CallMeta(
            node=f"{role}_review", concept_id=tid, attempt=attempt,
            prompt_version=rt.prompt_version("critic_review"),
            extra={**extra, "blind": blind.model_dump(), "blind_mismatches": mismatches},
        ),
    )
    review = enforce_severity(review)
    verdict = CritiqueVerdict(
        critic=role, model_id=rt.cfg["models"][role]["id"], attempt=attempt,
        verdict=review.verdict, issues=review.issues, scores=review.scores,
        blind=blind.answers, blind_mismatches=mismatches,
    )
    return {"critiques": [verdict.model_dump()]}
