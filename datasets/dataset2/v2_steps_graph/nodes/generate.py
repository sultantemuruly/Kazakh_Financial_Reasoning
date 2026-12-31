"""`generate` node: writer produces a structured StepsDraft; conversation history is kept for revision."""

from __future__ import annotations

import json

from prompts import fill

from ..common import prompt_section, ta_llm, terms_block
from ..runtime import Runtime
from ..schemas import Issue, RevisionRequest, StepsDraft, TemplateTask
from ..specs import non_prose_spec


def system_message(rt: Runtime) -> dict:
    sg = rt.style_guide
    p = rt.prompt("gen")
    # Plain string content (not a cache_control content part) works across DeepInfra, Mistral and
    # OpenRouter's OpenAI-compatible endpoints. Implicit caching on providers is still used.
    text = fill(
        p["system"],
        style_31=prompt_section(sg, "3.1"),
        style_33=prompt_section(sg, "3.3"),
        style_54=prompt_section(sg, "5.4"),
        style_55=prompt_section(sg, "5.5"),
        examples=p["examples"],  # verbatim block holding the curly-brace syntax examples
    )
    return {"role": "system", "content": text}


def area_terms_text(rt: Runtime, area: str) -> str:
    return terms_block(rt.style_guide, rt.cfg.get("area_terms", {}).get(area, ["2.1"]))


def first_user_message(rt: Runtime, task: TemplateTask) -> dict:
    spec = non_prose_spec(task.template_id)
    p = rt.prompt("gen")
    text = fill(
        p["user"],
        template_id=task.template_id,
        area=task.area,
        difficulty=task.difficulty,
        answer_unit=spec["answer_unit"],
        unit_hint=spec.get("answer_unit_hint") or "(none)",
        round_decimals=spec["round_decimals"],
        rounding_rule=spec["rounding_sentence"] or "(no rounding sentence: whole number by construction)",
        rounded_up=str(spec["whole_periods_rounded_up"]),
        all_prose_names=", ".join(spec["all_param_names_for_prose"]),
        param_units=json.dumps(spec["param_units"], ensure_ascii=False, sort_keys=True),
        param_labels=json.dumps(spec["param_labels"], ensure_ascii=False, sort_keys=True),
        writer_hints=spec["writer_hints"],
        numeric_param_names=", ".join(spec["numeric_param_names"]),
        constants=json.dumps(spec["constants_for_expressions"], ensure_ascii=False),
        vars_spec=json.dumps(spec["vars_spec"], ensure_ascii=False, indent=1),
        derived_spec=json.dumps(spec["derived_spec"], ensure_ascii=False, indent=1),
        constraints=json.dumps(spec["sample_constraints"], ensure_ascii=False),
        solver_step_names=", ".join(spec["solver_step_names"]) or "(none listed)",
        solver_source=spec["solver_python_source"],
        terms_block=area_terms_text(rt, task.area),
    )
    return {"role": "user", "content": text}


def _issue_lines(issues: list[Issue]) -> str:
    if not issues:
        return "- (none)"
    out = []
    for i in issues:
        where = ""
        if i.fill is not None:
            where += f" fill {i.fill}"
        if i.step_number is not None:
            where += f" step {i.step_number}"
        line = f"- [{i.code}] at{where or ' template'}: {i.explanation}"
        if i.suggestion_en:
            line += f" Suggestion: {i.suggestion_en}"
        out.append(line)
    return "\n".join(out)


def revision_message(rt: Runtime, rr: RevisionRequest, prev_draft: dict | None) -> dict:
    p = rt.prompt("gen")
    ve = "\n".join(f"- [CODE CHECK] {e}" for e in rr.validation_errors) or "- (none)"
    bn = "\n".join(f"- {b}" for b in rr.blind_notes) or "- (none)"
    text = fill(
        p["user_revision"],
        prev_attempt=rr.attempt - 1,
        prev_attempt_next=rr.attempt,
        must_fix=_issue_lines(rr.must_fix),
        validation_errors=ve,
        blind_notes=bn,
        consider=_issue_lines(rr.consider),
    )
    return {"role": "user", "content": text}


def generate(state: dict, rt: Runtime) -> dict:
    task = TemplateTask.model_validate(state["task"])
    rr = RevisionRequest.model_validate(state["revision_request"]) if state.get("revision_request") else None
    attempt = rr.attempt if rr else 1
    if rr and state.get("gen_messages"):
        messages = list(state["gen_messages"]) + [revision_message(rt, rr, state.get("draft"))]
    else:
        messages = [system_message(rt), first_user_message(rt, task)]
        if rr:
            messages.append(revision_message(rt, rr, state.get("draft")))

    meta = ta_llm.CallMeta(
        node="generate", concept_id=task.template_id, attempt=attempt,
        prompt_version=rt.prompt_version("gen"), extra={"template_id": task.template_id},
    )
    draft, err = None, None
    try:
        out = rt.client.structured("writer", messages, StepsDraft, meta)
        out.template_id = task.template_id  # force queue ID, as Track A forces concept_id
        draft = out.model_dump()
        new_messages = messages + [{"role": "assistant", "content": out.model_dump_json()}]
    except ta_llm.OutputValidationError as e:
        err = str(e)
        new_messages = messages

    return {
        "attempt": attempt,
        "draft": draft,
        "writer_error": err,
        "gen_messages": new_messages,
        "steps_yaml": None,
        "validation": None,
        "review_rows": [],
        "revision_request": None,
    }
