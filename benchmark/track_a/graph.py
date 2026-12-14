"""The Stage 2 item graph (DESIGN §1, §4). One graph run per concept; thread_id = concept_id."""

from __future__ import annotations

from langgraph.graph import END, START, StateGraph

from nodes.aggregate import aggregate, after_aggregate
from nodes.critic import critic_node
from nodes.generate import generate
from nodes.load_concept import load_concept
from nodes.save import save_accepted, save_gave_up
from nodes.state import ItemState
from nodes.validate import after_validate, validate
from runtime import Runtime


def build_graph(rt: Runtime, checkpointer=None):
    g = StateGraph(ItemState)
    g.add_node("load_concept", lambda s: load_concept(s, rt))
    g.add_node("generate", lambda s: generate(s, rt))
    g.add_node("validate", lambda s: validate(s, rt))
    g.add_node("critic_a", lambda s: critic_node(s, rt, "critic_a"))
    g.add_node("critic_b", lambda s: critic_node(s, rt, "critic_b"))
    g.add_node("aggregate", lambda s: aggregate(s, rt))
    g.add_node("save_accepted", lambda s: save_accepted(s, rt))
    g.add_node("save_gave_up", lambda s: save_gave_up(s, rt))

    g.add_edge(START, "load_concept")
    g.add_edge("load_concept", "generate")
    g.add_edge("generate", "validate")
    # pass -> both critics in parallel; fail -> generate (attempt < max) or give up
    g.add_conditional_edges("validate", after_validate, ["critic_a", "critic_b", "generate", "save_gave_up"])
    g.add_edge(["critic_a", "critic_b"], "aggregate")  # waits for both
    g.add_conditional_edges("aggregate", after_aggregate, ["save_accepted", "generate", "save_gave_up"])
    g.add_edge("save_accepted", END)
    g.add_edge("save_gave_up", END)
    return g.compile(checkpointer=checkpointer)
