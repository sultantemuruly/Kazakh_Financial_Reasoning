"""`save_accepted` / `save_gave_up`: idempotent writes to run-local JSONL (never to templates_v2_kk.yaml)."""

from __future__ import annotations

from ..common import ta_llm
from ..runtime import Runtime
from ..schemas import AcceptedSteps, AttemptRecord, GaveUpRecord, Provenance
from .aggregate import current_critiques

KEY_SEP = "#"


def _write_attempts(rt: Runtime, history: list[dict]) -> None:
    for h in history:
        rec = AttemptRecord.model_validate(h).model_dump()
        rec["key"] = f"{rec['template_id']}{KEY_SEP}{rec['attempt']}"
        rec["run_id"] = rt.run_id
        rt.write_jsonl("attempts.jsonl", rec, key="key")


def _prompt_versions(rt: Runtime) -> dict[str, str]:
    return {k: rt.prompt_version(k) for k in ("gen", "critic_blind", "critic_review")}


def save_accepted(state: dict, rt: Runtime) -> dict:
    tid = state["template_id"]
    tpl = rt.templates[tid]
    critiques = current_critiques(state)
    prov = Provenance(
        run_id=rt.run_id, template_id=tid, models=state["roles"],
        prompt_versions=_prompt_versions(rt), attempts=state["attempt"], code_commit=rt.commit,
        started_at=state["started_at"], finished_at=ta_llm.now_iso(),
        max_jaccard_track_b=round(state["validation"].get("max_jaccard", 0.0), 5),
        critic_scores={c.critic: c.scores.model_dump() for c in critiques},
        mock=rt.is_mock,
    )
    rec = AcceptedSteps(
        id=tid, template_id=tid, steps=state["steps_yaml"],
        solver=tpl.get("solver") if tpl.get("solver") != tid else None,
        provenance=prov,
        blind_mismatches={c.critic: c.blind_mismatches for c in critiques if c.blind_mismatches},
        left_out_fills=sorted(state.get("left_out_fills") or []),
    )
    rt.write_jsonl("accepted_steps.jsonl", rec.model_dump(), key="id")
    _write_attempts(rt, state.get("history", []))
    return {}


def save_gave_up(state: dict, rt: Runtime) -> dict:
    tid = state["template_id"]
    reason = state.get("give_up_reason") or "max_attempts"
    if reason not in ("max_attempts", "template_unusable", "writer_invalid"):
        reason = "max_attempts"
    last_errors = (state.get("validation") or {}).get("errors") or []
    rec = GaveUpRecord(
        id=tid, template_id=tid, reason=reason,
        attempts=[AttemptRecord.model_validate(h) for h in state.get("history", [])],
        last_errors=last_errors[:10],
    )
    rt.write_jsonl("gave_up.jsonl", rec.model_dump(), key="id")
    _write_attempts(rt, state.get("history", []))
    return {}
