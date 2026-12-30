"""`aggregate` (code): same accept/revise/give-up philosophy as benchmark/track_a/nodes/aggregate.py."""

from __future__ import annotations

from ..runtime import Runtime
from ..schemas import AttemptRecord, CritiqueVerdict, Issue, RevisionRequest

CRITICS = ("critic_a", "critic_b")


def merge_issues(issues: list[Issue]) -> list[Issue]:
    seen, out = set(), []
    for i in issues:
        key = (i.code, i.severity, i.fill, i.step_number)
        if key not in seen:
            seen.add(key)
            out.append(i)
    return out


def current_critiques(state: dict) -> list[CritiqueVerdict]:
    cur = [CritiqueVerdict.model_validate(c) for c in state.get("critiques", []) if c["attempt"] == state["attempt"]]
    return sorted(cur, key=lambda c: c.critic)


def blind_notes_for(critiques: list[CritiqueVerdict], rows: list[dict]) -> list[str]:
    notes = []
    for c in critiques:
        by_num = {b.item_number: b for b in c.blind}
        for idx in c.blind_mismatches:
            r = rows[idx - 1] if 1 <= idx <= len(rows) else None
            b = by_num.get(idx)
            if r is not None and b is not None:
                notes.append(
                    f"item {idx} (fill {r['fill']}): reviewer got {b.answer} with method '{b.method_en}' "
                    f"while Python gives {r['answer_text']}"
                )
            else:
                notes.append(f"item {idx}: reviewer failed to return one matching numeric answer")
    return notes[:10]


def decide(critiques: list[CritiqueVerdict], rows: list[dict], attempt: int, max_attempts: int):
    # Fixed v1 questions mean blind prompts are identical on every attempt: replaying an identical
    # blind solve cannot change. Blind mismatches are therefore reviewed by the critic (slip vs
    # genuine ambiguity -> AMBIGUOUS_METHOD) and flagged in AcceptedSteps for the independent agent
    # review, instead of causing an automatic blind-mismatch retry loop.
    issues: list[Issue] = []
    for c in critiques:
        issues.extend(c.issues)
    must_fix = merge_issues([i for i in issues if i.severity == "ERROR"])
    consider = merge_issues([i for i in issues if i.severity == "WARNING"])
    blind_notes = blind_notes_for(critiques, rows)

    if len(critiques) == len(CRITICS) and not must_fix and all(c.verdict == "pass" for c in critiques):
        return "accept", None, must_fix, consider, blind_notes
    if critiques and all(c.verdict == "template_unusable" for c in critiques):
        return "give_up", "template_unusable", must_fix, consider, blind_notes
    if attempt < max_attempts:
        return "retry", "revise", must_fix, consider, blind_notes
    return "give_up", "max_attempts", must_fix, consider, blind_notes


def aggregate(state: dict, rt: Runtime) -> dict:
    critiques = current_critiques(state)
    if {c.critic for c in critiques} != set(CRITICS):
        raise RuntimeError(f"aggregate expected both critics, got {[c.critic for c in critiques]}")
    decision, reason, must_fix, consider, blind_notes = decide(
        critiques, state["review_rows"], state["attempt"], rt.cfg["max_attempts"]
    )
    rec = AttemptRecord(
        template_id=state["template_id"], attempt=state["attempt"], draft=state["draft"],
        validation_errors=[], validation_warnings=[], critiques=critiques,
        decision=decision, reason=reason,
    )
    out: dict = {"history": [rec.model_dump()]}
    if decision == "accept":
        out["status"] = "accepted"
    elif decision == "give_up":
        out.update(status="gave_up", give_up_reason=reason or "max_attempts")
    else:
        out["revision_request"] = RevisionRequest(
            attempt=state["attempt"] + 1, must_fix=must_fix, consider=consider,
            validation_errors=[], blind_notes=blind_notes,
        ).model_dump()
    return out


def after_aggregate(state: dict) -> str:
    if state.get("status") == "accepted":
        return "save_accepted"
    if state.get("status") == "gave_up":
        return "save_gave_up"
    return "generate"
