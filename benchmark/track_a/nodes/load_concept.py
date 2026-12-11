from __future__ import annotations

from llm import now_iso
from runtime import Runtime, concept_seed
from schemas import Concept


def load_concept(state: dict, rt: Runtime) -> dict:
    """Load the concept's passage, assign models, the per-concept seed and attempt 1."""
    concept = Concept.model_validate(state["concept"])
    rt.index.get_passage(concept.passage_id)  # fails early if the passage is missing
    models = rt.cfg["models"]
    return {
        "passage_id": concept.passage_id,
        "roles": {r: models[r]["id"] for r in ("writer", "critic_a", "critic_b")},
        "seed": concept_seed(rt.cfg["seed"], concept.concept_id),
        "attempt": 1,
        "started_at": now_iso(),
        "draft": None,
        "item": None,
        "validation": None,
        "revision_request": None,
        "status": None,
        "give_up_reason": None,
        "gen_messages": [],
    }
