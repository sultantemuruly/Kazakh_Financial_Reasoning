"""The item graph: same topology and routing shape as benchmark/track_a/graph.py."""

from __future__ import annotations

from langgraph.graph import END, START, StateGraph

from .nodes.aggregate import after_aggregate, aggregate
from .nodes.critic import critic_node
from .nodes.generate import generate
from .nodes.load_template import load_template
from .nodes.save import save_accepted, save_gave_up
from .nodes.state import TemplateState
from .nodes.validate import after_validate, validate
from .runtime import Runtime


def build_graph(rt: Runtime, checkpointer=None):
    g = StateGraph(TemplateState)
    g.add_node("load_template", lambda s: load_template(s, rt))
    g.add_node("generate", lambda s: generate(s, rt))
    g.add_node("validate", lambda s: validate(s, rt))
    g.add_node("critic_a", lambda s: critic_node(s, rt, "critic_a"))
    g.add_node("critic_b", lambda s: critic_node(s, rt, "critic_b"))
    g.add_node("aggregate", lambda s: aggregate(s, rt))
    g.add_node("save_accepted", lambda s: save_accepted(s, rt))
    g.add_node("save_gave_up", lambda s: save_gave_up(s, rt))

    g.add_edge(START, "load_template")
    g.add_edge("load_template", "generate")
    g.add_edge("generate", "validate")
    g.add_conditional_edges("validate", after_validate, ["critic_a", "critic_b", "generate", "save_gave_up"])
    g.add_edge(["critic_a", "critic_b"], "aggregate")
    g.add_conditional_edges("aggregate", after_aggregate, ["save_accepted", "generate", "save_gave_up"])
    g.add_edge("save_accepted", END)
    g.add_edge("save_gave_up", END)
    return g.compile(checkpointer=checkpointer)
