"""`validate` node (code only): render all 30 fills, run solution/style/leak checks, route."""

from __future__ import annotations

from ..common import ta_llm
from ..runtime import Runtime
from ..schemas import AttemptRecord, RevisionRequest, StepsDraft, TemplateTask, to_yaml_steps
from ..validation import select_review_rows, validate_steps

COMPACT_KEYS = ("fill", "question", "solution", "answer", "answer_text", "tolerance", "unit")


def validate(state: dict, rt: Runtime) -> dict:
    task = TemplateTask.model_validate(state["task"])
    tid = task.template_id
    tpl = rt.templates[tid]
    attempt = state["attempt"]
    max_attempts = rt.cfg["max_attempts"]

    if state.get("draft") is None:
        errors = [state.get("writer_error") or "writer returned no draft"]
        steps_yaml, review_rows, max_j = None, [], 0.0
        n_rows, left_out_fills, ties = 0, state.get("left_out_fills") or [], []
    else:
        draft = StepsDraft.model_validate(state["draft"])
        steps_yaml = to_yaml_steps(draft.steps)
        try:
            check_leak = bool(rt.cfg.get("leak_check", {}).get("against_track_b", True))
            res = validate_steps(
                tpl, steps_yaml,
                leak_index=rt.get_leak_index() if check_leak else None,
                check_leak=check_leak,
                allow_left_out=set(state.get("left_out_fills") or []),
            )
        except Exception as e:  # defensive: bad writer shapes must become retry feedback, not crash a run
            res = {"errors": [f"validator exception on candidate: {type(e).__name__}: {e}"], "rows": [], "max_jaccard": 0.0}
        errors = res["errors"]
        max_j = res.get("max_jaccard", 0.0)
        n_rows = len(res["rows"]) if not errors else 0
        left_out_fills = sorted(res.get("left_out_fills") or []) if not errors else (state.get("left_out_fills") or [])
        ties = res.get("tie_candidates") or [] if not errors else []
        review_rows = [
            {k: r[k] for k in COMPACT_KEYS}
            for r in select_review_rows(res["rows"], steps_yaml, k=rt.cfg.get("review_fills", 5))
        ] if not errors else []

    out: dict = {
        "validation": {
            "errors": errors, "warnings": [], "max_jaccard": max_j, "n_rows": n_rows,
            "tie_candidates": ties,
        },
        "left_out_fills": left_out_fills,
        "steps_yaml": steps_yaml if not errors else None,
        "review_rows": review_rows,
    }
    if errors:
        give_up = attempt >= max_attempts
        rec = AttemptRecord(
            template_id=tid, attempt=attempt, draft=state.get("draft"), validation_errors=errors,
            validation_warnings=[], critiques=[], decision="give_up" if give_up else "retry",
            reason="max_attempts" if give_up else "validation",
        )
        out["history"] = [rec.model_dump()]
        if give_up:
            out.update(status="gave_up", give_up_reason="max_attempts")
        else:
            out["revision_request"] = RevisionRequest(
                attempt=attempt + 1, must_fix=[], consider=[], validation_errors=errors, blind_notes=[]
            ).model_dump()
    return out


def after_validate(state: dict):
    if not state["validation"]["errors"]:
        return ["critic_a", "critic_b"]
    return "save_gave_up" if state.get("status") == "gave_up" else "generate"
