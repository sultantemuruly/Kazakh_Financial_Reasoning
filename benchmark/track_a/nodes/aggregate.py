"""`aggregate` (code): the DESIGN §4 routing rule.

accept   if both blind answers == key AND no ERROR from either AND both verdicts == pass
give up  if both verdicts == concept_unusable
revise   if attempt < max_attempts   (any disagreement counts as revise, not a vote)
give up  otherwise (max_attempts)
"""

from __future__ import annotations

from runtime import Runtime
from schemas import AttemptRecord, CritiqueVerdict, Issue, RenderedItem, RevisionRequest

CRITICS = ("critic_a", "critic_b")


def merge_issues(issues: list[Issue]) -> list[Issue]:
    """One issue per (code, location); the first explanation wins. Critic identities are dropped."""
    seen, out = set(), []
    for i in issues:
        key = (i.code, i.location)
        if key not in seen:
            seen.add(key)
            out.append(i)
    return out


def current_critiques(state: dict) -> list[CritiqueVerdict]:
    cur = [CritiqueVerdict.model_validate(c) for c in state.get("critiques", []) if c["attempt"] == state["attempt"]]
    return sorted(cur, key=lambda c: c.critic)


def decide(critiques: list[CritiqueVerdict], gold: str, attempt: int, max_attempts: int):
    """Return (decision, reason, must_fix, consider). decision: accept | retry | give_up."""
    issues: list[Issue] = []
    for c in critiques:
        if c.blind.answer != gold:
            issues.append(Issue(
                code="BLIND_MISMATCH", severity="ERROR", location="item",
                explanation=f"A reviewer answering without the key chose {c.blind.answer}, not {gold}: {c.blind.reason}",
                suggested_fix=None,
            ))
        issues.extend(c.issues)
    must_fix = merge_issues([i for i in issues if i.severity == "ERROR"])
    consider = merge_issues([i for i in issues if i.severity == "WARNING"])
    if (
        all(c.blind.answer == gold for c in critiques)
        and not must_fix
        and all(c.verdict == "pass" for c in critiques)
    ):
        return "accept", None, must_fix, consider
    if all(c.verdict == "concept_unusable" for c in critiques):
        return "give_up", "concept_unusable", must_fix, consider
    if attempt < max_attempts:
        return "retry", "revise", must_fix, consider
    return "give_up", "max_attempts", must_fix, consider


def aggregate(state: dict, rt: Runtime) -> dict:
    critiques = current_critiques(state)
    if {c.critic for c in critiques} != set(CRITICS):
        raise RuntimeError(f"aggregate expected both critics, got {[c.critic for c in critiques]}")
    item = RenderedItem.model_validate(state["item"])
    attempt = state["attempt"]
    decision, reason, must_fix, consider = decide(critiques, item.answer, attempt, rt.cfg["max_attempts"])
    rec = AttemptRecord(
        concept_id=state["concept"]["concept_id"], attempt=attempt, draft=state["draft"],
        validation_errors=[], validation_warnings=state["validation"]["warnings"], item=item,
        critiques=critiques, decision=decision, reason=reason,
    )
    out: dict = {"history": [rec.model_dump()]}
    if decision == "accept":
        out["status"] = "accepted"
    elif decision == "give_up":
        out.update(status="gave_up", give_up_reason=reason)
    else:
        out["revision_request"] = RevisionRequest(
            attempt=attempt + 1, must_fix=must_fix, consider=consider, blind_answers=[c.blind for c in critiques]
        ).model_dump()
    return out


def after_aggregate(state: dict) -> str:
    if state.get("status") == "accepted":
        return "save_accepted"
    if state.get("status") == "gave_up":
        return "save_gave_up"
    return "generate"
