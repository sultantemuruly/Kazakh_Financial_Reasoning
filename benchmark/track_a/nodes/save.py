"""`save_accepted` / `save_gave_up` (code): write TrackAItem or GaveUpRecord plus every attempt.
Writes are keyed, so a node rerun after a crash doesn't duplicate records."""

from __future__ import annotations

from llm import now_iso
from runtime import Runtime, source_url
from schemas import (
    AttemptRecord, Concept, CritiqueVerdict, GaveUpRecord, Issue, MCQDraft, Provenance, RenderedItem, SourceRef,
    TrackAItem,
)
from tools.passages import passage_sha256

from nodes.aggregate import current_critiques, merge_issues


def item_id(concept_id: str) -> str:
    return f"A.{concept_id}"


def _write_attempts(rt: Runtime, history: list[dict]) -> None:
    for h in history:
        rec = AttemptRecord.model_validate(h).model_dump()
        rec["key"] = f'{rec["concept_id"]}#{rec["attempt"]}'
        rec["run_id"] = rt.run_id
        rt.write_jsonl("attempts.jsonl", rec, key="key")


def _prompt_versions(rt: Runtime) -> dict[str, str]:
    return {k: rt.prompt_version(k) for k in ("gen", "critic_blind", "critic_review")}


def save_accepted(state: dict, rt: Runtime) -> dict:
    concept = Concept.model_validate(state["concept"])
    passage = rt.index.get_passage(concept.passage_id)
    draft = MCQDraft.model_validate(state["draft"])
    item = RenderedItem.model_validate(state["item"])
    critiques: list[CritiqueVerdict] = current_critiques(state)
    warnings: list[Issue] = merge_issues([i for c in critiques for i in c.issues if i.severity == "WARNING"])
    rec = TrackAItem(
        id=item_id(concept.concept_id),
        subtype=concept.subtype,
        topic=concept.topic,
        question_kk=item.question_kk,
        context_kk=item.context_kk,
        options_kk=item.options_kk,
        answer=item.answer,
        key_terms_kk=draft.key_terms_kk,
        source=SourceRef(
            source_id=concept.source_id, passage_id=concept.passage_id,
            pages=[passage.get("page_start"), passage.get("page_end")],
            url=source_url(rt.sources, concept.source_id), license=passage["license"],
            passage_sha256=passage_sha256(passage), evidence_quote=draft.evidence_quote,
        ),
        provenance=Provenance(
            run_id=rt.run_id, concept_id=concept.concept_id, models=state["roles"],
            prompt_versions=_prompt_versions(rt), attempts=state["attempt"], code_commit=rt.commit,
            started_at=state["started_at"], finished_at=now_iso(),
        ),
        critic_warnings=warnings,
        critic_scores={c.critic: c.scores for c in critiques},
        validation_warnings=state["validation"]["warnings"],
    )
    rt.write_jsonl("candidates.jsonl", rec.model_dump(), key="id")
    _write_attempts(rt, state.get("history", []))
    return {}


def save_gave_up(state: dict, rt: Runtime) -> dict:
    concept = Concept.model_validate(state["concept"])
    rec = GaveUpRecord(
        concept=concept,
        reason=state.get("give_up_reason") or "max_attempts",
        attempts=[AttemptRecord.model_validate(h) for h in state.get("history", [])],
    ).model_dump()
    rec["run_id"] = rt.run_id
    rec["concept_id"] = concept.concept_id
    rt.write_jsonl("gave_up.jsonl", rec, key="concept_id")
    _write_attempts(rt, state.get("history", []))
    return {}
