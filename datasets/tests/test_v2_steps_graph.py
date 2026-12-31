"""Offline tests for v2_steps_graph. Zero network calls, zero LLM calls, zero benchmark reads.

Every test that touches runs uses tmp_path. Leak tests use tiny synthetic indexes; Track B items,
v1 solutions and benchmark files are never opened by these tests.
"""

from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest
import yaml
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.checkpoint.sqlite import SqliteSaver

from v2_steps_graph import mock as v2mock
from v2_steps_graph.common import d2_leak, load_config, prompt_parts, with_critic_b_choice
from v2_steps_graph.graph import build_graph
from v2_steps_graph.merge import prepare_merged_text
from v2_steps_graph.nodes.generate import first_user_message, revision_message, system_message
from v2_steps_graph.nodes.critic import blind_messages, review_messages
from v2_steps_graph.run import expected_template_cost, main, run_queue
from v2_steps_graph.runtime import build_runtime
from v2_steps_graph.schemas import (
    BlindBatch, ReviewOutput, RevisionRequest, StepsDraft, strict_schema, to_yaml_steps,
)
from v2_steps_graph.specs import (
    PILOT_IDS, TEMPLATES_V2, build_queue, existing_v2_ids, forbidden_type_ids,
    non_prose_spec, remaining_template_ids,
)
from v2_steps_graph.validation import validate_steps


def toy_leak_index(extra_docs: list[tuple[str, str, str]] | None = None):
    docs = [
        ("doc1", "tpl1", "Теңгені банкке салып қою арқылы сыйақы табудың ең оңай жолы"),
        ("doc2", "tpl2", "Нарықтағы бағам өзгерген сайын инвестордың табысы да жоғарылайды"),
    ] + (extra_docs or [])
    return d2_leak().TrackBIndex(docs)


def make_cfg(**overrides) -> dict:
    cfg = load_config()
    cfg["leak_check"]["against_track_b"] = False
    cfg["max_attempts"] = 3
    cfg["max_spend_usd"] = 5.0
    cfg["cost_outlier_factor"] = 50
    cfg.update(overrides)
    return cfg


def base48_text() -> str:
    """Pre-merge 48-entry YAML text (first 48 production entries are the original 48, byte-append verified)."""
    class IndentedDumper(yaml.SafeDumper):
        def increase_indent(self, flow=False, indentless=False):
            return super().increase_indent(flow, False)

    data = yaml.safe_load(TEMPLATES_V2.read_text(encoding="utf-8"))
    entries = data["templates"][:48]
    assert len(entries) == 48
    return yaml.dump({"templates": entries}, Dumper=IndentedDumper, sort_keys=False, allow_unicode=True, width=120)


def base48_path(tmp_path: Path) -> Path:
    p = tmp_path / "templates_v2_base48.yaml"
    if not p.exists():
        p.write_text(base48_text(), encoding="utf-8")
    return p


def make_rt(tmp_path: Path, scenario: str = "accept", run_id: str | None = None, **kw):
    cfg = kw.pop("cfg", None) or make_cfg()
    rid = run_id or f"test-{scenario}-{abs(hash(str(tmp_path))) % 100000}"
    ms = kw.pop("mock_script", None) or v2mock.MockScript(default=scenario)
    rd = kw.pop("run_dir_path", tmp_path / rid)
    kw.setdefault("v2_path", base48_path(tmp_path))
    return build_runtime(cfg, rid, mock_script=ms, run_dir_path=rd, **kw)


def run_one(tmp_path, scenario, tid="quick_ratio"):
    from langgraph.checkpoint.sqlite import SqliteSaver as SS

    rt = make_rt(tmp_path, scenario)
    g = build_graph(rt, InMemorySaver())
    cfg = {"configurable": {"thread_id": tid}, "recursion_limit": 60}
    task = next(t for t in build_queue(v2_path=base48_path(tmp_path), only=[tid]) if t.template_id == tid)
    g.invoke({"task": task.model_dump()}, cfg)
    st = g.get_state(cfg).values
    return rt, st


def steps_obj(tid: str) -> list:
    return to_yaml_steps([s for s in v2mock.KNOWN_STEPS[tid]])


def accepted_fixture(tid: str, mock_flag: bool = False) -> dict:
    steps = steps_obj(tid) if tid in v2mock.KNOWN_STEPS else ["Тест: [[r|1+1]]"]
    return {
        "id": tid, "template_id": tid, "steps": steps,
        "solver": None,
        "provenance": {
            "run_id": "unit-fixture", "template_id": tid,
            "models": {"writer": "qwen/test", "critic_a": "deepseek/test", "critic_b": "mistralai/test"},
            "prompt_versions": {"gen": "steps_gen_v1", "critic_blind": "steps_critic_blind_v1",
                                "critic_review": "steps_critic_review_v1"},
            "attempts": 1, "code_commit": "testcommit", "started_at": "2026-12-31T00:00:00+00:00",
            "finished_at": "2026-12-31T00:01:00+00:00", "max_jaccard_track_b": 0.1,
            "critic_scores": {}, "mock": mock_flag,
        },
    }


# ---------------------------------------------------------------- queue and provenance hygiene


def test_queue_is_exactly_29_remaining_and_disjoint_from_existing(tmp_path):
    bp = base48_path(tmp_path)
    rem = remaining_template_ids(bp)
    ex = existing_v2_ids(bp)
    assert len(ex) == 48
    assert len(rem) == 29
    assert not (set(rem) & set(ex))
    assert not (set(rem) & set(forbidden_type_ids()))
    assert set(PILOT_IDS) <= set(rem) and len(PILOT_IDS) == 6
    # Production templates_v2_kk.yaml is now fully converted: 77 trainable, 0 remaining, none forbidden.
    prod_ex = existing_v2_ids()
    prod_rem = remaining_template_ids()
    assert len(prod_ex) == 77 and len(set(prod_ex)) == 77
    assert prod_rem == []
    assert not (set(prod_ex) & set(forbidden_type_ids()))


def test_build_queue_refuses_existing_held_out_and_unknown():
    ex = existing_v2_ids()
    with pytest.raises(ValueError):
        build_queue(only=[ex[0]])
    with pytest.raises(ValueError):
        build_queue(only=[sorted(forbidden_type_ids())[0]])
    with pytest.raises(ValueError):
        build_queue(only=["no_such_template"])


def test_specs_never_contain_v1_prose_fields():
    from v2_steps_graph.specs import load_v1_templates

    for tpl in load_v1_templates():
        if tpl["id"] in forbidden_type_ids():
            continue
        spec = non_prose_spec(tpl["id"])
        for forbidden_key in ("wordings", "given", "steps", "solution"):
            assert forbidden_key not in spec
        blob = json.dumps(spec, ensure_ascii=False)
        for w in tpl["wordings"]:
            phrase = " ".join(w.split()[:10])
            assert phrase not in blob


# ---------------------------------------------------------------- schemas and prompts


def test_strict_json_schemas_have_no_refs_or_defaults():
    for cls in (StepsDraft, BlindBatch, ReviewOutput):
        s = strict_schema(cls)
        blob = json.dumps(s)
        assert "$ref" not in blob
        assert '"default"' not in blob
        assert s["additionalProperties"] is False


def test_prompt_field_sets_are_exact_and_messages_build():
    expected = {
        ("steps_gen_v1", "system"): {"style_31", "style_33", "style_54", "style_55", "examples"},
        ("steps_gen_v1", "user"): {
            "template_id", "area", "difficulty", "answer_unit", "unit_hint", "round_decimals",
            "rounding_rule", "rounded_up", "all_prose_names", "numeric_param_names", "constants",
            "vars_spec", "derived_spec", "constraints", "solver_step_names", "solver_source", "terms_block",
        },
        ("steps_gen_v1", "user_revision"): {
            "prev_attempt", "prev_attempt_next", "must_fix", "validation_errors", "blind_notes", "consider",
        },
        ("steps_critic_blind_v1", "system"): set(),
        ("steps_critic_blind_v1", "user"): {"n_items", "items"},
        ("steps_critic_review_v1", "system"): {"style_31", "style_54", "style_55"},
        ("steps_critic_review_v1", "user"): {
            "template_id", "difficulty", "answer_unit", "step_template_json", "items",
            "blind_answers", "terms_block",
        },
        ("steps_gen_v2", "system"): {"style_31", "style_33", "style_54", "style_55", "examples"},
        ("steps_gen_v2", "user"): {
            "template_id", "area", "difficulty", "answer_unit", "unit_hint", "round_decimals",
            "rounding_rule", "rounded_up", "param_units", "all_prose_names", "numeric_param_names",
            "constants", "vars_spec", "derived_spec", "constraints", "solver_step_names", "solver_source",
            "terms_block",
        },
        ("steps_gen_v2", "user_revision"): {
            "prev_attempt", "prev_attempt_next", "must_fix", "validation_errors", "blind_notes", "consider",
        },
        ("steps_critic_review_v2", "system"): {"style_31", "style_54", "style_55"},
        ("steps_critic_review_v2", "user"): {
            "template_id", "difficulty", "answer_unit", "step_template_json", "items",
            "blind_answers", "terms_block",
        },
        ("steps_gen_v3", "system"): {"style_31", "style_33", "style_54", "style_55", "examples"},
        ("steps_gen_v3", "user"): {
            "template_id", "area", "difficulty", "answer_unit", "unit_hint", "round_decimals",
            "rounding_rule", "rounded_up", "param_units", "param_labels", "all_prose_names",
            "numeric_param_names", "constants", "vars_spec", "derived_spec", "constraints",
            "solver_step_names", "solver_source", "terms_block",
        },
        ("steps_gen_v3", "user_revision"): {
            "prev_attempt", "prev_attempt_next", "must_fix", "validation_errors", "blind_notes", "consider",
        },
        ("steps_gen_v4", "system"): {"style_31", "style_33", "style_54", "style_55", "examples"},
        ("steps_gen_v4", "user"): {
            "template_id", "area", "difficulty", "answer_unit", "unit_hint", "round_decimals",
            "rounding_rule", "rounded_up", "param_units", "param_labels", "writer_hints", "all_prose_names",
            "numeric_param_names", "constants", "vars_spec", "derived_spec", "constraints",
            "solver_step_names", "solver_source", "terms_block",
        },
        ("steps_gen_v4", "user_revision"): {
            "prev_attempt", "prev_attempt_next", "must_fix", "validation_errors", "blind_notes", "consider",
        },
        ("steps_critic_review_v3", "system"): {"style_31", "style_54", "style_55"},
        ("steps_critic_review_v3", "user"): {
            "template_id", "difficulty", "answer_unit", "step_template_json", "items",
            "blind_answers", "terms_block",
        },
        ("steps_critic_review_v4", "system"): {"style_31", "style_54", "style_55"},
        ("steps_critic_review_v4", "user"): {
            "template_id", "difficulty", "answer_unit", "step_template_json", "items",
            "blind_answers", "terms_block",
        },
        ("steps_critic_review_v5", "system"): {"style_31", "style_54", "style_55"},
        ("steps_critic_review_v5", "user"): {
            "template_id", "difficulty", "answer_unit", "step_template_json", "items",
            "blind_answers", "terms_block",
        },
        ("steps_critic_review_v6", "system"): {"style_31", "style_54", "style_55"},
        ("steps_critic_review_v6", "user"): {
            "template_id", "difficulty", "answer_unit", "step_template_json", "items",
            "blind_answers", "terms_block",
        },
    }
    from prompts import fields as prompt_fields, load_prompt
    from v2_steps_graph.common import dpath

    prompts_dir = str(dpath(make_cfg(), "prompts"))
    cache: dict[str, dict] = {}
    for (ver, part), want in expected.items():
        parts = cache.setdefault(ver, load_prompt(prompts_dir, ver))
        assert prompt_fields(parts[part]) == want, (ver, part)


def test_message_builders_and_static_system_prefix(tmp_path):
    rt = make_rt(tmp_path)
    q_task = next(t for t in build_queue(v2_path=base48_path(tmp_path), only=["quick_ratio"]))
    i_task = next(t for t in build_queue(v2_path=base48_path(tmp_path), only=["irr_flows"]))
    s1, s2 = system_message(rt), system_message(rt)
    assert s1 == s2
    assert isinstance(s1["content"], str)
    assert "{ratio}" in s1["content"]  # examples block inserted verbatim
    u_q = first_user_message(rt, q_task)
    u_i = first_user_message(rt, i_task)
    assert "quick_ratio" in u_q["content"] and "irr_flows" in u_i["content"]
    from v2_steps_graph.specs import load_v1_templates
    q_tpl = next(t for t in load_v1_templates() if t["id"] == "quick_ratio")
    phrase = " ".join(q_tpl["wordings"][0].split()[:10])
    assert phrase not in u_q["content"]  # non-prose spec only (no v1 wording text)

    rr = RevisionRequest(attempt=2, validation_errors=["CODE FAIL sample"])
    rm = revision_message(rt, rr, None)
    assert "[CODE CHECK] CODE FAIL sample" in rm["content"]

    rows = [
        {"fill": 0, "question": "Q1?", "solution": "1-қадам. ...", "answer": 1.5, "answer_text": "1,5", "tolerance": 0.05},
        {"fill": 3, "question": "Q2?", "solution": "1-қадам. ...", "answer": 2.5, "answer_text": "2,5", "tolerance": 0.05},
    ]
    bm = blind_messages(rt, rows)
    assert "Item 1:" in bm[1]["content"] and "Item 2:" in bm[1]["content"]
    blind = BlindBatch.model_validate({"answers": [
        {"item_number": 1, "answer": 1.5, "method_en": "a/b"},
        {"item_number": 2, "answer": 2.5, "method_en": "c/d"},
    ]})
    state = {"task": q_task.model_dump(), "template_id": "quick_ratio", "steps_yaml": steps_obj("quick_ratio"), "review_rows": rows}
    rvm = review_messages(rt, state, blind)
    assert "Python answer: 1,5" in rvm[1]["content"]


# ---------------------------------------------------------------- validation


@pytest.mark.parametrize("tid", sorted(v2mock.KNOWN_STEPS))
def test_known_mock_steps_pass_all_30_fills(tid):
    from v2_steps_graph.specs import load_v1_templates

    tpl = next(t for t in load_v1_templates() if t["id"] == tid)
    res = validate_steps(tpl, steps_obj(tid), leak_index=toy_leak_index(), check_leak=True)
    assert res["errors"] == []
    assert len(res["rows"]) == 30


def test_validation_catches_code_and_prose_errors():
    from v2_steps_graph.specs import load_v1_templates

    tpl = next(t for t in load_v1_templates() if t["id"] == "quick_ratio")

    bad_two_easy = [
        "Бірінші әрекет: [[qa|{ca}-{inv}]] теңге.",
        "Екінші әрекет: [[qr|{qa}/{cl}]]",
    ]
    assert validate_steps(tpl, bad_two_easy, check_leak=False)["errors"]

    assert any("one calculation per step" in e or "slots" in e for e in validate_steps(
        tpl, ["А = [[a|{ca}/{cl}]] және B = [[b|{inv}/{cl}]]"], check_leak=False
    )["errors"])

    dup = ["[[x|{ca}/{cl}]]", "[[x|{inv}/{cl}]]"]
    assert any("repeated" in e for e in validate_steps(tpl, dup, check_leak=False)["errors"])

    unsourced = validate_steps(tpl, ["[[qr|({ca}-{inv})/{cl}*999/999]]"], check_leak=False)["errors"]
    assert any("unsourced number" in e and "999" in e for e in unsourced)

    prose_ref = validate_steps(tpl, ["Нәтиже = [[qr|({ca}-{inv})/{cl}]] және қайта {qr}"], check_leak=False)["errors"]
    assert any("prose placeholder" in e and "qr" in e for e in prose_ref)

    for when, fragment in (
        ("__import__('os')", "only plain calls"),
        ("unknown_xyz > 1", "unknown name"),
        ("ans > 999999", "never true"),
        ("ans > -1", "true on all 30 fills"),
    ):
        st = [{"text": "Тез өтімділік = [[qr|({ca}-{inv})/{cl}]]", "when": when}]
        errs = validate_steps(tpl, st, check_leak=False)["errors"]
        assert any(fragment in e for e in errs), (when, errs)

    style_err = validate_steps(tpl, ["Ставка көрсеткіші = [[qr|({ca}-{inv})/{cl}]]"], check_leak=False)["errors"]
    assert any("style.py" in e for e in style_err)


def test_irr_argument_commas_need_space_and_decimal_point():
    from v2_steps_graph.specs import load_v1_templates

    tpl = next(t for t in load_v1_templates() if t["id"] == "irr_flows")
    good = validate_steps(tpl, steps_obj("irr_flows"), check_leak=False)
    assert good["errors"] == []
    bad = validate_steps(tpl, ["Мөлшерлеме = [[r|irr(-{inv},{cf1},{cf2},{cf3})]]%."], check_leak=False)
    assert any("comma" in e for e in bad["errors"])


def test_leak_flag_never_quotes_benchmark_text():
    from v2_steps_graph.specs import load_v1_templates

    tpl = next(t for t in load_v1_templates() if t["id"] == "quick_ratio")
    s = steps_obj("quick_ratio")
    clean_res = validate_steps(tpl, s, check_leak=False)
    sol_text = clean_res["rows"][0]["solution"]
    marker = "БіртүрліТерісСәйкесБолмайтынСөзТізбегі"
    fake_doc = sol_text[: -len("%.")] + f" {marker} екінші үшінші төртінші бесінші алтыншы жетінші сегізінші."
    # Use an index built directly from a complete candidate solution plus a unique phrase.
    idx = toy_leak_index(extra_docs=[("B-SECRET", "secret_tpl", sol_text)])
    res = validate_steps(tpl, s, leak_index=idx, check_leak=True)
    assert any("Track B leak check flagged" in e for e in res["errors"])
    assert all(marker not in e for e in res["errors"])


# ---------------------------------------------------------------- graph routing with mock


@pytest.mark.parametrize("scenario,status,attempts,reason", [
    ("accept", "accepted", 1, None),
    ("revise_then_accept", "accepted", 2, None),
    ("give_up_max", "gave_up", 3, "max_attempts"),
    ("template_unusable", "gave_up", 1, "template_unusable"),
    ("validation_failure", "accepted", 2, None),
    ("blind_mismatch", "accepted", 1, None),
    ("malformed_json", "accepted", 1, None),
])
def test_graph_paths(tmp_path, scenario, status, attempts, reason):
    rt, st = run_one(tmp_path, scenario)
    assert st["status"] == status and st["attempt"] == attempts, st.get("validation")
    assert st.get("give_up_reason") == reason
    assert len(st["history"]) == attempts

    acc = rt.read_jsonl("accepted_steps.jsonl")
    gu = rt.read_jsonl("gave_up.jsonl")
    att = rt.read_jsonl("attempts.jsonl")
    assert len(acc) + len(gu) == 1
    assert len(att) == attempts
    if status == "accepted":
        assert acc[0]["template_id"] == "quick_ratio"
        expected_text = (
            "Тез өтімділік коэффициенті: тез өтімді активтерді ағымдағы міндеттемелерге бөлу = [[qr|({ca}-{inv})/{cl}]]."
            if scenario in ("revise_then_accept", "validation_failure") else steps_obj("quick_ratio")[0]
        )
        assert acc[0]["steps"] == [expected_text]
        assert acc[0]["provenance"]["mock"] is True
        assert set(acc[0]["provenance"]["critic_scores"]) == {"critic_a", "critic_b"}

    paid_critic_calls_att1 = [
        r for r in rt.client.log.records()
        if r.get("role") in ("critic_a", "critic_b") and r.get("request") and r.get("attempt") == 1
    ]
    if scenario == "validation_failure":
        assert paid_critic_calls_att1 == [], "critics must not be called when code checks fail"
        assert st["history"][0]["critiques"] == []
    if scenario == "malformed_json":
        assert any(r.get("parse_error") for r in rt.client.log.records()), "invalid JSON retry must be logged"


def test_revision_feedback_hides_critic_identity_and_model(tmp_path):
    rt, st = run_one(tmp_path, "revise_then_accept")
    user_msgs = [m["content"] for m in st["gen_messages"] if m["role"] == "user"]
    last_rev = user_msgs[-1]
    assert "WRONG_METHOD" in last_rev
    assert "critic_a" not in last_rev.lower() and "critic_b" not in last_rev.lower()
    assert "deepseek" not in last_rev.lower() and "mistral" not in last_rev.lower() and "qwen" not in last_rev.lower()


def test_blind_mismatch_recorded_for_review_and_review_prompt_notes_it(tmp_path):
    # Fixed questions mean a blind solve prompt is identical across attempts: a blind mismatch
    # must not loop blindly. It is recorded for my review and flagged inside the review prompt.
    rt, st = run_one(tmp_path, "blind_mismatch")
    assert st["status"] == "accepted"
    acc = rt.read_jsonl("accepted_steps.jsonl")[0]
    assert acc["blind_mismatches"] == {"critic_b": [1]}
    review_reqs = [
        r["request"]["messages"][1]["content"] for r in rt.client.log.records()
        if r.get("role") == "critic_b" and r.get("node") == "critic_b_review" and r.get("request")
    ]
    assert review_reqs and any("differs from Python" in c for c in review_reqs)


def test_load_template_refuses_protected_ids(tmp_path):
    rt = make_rt(tmp_path)
    ex = existing_v2_ids()[0]
    from v2_steps_graph.nodes.load_template import load_template

    with pytest.raises(ValueError, match="already converted"):
        load_template({"task": {"template_id": ex, "area": "loans", "difficulty": "medium", "unit": "%", "round": 2}}, rt)


# ---------------------------------------------------------------- checkpointing, spend caps, resume


def test_crash_resume_with_sqlite_and_replay_cache(tmp_path, monkeypatch):
    rd = tmp_path / "crashrun"
    rt = make_rt(tmp_path, "accept", run_id="crash", run_dir_path=rd)
    task = build_queue(v2_path=base48_path(tmp_path), only=["quick_ratio"])[0]

    orig_structured = rt.client.structured
    state = {"failed": False}

    def flaky(role, messages, model_cls, meta, name=None):
        if role == "critic_b" and meta.node.endswith("_review") and not state["failed"]:
            state["failed"] = True
            raise RuntimeError("simulated crash before critic_b review")
        return orig_structured(role, messages, model_cls, meta, name)

    monkeypatch.setattr(rt.client, "structured", flaky)
    cfg = {"configurable": {"thread_id": "quick_ratio"}, "recursion_limit": 60}
    with SqliteSaver.from_conn_string(str(rd / "checkpoints.sqlite")) as cp:
        g = build_graph(rt, cp)
        with pytest.raises(RuntimeError, match="simulated crash"):
            g.invoke({"task": task.model_dump()}, cfg)
        writer_calls_before = len([r for r in rt.client.log.records() if r.get("role") == "writer"])
        # Resume with same SQLite checkpoint and same CallLog (replay cache on disk).
        g2 = build_graph(rt, cp)
        assert g2.get_state(cfg).next  # interrupted graph has pending nodes
        g2.invoke(None, cfg)

    writer_calls_after = [r for r in rt.client.log.records() if r.get("role") == "writer"]
    assert len(writer_calls_after) == writer_calls_before  # writer node did not rerun
    assert len(rt.read_jsonl("accepted_steps.jsonl")) == 1
    assert rt.client.log.spend() > 0  # only paid once for non-replayed calls


def test_run_queue_idempotent_and_spend_cap(tmp_path):
    rt = make_rt(tmp_path, "accept", run_id="idem")
    q = build_queue(v2_path=base48_path(tmp_path), only=["quick_ratio", "irr_flows"])
    with SqliteSaver.from_conn_string(str(rt.run_dir / "checkpoints.sqlite")) as cp:
        s1 = run_queue(rt, q, 5.0, cp)
        s2 = run_queue(rt, q, 5.0, cp)
    assert s1["accepted_total"] == 2 and s2["ran_this_session"] == []
    assert len(rt.read_jsonl("accepted_steps.jsonl")) == 2

    rt2 = make_rt(tmp_path, "accept", run_id="cap0")
    with SqliteSaver.from_conn_string(str(rt2.run_dir / "checkpoints.sqlite")) as cp:
        s = run_queue(rt2, q, 0.0, cp)  # cap 0 cannot start even one template (reserve > 0)
    assert s["ran_this_session"] == [] and "spend cap" in s["stopped"]


def test_hard_stop_mid_template_aborts_safely(tmp_path):
    rt = make_rt(tmp_path, "accept", run_id="hard", hard_stop=0.0025)
    q = build_queue(v2_path=base48_path(tmp_path), only=["quick_ratio"])
    with SqliteSaver.from_conn_string(str(rt.run_dir / "checkpoints.sqlite")) as cp:
        s = run_queue(rt, q, 0.05, cp)  # high per-run cap, tiny hard_stop
    assert s["accepted_total"] == 0
    assert s["stopped"] and "hard stop" in s["stopped"]
    assert rt.client.log.spend() < 0.01
    assert rt.read_jsonl("accepted_steps.jsonl") == []


def test_cli_script_dry_run_works_despite_track_a_schemas_name(tmp_path):
    """Documented CLI `python dataset2/v2_steps_graph/run.py ... --dry-run` must not import local schemas.py."""
    import subprocess
    import sys

    from v2_steps_graph.common import DATASETS

    proc = subprocess.run(
        [sys.executable, "dataset2/v2_steps_graph/run.py", "--run", "cli-dry-test", "--pilot", "--dry-run",
         "--v2-path", str(base48_path(tmp_path))],
        cwd=DATASETS, capture_output=True, text=True, timeout=60,
    )
    assert proc.returncode == 0, proc.stderr
    assert "queue: 6 template(s)" in proc.stdout


def test_dry_run_makes_no_network_calls(tmp_path, capsys):
    def forbidden_credits():
        raise AssertionError("dry-run must never query OpenRouter credits")

    rc = main(["--run", "dry-est", "--pilot", "--dry-run", "--v2-path", str(base48_path(tmp_path))],
              run_dir_path=str(tmp_path / "dry"), credits_fn=forbidden_credits)
    out = capsys.readouterr().out
    assert rc == 0 and "queue: 6 template(s)" in out and "estimated cost" in out
    assert not (tmp_path / "dry").exists()


def test_paid_run_refuses_low_balance_before_building_client(tmp_path, monkeypatch):
    def low_credits():
        return 0.50

    def no_client(*a, **k):
        raise AssertionError("must not build an OpenRouter client when balance is below floor")

    monkeypatch.setattr("v2_steps_graph.run.build_runtime", no_client)
    rc = main(["--run", "lowbal", "--pilot", "--min-balance", "0.75", "--v2-path", str(base48_path(tmp_path))],
              run_dir_path=str(tmp_path / "lowbal"), credits_fn=low_credits)
    assert rc == 2


# ---------------------------------------------------------------- config and merge safety


def test_config_models_are_allowlisted_and_pinned():
    cfg = load_config()
    assert cfg["hard_stop_margin_usd"] <= 0.05
    assert cfg["min_balance_usd"] >= 0.5
    for role in ("writer", "critic_a", "critic_b"):
        m = cfg["models"][role]
        assert m["license"] in ("apache-2.0", "mit")
        assert not m["id"].startswith(("anthropic/", "google/", "openai/"))
        p = m["extra_body"]["provider"]
        assert p["require_parameters"] is True and p["allow_fallbacks"] is False and p["data_collection"] == "deny"
    r1_cfg = with_critic_b_choice(cfg, "r1")
    assert r1_cfg["models"]["critic_b"]["id"] == "deepseek/deepseek-r1-0528"
    assert r1_cfg["models"]["writer"]["id"] == cfg["models"]["writer"]["id"]
    assert expected_template_cost(r1_cfg) > 0
    assert copy.deepcopy(cfg)["models"]["critic_b"]["id"] == "mistralai/mistral-large-2512"


def test_merge_appends_only_and_preserves_original_bytes(tmp_path):
    base_text = base48_text()
    before_ids = existing_v2_ids(base48_path(tmp_path))
    records = [accepted_fixture("quick_ratio"), accepted_fixture("bank_capital_adequacy")]
    decisions = {"quick_ratio": "accept", "bank_capital_adequacy": "accept"}
    merged, summary = prepare_merged_text(base_text, records, decisions, require_review=True)
    assert merged.startswith(base_text)
    assert summary["existing_count"] == 48 and summary["added_count"] == 2 and summary["total_count"] == 50
    parsed = yaml.safe_load(merged)["templates"]
    assert [t["id"] for t in parsed[:48]] == before_ids
    assert set(t["id"] for t in parsed[48:]) == {"quick_ratio", "bank_capital_adequacy"}

    # Original 48 render to identical rows from merged YAML.
    merged_path = tmp_path / "merged.yaml"
    merged_path.write_text(merged, encoding="utf-8")
    from v2_steps_graph.common import v2gen, v1

    before_steps = v2gen.load_steps(base48_path(tmp_path))
    after_steps = v2gen.load_steps(merged_path)
    v1_t = {t["id"]: t for t in v1.load_templates()}
    existing = before_ids
    before_rows = [v2gen.convert(r, v1_t[tid], before_steps[tid]) for tid in existing for r in v1.generate_template(v1_t[tid]) if (tid, r["fill"]) not in v2gen.LEFT_OUT]
    after_rows = [v2gen.convert(r, v1_t[tid], after_steps[tid]) for tid in existing for r in v1.generate_template(v1_t[tid]) if (tid, r["fill"]) not in v2gen.LEFT_OUT]
    assert before_rows == after_rows


def test_merge_rejects_overlap_mock_unreviewed_and_held_out():
    base_text = base48_text()
    # Overlap with existing 48
    overlap = accepted_fixture("annuity_monthly_payment")
    with pytest.raises(ValueError, match="already-converted"):
        prepare_merged_text(base_text, [overlap], {"annuity_monthly_payment": "accept"})
    # Mock provenance
    with pytest.raises(ValueError, match="mock-generated"):
        prepare_merged_text(base_text, [accepted_fixture("quick_ratio", mock_flag=True)], {"quick_ratio": "accept"})
    # Missing review accept
    with pytest.raises(ValueError, match="review decision"):
        prepare_merged_text(base_text, [accepted_fixture("quick_ratio")], {}, require_review=True)
    # Held-out type
    with pytest.raises(ValueError):
        prepare_merged_text(base_text, [accepted_fixture("wacc")], {"wacc": "accept"})
