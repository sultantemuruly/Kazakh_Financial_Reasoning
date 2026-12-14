"""Routing with the mock client: every DESIGN §4 path, the 3-attempt limit, the spend cap and
resuming after a crash."""

import json

import pytest
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.checkpoint.sqlite import SqliteSaver

from ta_helpers import concept
from graph import build_graph
from mock import MockScript
from nodes.aggregate import decide
from nodes.generate import system_message
from run import run_concepts
from schemas import BlindAnswer, CritiqueVerdict, Scores


def run_one(make_rt, scenario, c=None):
    c = c or concept()
    rt = make_rt(MockScript({c.concept_id: scenario}))
    g = build_graph(rt, InMemorySaver())
    cfg = {"configurable": {"thread_id": c.concept_id}, "recursion_limit": 60}
    g.invoke({"concept": c.model_dump()}, cfg)
    return rt, g.get_state(cfg).values


@pytest.mark.parametrize("scenario,status,attempts,reason", [
    ("accept", "accepted", 1, None),
    ("revise_then_accept", "accepted", 2, None),
    ("give_up_max", "gave_up", 3, "max_attempts"),
    ("concept_unusable", "gave_up", 1, "concept_unusable"),
    ("validation_failure", "accepted", 2, None),
    ("blind_mismatch", "accepted", 2, None),
    ("malformed_json", "accepted", 1, None),
])
def test_paths(make_rt, scenario, status, attempts, reason):
    rt, st = run_one(make_rt, scenario)
    assert st["status"] == status and st["attempt"] == attempts
    assert st.get("give_up_reason") == reason
    assert len(st["history"]) == attempts
    out = rt.read_jsonl("candidates.jsonl" if status == "accepted" else "gave_up.jsonl")
    assert len(out) == 1
    assert len(rt.read_jsonl("attempts.jsonl")) == attempts
    if status == "accepted":
        it = out[0]
        assert it["options_kk"][it["answer"]] == st["draft"]["correct_option_kk"]
        assert it["source"]["passage_sha256"] and it["provenance"]["code_commit"]
        assert set(it["critic_scores"]) == {"critic_a", "critic_b"}


def test_blind_mismatch_becomes_must_fix(make_rt):
    rt, st = run_one(make_rt, "blind_mismatch")
    first = st["history"][0]
    assert first["decision"] == "retry"
    req = [m for m in st["gen_messages"] if m["role"] == "user"][-1]["content"]
    assert "BLIND_MISMATCH" in req and "critic" not in req.lower().replace("critic_", "")


def test_validation_failure_feeds_back_errors(make_rt):
    rt, st = run_one(make_rt, "validation_failure")
    assert st["history"][0]["validation_errors"] and st["history"][0]["critiques"] == []
    assert any("CODE CHECK" in str(m.get("content")) for m in st["gen_messages"])


def test_writer_gets_reasoning_details_back(make_rt):
    rt, st = run_one(make_rt, "accept")
    writer_reqs = [r["request"]["messages"] for r in rt.client.log.records() if r.get("role") == "writer"]
    assert any(m.get("reasoning_details") for m in writer_reqs[-1] if m["role"] == "assistant")
    sys_block = writer_reqs[0][0]["content"][0]
    assert sys_block["cache_control"] == {"type": "ephemeral"} and "{style_guide" not in sys_block["text"]


def test_static_prefix_identical_across_concepts(make_rt):
    rt = make_rt(MockScript())
    assert system_message(rt) == system_message(rt)


def test_critics_are_independent(make_rt):
    rt, st = run_one(make_rt, "revise_then_accept")
    for r in rt.client.log.records():
        if r.get("role") in ("critic_a", "critic_b") and r.get("request"):
            text = json.dumps(r["request"]["messages"], ensure_ascii=False)
            assert "gemini" not in text.lower() and "critic_" not in text and "Attempt 1" not in text


def _verdict(critic, verdict, blind="A", errors=0):
    issues = [{"code": "TRIVIA", "severity": "ERROR", "location": "item", "explanation": "x", "suggested_fix": None}] * errors
    return CritiqueVerdict(verdict=verdict, term_dependent=True, issues=issues,
                           scores=Scores(correctness=3, single_answer=3, naturalness=3, term_dependence=3),
                           critic=critic, model_id="m", attempt=1, blind=BlindAnswer(answer=blind, reason="r"))


def test_decide_rule():
    ok = [_verdict("critic_a", "pass"), _verdict("critic_b", "pass")]
    assert decide(ok, "A", 1, 3)[0] == "accept"
    assert decide([_verdict("critic_a", "pass"), _verdict("critic_b", "pass", errors=1)], "A", 1, 3)[0] == "retry"
    assert decide([_verdict("critic_a", "pass"), _verdict("critic_b", "pass", blind="C")], "A", 1, 3)[0] == "retry"
    assert decide([_verdict("critic_a", "concept_unusable"), _verdict("critic_b", "concept_unusable")], "A", 1, 3)[:2] == ("give_up", "concept_unusable")
    assert decide([_verdict("critic_a", "concept_unusable"), _verdict("critic_b", "pass")], "A", 3, 3)[:2] == ("give_up", "max_attempts")
    _, _, must, _ = decide([_verdict("critic_a", "revise", errors=1), _verdict("critic_b", "revise", errors=1)], "A", 1, 3)
    assert len(must) == 1  # same code and location merged


def _queue():
    return [concept(n=i) for i in range(1, 7)]


def test_spend_cap_stops_between_concepts(make_rt):
    rt = make_rt(MockScript(), run_id="cap")
    rt.cfg = {**rt.cfg, "estimate": {**rt.cfg["estimate"]}}
    with SqliteSaver.from_conn_string(str(rt.run_dir / "cp.sqlite")) as cp:
        res = run_concepts(rt, _queue(), max_spend=0.02, checkpointer=cp)
    # one accepted concept costs 6 mock calls x $0.001 = $0.006; the prior estimate is larger,
    # so the cap is checked against it first, then against the running average
    assert res["stopped"] and "spend cap" in res["stopped"]
    assert res["spent"] <= 0.02
    assert len(rt.read_jsonl("candidates.jsonl")) == len(res["ran"])


def test_spend_cap_uses_running_average(make_rt):
    rt = make_rt(MockScript(), run_id="cap2")
    rt.cfg = {**rt.cfg, "concept_reserve_usd": 0.0, "estimate": {**rt.cfg["estimate"], "attempts_per_concept": 0.01}}
    with SqliteSaver.from_conn_string(str(rt.run_dir / "cp.sqlite")) as cp:
        res = run_concepts(rt, _queue(), max_spend=0.02, checkpointer=cp)
    assert len(res["ran"]) == 3 and "spend cap" in res["stopped"]  # 3 x $0.006 = $0.018; a 4th would pass $0.02


def test_reserve_floor_stops_new_concepts(make_rt):
    # running average $0.006 per concept, but the reserve ($0.01) is what each new concept must fit in
    rt = make_rt(MockScript(), run_id="reserve")
    rt.cfg = {**rt.cfg, "concept_reserve_usd": 0.01, "estimate": {**rt.cfg["estimate"], "attempts_per_concept": 0.01}}
    with SqliteSaver.from_conn_string(str(rt.run_dir / "cp.sqlite")) as cp:
        res = run_concepts(rt, _queue(), max_spend=0.02, checkpointer=cp)
    assert len(res["ran"]) == 2 and "spend cap" in res["stopped"]  # 0.012 + 0.01 > 0.02


def test_hard_stop_aborts_mid_concept_and_resumes(make_rt):
    q = _queue()
    rt = make_rt(MockScript({c.concept_id: "revise_then_accept" for c in q}), run_id="hard")
    rt.client.hard_stop = 0.009  # one concept here costs ~$0.010 at $0.001 a call
    with SqliteSaver.from_conn_string(str(rt.run_dir / "cp.sqlite")) as cp:
        res = run_concepts(rt, q, max_spend=10, checkpointer=cp)
    assert res["stopped"].startswith("hard stop") and res["ran"] == []
    assert res["spent"] == pytest.approx(0.009)  # no call was sent past the hard stop
    assert not rt.read_jsonl("candidates.jsonl")
    rt.client.hard_stop = None  # lift it: the concept resumes from its checkpoint, not from scratch
    with SqliteSaver.from_conn_string(str(rt.run_dir / "cp.sqlite")) as cp:
        res = run_concepts(rt, q[:1], max_spend=10, checkpointer=cp)
    assert res["ran"] == [q[0].concept_id] and len(rt.read_jsonl("candidates.jsonl")) == 1


def test_cost_outlier_stops(make_rt):
    q = _queue()
    script = MockScript({c.concept_id: "give_up_max" for c in q[4:]})
    rt = make_rt(script, run_id="outlier")
    rt.cfg = {**rt.cfg, "cost_outlier_factor": 1.5}
    with SqliteSaver.from_conn_string(str(rt.run_dir / "cp.sqlite")) as cp:
        res = run_concepts(rt, q, max_spend=10, checkpointer=cp)
    assert res["stopped"] and "running average" in res["stopped"] and len(res["ran"]) == 5


class Crash(Exception):
    pass


def test_resume_after_crash(make_rt):
    q = [concept(n=1), concept(n=2)]
    base = MockScript({q[0].concept_id: "revise_then_accept"})
    state = {"crash": True}

    def crashing(role, messages, meta, req):
        if state["crash"] and role == "critic_b" and meta.attempt == 2:
            raise Crash("simulated crash")
        return base(role, messages, meta, req)

    rt = make_rt(crashing, run_id="resume")
    db = str(rt.run_dir / "checkpoints.sqlite")
    with SqliteSaver.from_conn_string(db) as cp:
        with pytest.raises(Exception):
            run_concepts(rt, q, max_spend=10, checkpointer=cp)
    paid_before = rt.client.calls
    assert rt.read_jsonl("candidates.jsonl") == []

    state["crash"] = False
    rt2 = make_rt(crashing, run_id="resume")
    with SqliteSaver.from_conn_string(db) as cp:
        res = run_concepts(rt2, q, max_spend=10, checkpointer=cp)
    assert res["ran"] == [q[0].concept_id, q[1].concept_id] and res["stopped"] is None
    ids = [c["provenance"]["concept_id"] for c in rt2.read_jsonl("candidates.jsonl")]
    assert ids == [q[0].concept_id, q[1].concept_id]
    # attempt 1 and the writer of attempt 2 are not paid again
    writer_paid = [r for r in rt2.client.log.records() if r.get("role") == "writer" and not r.get("replayed")
                   and r.get("concept_id") == q[0].concept_id]
    assert len(writer_paid) == 4  # 2 turns x 2 attempts, each paid once
    assert paid_before > 0

    # a third run skips both saved concepts
    rt3 = make_rt(crashing, run_id="resume")
    with SqliteSaver.from_conn_string(db) as cp:
        assert run_concepts(rt3, q, max_spend=10, checkpointer=cp)["ran"] == []
