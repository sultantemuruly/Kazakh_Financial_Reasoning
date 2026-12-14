"""`critic_a`, `critic_b` (and the pilot reference critic): call 1 blind solve, call 2 review.
A critic sees only the passage, the English reference, the item and the writer's notes; never
the other critic, earlier attempts or the writer's model. No tools."""

from __future__ import annotations

from llm import CallMeta
from prompts import fill
from runtime import Runtime
from schemas import WARNING_CODES, BlindAnswer, Concept, CritiqueOutput, CritiqueVerdict, RenderedItem
from tools import terms
from tools.alignment import get_en_reference
from tools.passages import truncate


def _context_block(item: RenderedItem) -> str:
    return f"\nExcerpt shown with the question:\n«{item.context_kk}»\n" if item.context_kk else ""


def blind_messages(rt: Runtime, item: RenderedItem, passage: dict) -> list[dict]:
    p = rt.prompt("critic_blind")
    user = fill(
        p["user"], text=passage["text"], context_block=_context_block(item), question_kk=item.question_kk,
        **{k: item.options_kk[k] for k in "ABCD"},
    )
    return [{"role": "system", "content": p["system"]}, {"role": "user", "content": user}]


def review_system(rt: Runtime, prompt: str = "critic_review") -> str:
    sg = rt.style_guide
    return fill(
        rt.prompt(prompt)["system"],
        style_guide_section_8_track_a_critic_block=terms.named_section(sg, "Track A critic prompt block"),
        style_guide_section_2_terms=terms.prompt_section(sg, "2"),
    )


def review_messages(
    rt: Runtime, item: RenderedItem, passage: dict, subtype: str, rationale: str, blind: BlindAnswer,
    prompt: str = "critic_review",
) -> list[dict]:
    en = get_en_reference(passage, rt.alignment, rt.en_sections)
    notes = "\n".join(f"{k}: {v}" for k, v in sorted(item.distractor_notes.items()))
    user = fill(
        rt.prompt(prompt)["user"],
        text=passage["text"],
        en_text=truncate(en, rt.cfg["tool_result_chars"]) if en else "none",
        subtype=subtype,
        context_block=_context_block(item),
        question_kk=item.question_kk,
        **{k: item.options_kk[k] for k in "ABCD"},
        answer=item.answer,
        rationale=rationale,
        distractor_notes=notes,
        blind_answer=blind.answer,
        blind_reason=blind.reason,
    )
    return [{"role": "system", "content": review_system(rt, prompt)}, {"role": "user", "content": user}]


def enforce_severity(review: CritiqueOutput) -> CritiqueOutput:
    """Style guide §8 rules: WARNING codes are never ERRORs, and DISTRACTOR_IMPLAUSIBLE on a
    single distractor is a WARNING. Downgrade any that a critic marked ERROR, and turn a
    `revise` verdict with no ERROR left into `pass`."""
    weak = [i for i in review.issues if i.code == "DISTRACTOR_IMPLAUSIBLE" and i.severity == "ERROR"]
    # One weak distractor is a WARNING (§8). Only provable when every such ERROR names an option
    # letter and they name one letter; "item" means the critic claims two or more.
    single_weak = bool(weak) and all(i.location in "ABCD" for i in weak) and len({i.location for i in weak}) == 1
    issues = [
        i.model_copy(update={"severity": "WARNING"})
        if i.severity == "ERROR" and (i.code in WARNING_CODES or (single_weak and i.code == "DISTRACTOR_IMPLAUSIBLE"))
        else i
        for i in review.issues
    ]
    verdict = review.verdict
    if verdict == "revise" and not any(i.severity == "ERROR" for i in issues):
        verdict = "pass"
    return review.model_copy(update={"issues": issues, "verdict": verdict})


def critique_item(
    rt: Runtime, role: str, item: RenderedItem, passage: dict, subtype: str, rationale: str,
    concept_id: str, attempt: int, node_prefix: str | None = None, review_prompt: str = "critic_review",
) -> CritiqueVerdict:
    """Blind answer, then review. `review_prompt` names a config `prompts` entry (the pilot
    reference critic uses `reference_review` when the config sets one)."""
    prefix = node_prefix or role
    extra = {"answer": item.answer, "concept_id": concept_id}
    blind = rt.client.structured(
        role, blind_messages(rt, item, passage), BlindAnswer,
        CallMeta(node=f"{prefix}_blind", concept_id=concept_id, attempt=attempt,
                 prompt_version=rt.prompt_version("critic_blind"), extra=extra),
    )
    review = rt.client.structured(
        role, review_messages(rt, item, passage, subtype, rationale, blind, review_prompt), CritiqueOutput,
        CallMeta(node=f"{prefix}_review", concept_id=concept_id, attempt=attempt,
                 prompt_version=rt.prompt_version(review_prompt), extra=extra),
    )
    review = enforce_severity(review)
    return CritiqueVerdict(
        **review.model_dump(), critic=role, model_id=rt.cfg["models"][role]["id"], attempt=attempt, blind=blind
    )


def critic_node(state: dict, rt: Runtime, role: str) -> dict:
    concept = Concept.model_validate(state["concept"])
    item = RenderedItem.model_validate(state["item"])
    passage = rt.index.get_passage(concept.passage_id)
    v = critique_item(
        rt, role, item, passage, concept.subtype, state["draft"]["rationale"], concept.concept_id, state["attempt"]
    )
    return {"critiques": [v.model_dump()]}
