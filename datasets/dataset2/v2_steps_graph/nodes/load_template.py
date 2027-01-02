from __future__ import annotations

from ..common import ta_llm
from ..runtime import Runtime, concept_seed
from ..schemas import TemplateTask
from ..specs import forbidden_type_ids


def load_template(state: dict, rt: Runtime) -> dict:
    task = TemplateTask.model_validate(state["task"])
    tid = task.template_id
    # Hard guards: never run a template already in templates_v2_kk.yaml or any forbidden type.
    if tid in rt.existing_v2_ids:
        raise ValueError(f"{tid} is already converted in templates_v2_kk.yaml; refusing to touch it")
    if tid in forbidden_type_ids() or tid not in rt.templates:
        raise ValueError(f"{tid} is held out, a new-test type, or unknown; refusing to run it")
    models = rt.cfg["models"]
    return {
        "template_id": tid,
        "roles": {r: models[r]["id"] for r in ("writer", "critic_a", "critic_b")},
        "seed": concept_seed(rt.cfg["seed"], tid),
        "attempt": 1,
        "started_at": ta_llm.now_iso(),
        "draft": None,
        "writer_error": None,
        "steps_yaml": None,
        "validation": None,
        "left_out_fills": [],
        "review_rows": [],
        "revision_request": None,
        "status": None,
        "give_up_reason": None,
    }
