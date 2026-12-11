"""`critic_a`, `critic_b` (and the pilot reference critic): call 1 blind solve, call 2 review.
A critic sees only the passage, the English reference, the item and the writer's notes; never
the other critic, earlier attempts or the writer's model. No tools."""

from __future__ import annotations

from llm import CallMeta
from prompts import fill
from runtime import Runtime
from schemas import BlindAnswer, Concept, CritiqueOutput, CritiqueVerdict, RenderedItem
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


def review_system(rt: Runtime) -> str:
    sg = rt.style_guide
    return fill(
        rt.prompt("critic_review")["system"],
        style_guide_section_8_track_a_critic_block=terms.named_section(sg, "Track A critic prompt block"),
        style_guide_section_2_terms=terms.prompt_section(sg, "2"),
    )


def review_messages(
    rt: Runtime, item: RenderedItem, passage: dict, subtype: str, rationale: str, blind: BlindAnswer
) -> list[dict]:
    en = get_en_reference(passage, rt.alignment, rt.en_sections)
    notes = "\n".join(f"{k}: {v}" for k, v in sorted(item.distractor_notes.items()))
    user = fill(
        rt.prompt("critic_review")["user"],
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
    return [{"role": "system", "content": review_system(rt)}, {"role": "user", "content": user}]


def critique_item(
    rt: Runtime, role: str, item: RenderedItem, passage: dict, subtype: str, rationale: str,
    concept_id: str, attempt: int, node_prefix: str | None = None,
) -> CritiqueVerdict:
    prefix = node_prefix or role
    extra = {"answer": item.answer, "concept_id": concept_id}
    blind = rt.client.structured(
        role, blind_messages(rt, item, passage), BlindAnswer,
        CallMeta(node=f"{prefix}_blind", concept_id=concept_id, attempt=attempt,
                 prompt_version=rt.prompt_version("critic_blind"), extra=extra),
    )
    review = rt.client.structured(
        role, review_messages(rt, item, passage, subtype, rationale, blind), CritiqueOutput,
        CallMeta(node=f"{prefix}_review", concept_id=concept_id, attempt=attempt,
                 prompt_version=rt.prompt_version("critic_review"), extra=extra),
    )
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
