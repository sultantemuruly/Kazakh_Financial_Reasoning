"""`validate` (code): DESIGN §2 checks, then the seeded shuffle into A-D. On failure it builds
the RevisionRequest (or the give-up) itself, because routing functions can't write state."""

from __future__ import annotations

from runtime import Runtime
from schemas import AttemptRecord, Concept, MCQDraft, RevisionRequest
from tools.checks import excerpt_text, run_checks
from tools.shuffle import render


def validate(state: dict, rt: Runtime) -> dict:
    concept = Concept.model_validate(state["concept"])
    passage = rt.index.get_passage(concept.passage_id)
    attempt = state["attempt"]
    if state.get("draft") is None:
        errors, warnings, item = [state.get("writer_error") or "the writer returned no draft"], [], None
    else:
        draft = MCQDraft.model_validate(state["draft"])
        errors, warnings = run_checks(draft, passage, concept.term_kk, rt.style_guide)
        item = None
        if not errors:
            context = excerpt_text(draft, passage["text"]) if draft.subtype == "interpret_in_context" else None
            item = render(draft, state["seed"] + attempt, context).model_dump()
    out: dict = {"validation": {"errors": errors, "warnings": warnings}, "item": item}
    if errors:
        give_up = attempt >= rt.cfg["max_attempts"]
        out["history"] = [
            AttemptRecord(
                concept_id=concept.concept_id, attempt=attempt, draft=state.get("draft"), validation_errors=errors,
                validation_warnings=warnings, item=None, critiques=[], decision="give_up" if give_up else "retry",
                reason="max_attempts" if give_up else "validation",
            ).model_dump()
        ]
        if give_up:
            out.update(status="gave_up", give_up_reason="max_attempts")
        else:
            out["revision_request"] = RevisionRequest(
                attempt=attempt + 1, must_fix=[], consider=[], blind_answers=[], validation_errors=errors
            ).model_dump()
    return out


def after_validate(state: dict):
    if not state["validation"]["errors"]:
        return ["critic_a", "critic_b"]
    return "save_gave_up" if state.get("status") == "gave_up" else "generate"
