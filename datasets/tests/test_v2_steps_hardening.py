"""Offline tests for v2_steps_graph hardening: forbidden markers and rounding-tie handling.

Never touches eval/calc_test/, benchmark files, or network; runs entirely on in-memory v1/v2 rows.
"""

from __future__ import annotations

import json

import pytest

import test_v2_types as tvt
from v2_steps_graph.common import v1, v2gen
from v2_steps_graph.specs import build_queue, load_v1_templates
from v2_steps_graph.validation import (
    MAX_TIE_CANDIDATES,
    classify_rounding_tie,
    forbidden_type_hits,
    validate_steps,
)


def _tpl(tid: str) -> dict:
    return next(t for t in load_v1_templates() if t["id"] == tid)


# ---------------------------------------------------------------- forbidden-type markers


def test_forbidden_type_hits_matches_test_v2_types_exactly():
    rows = v2gen.generate()  # all currently converted v2 rows (in memory only)
    assert rows
    for r in rows[:120]:
        assert forbidden_type_hits(r) == tvt.forbidden_in(r)
        assert forbidden_type_hits(r) == set()


@pytest.mark.parametrize(
    "field,text,expected_id",
    [
        ("question", "Облигацияның дюрациясы неге тең?", "bond_price_change_duration"),
        ("solution", "Портфельдегі активтер арасындағы корреляция жоғары.", "two_asset_portfolio_risk"),
        ("solution", "Активті құнсыздандыру шығынын есептейміз.", "impairment_loss"),
        ("solution", "Алкогольге акциз салығын есептейміз.", "alcohol_excise"),
        ("question", "Стандартты ауытқу шамасын табыңыз.", "two_asset_portfolio_risk"),
        ("question", "WACC мәнін анықтаңыз.", "wacc"),
        ("solution", "Дефолт ықтималдығы бойынша шығын.", "expected_credit_loss"),
    ],
)
def test_forbidden_type_hits_planted_text(field, text, expected_id):
    row = {"template_id": "pair_x", "solver": "bank_roa", "question": "", "solution": ""}
    row[field] = text
    assert forbidden_type_hits(row) == tvt.forbidden_in(row)
    assert expected_id in forbidden_type_hits(row)


def test_forbidden_type_hits_by_solver_and_template_name():
    assert forbidden_type_hits({"template_id": "x", "solver": "wacc", "question": "", "solution": ""}) == {"wacc"}
    assert forbidden_type_hits({"template_id": "fx_round_trip_loss", "solver": "x", "question": "", "solution": ""}) == {
        "fx_round_trip_loss"
    }


@pytest.mark.parametrize(
    "phrase,ftid,marker_word",
    [
        ("Дюрация бойынша өзгерісті есептейміз", "bond_price_change_duration", "Дюрация"),
        ("Корреляцияны ескереміз", "two_asset_portfolio_risk", "Корреляция"),
        ("Құнсыздануды шегереміз", "impairment_loss", "Құнсыздануды"),
    ],
)
def test_validate_steps_blocks_forbidden_markers_without_quoting_them(phrase, ftid, marker_word):
    # Also include unsourced free number? No: use existing proven number-free prose around valid slot.
    steps = [f"{phrase}: тез өтімділік = [[qr|({{ca}}-{{inv}})/{{cl}}]]."]
    res = validate_steps(_tpl("quick_ratio"), steps, check_leak=False)
    assert res["errors"], res
    assert any(ftid in e for e in res["errors"])
    assert all(marker_word.lower() not in e.lower() for e in res["errors"]), res["errors"]


# ---------------------------------------------------------------- rounding-tie handling


@pytest.fixture
def pv_tpl_and_steps():
    steps_map = v2gen.load_steps()
    return _tpl("present_value_goal"), steps_map["present_value_goal"]


def test_listed_left_out_rows_are_verified_and_skipped(pv_tpl_and_steps):
    tpl, steps = pv_tpl_and_steps
    res = validate_steps(tpl, steps, check_leak=False)
    assert res["errors"] == []
    assert res["left_out_fills"] == [27]
    assert res["tie_candidates"] == []
    assert len(res["rows"]) == 29
    assert all(r["fill"] != 27 for r in res["rows"])


def test_new_genuine_tie_is_classified_and_recorded(monkeypatch, pv_tpl_and_steps):
    tpl, steps = pv_tpl_and_steps
    monkeypatch.setattr(v2gen, "LEFT_OUT", set(v2gen.LEFT_OUT) - {("present_value_goal", 27)})

    res = validate_steps(tpl, steps, check_leak=False)
    assert res["errors"] == []
    assert res["left_out_fills"] == [27]
    assert len(res["tie_candidates"]) == 1
    tie = res["tie_candidates"][0]
    assert tie["fill"] == 27 and tie["split"] == "train"
    assert abs(tie["last"] - tie["raw"]) <= 1e-7 * max(1.0, abs(tie["raw"]))
    assert abs(tie["rounded"] - tie["answer"]) <= 1.0
    assert len(res["rows"]) == 29

    # Passing accumulated candidates forward on a retry skips the confirmed row cleanly.
    res2 = validate_steps(tpl, steps, check_leak=False, allow_left_out={27})
    assert res2["errors"] == []
    assert res2["left_out_fills"] == [27]
    assert res2["tie_candidates"] == []
    assert len(res2["rows"]) == 29


def test_allow_left_out_row_that_now_passes_is_not_excluded(pv_tpl_and_steps):
    tpl, steps = pv_tpl_and_steps
    # Fill 0 of present_value_goal converts normally: even if listed in allow_left_out, it stays in rows.
    res = validate_steps(tpl, steps, check_leak=False, allow_left_out={0})
    assert res["errors"] == []
    assert 0 not in res["left_out_fills"]
    assert any(r["fill"] == 0 for r in res["rows"])
    assert len(res["rows"]) == 29  # only genuine LEFT_OUT fill 27 excluded


def test_classify_rounding_tie_rejects_dev_split_and_large_mismatch(pv_tpl_and_steps):
    tpl, steps = pv_tpl_and_steps
    row27 = next(r for r in v1.generate_template(tpl) if r["fill"] == 27)
    exc = ValueError(f"fill {row27['fill']}: last result 6092772.5 does not round to 6092772.0")
    assert classify_rounding_tie(row27, tpl, steps, exc) is not None
    assert classify_rounding_tie({**row27, "split": "dev"}, tpl, steps, exc) is None
    assert classify_rounding_tie(row27, tpl, steps, ValueError("plain expression error")) is None

    # Wrong formula / scale: last calc differs from raw solver value by far more than 1e-7 relative.
    bad_steps = [s.replace("{goal}/", "1.05*{goal}/") for s in steps]
    assert classify_rounding_tie(row27, tpl, bad_steps, exc) is None


def test_wrong_formula_is_not_masked_as_tie(monkeypatch, pv_tpl_and_steps):
    tpl, steps = pv_tpl_and_steps
    monkeypatch.setattr(v2gen, "LEFT_OUT", set(v2gen.LEFT_OUT) - {("present_value_goal", 27)})
    bad_steps = [s.replace("{goal}/", "{goal}*1.0001/") for s in steps]
    res = validate_steps(tpl, bad_steps, check_leak=False)
    assert res["errors"]
    assert res["left_out_fills"] == []
    assert res["tie_candidates"] == []


def test_tie_cap_over_three_fails_validation(monkeypatch):
    tpl = _tpl("quick_ratio")
    rows = v1.generate_template(tpl)
    train_fills = [r["fill"] for r in rows if r["split"] == "train"][: MAX_TIE_CANDIDATES + 1]
    train_set = set(train_fills)
    real_convert = v2gen.convert

    def fake_convert(row, t, s):
        if row["fill"] in train_set:
            raise ValueError(f"{row['id']}: last result 1.234 does not round to {row['answer']}")
        return real_convert(row, t, s)

    monkeypatch.setattr(v2gen, "convert", fake_convert)
    monkeypatch.setattr(
        "v2_steps_graph.validation.classify_rounding_tie",
        lambda row, t, s, e: ({"template_id": t["id"], "fill": row["fill"], "split": "train"}
                              if row["fill"] in train_set else None),
    )
    steps = ["Тез өтімділік коэффициенті = [[qr|({ca}-{inv})/{cl}]]."]
    res = validate_steps(tpl, steps, check_leak=False)
    assert res["errors"] and any("exceeding the cap of 3" in e for e in res["errors"])


def test_merge_revalidates_left_out_fills_consistency():
    from v2_steps_graph import mock as v2mock
    from v2_steps_graph.merge import prepare_merged_text
    from v2_steps_graph.schemas import to_yaml_steps
    from v2_steps_graph.specs import TEMPLATES_V2

    import yaml
    base_text = yaml.safe_dump(
        {"templates": yaml.safe_load(TEMPLATES_V2.read_text(encoding="utf-8"))["templates"][:48]},
        sort_keys=False, allow_unicode=True,
    )

    def rec(left_out_fills):
        return {
            "id": "quick_ratio", "template_id": "quick_ratio",
            "steps": to_yaml_steps(v2mock.KNOWN_STEPS["quick_ratio"]),
            "solver": None, "left_out_fills": left_out_fills,
            "provenance": {
                "run_id": "unit", "template_id": "quick_ratio",
                "models": {"writer": "w", "critic_a": "a", "critic_b": "b"},
                "prompt_versions": {"gen": "g", "critic_blind": "b", "critic_review": "r"},
                "attempts": 1, "code_commit": "c", "started_at": "2026-12-31T00:00:00+00:00",
                "finished_at": "2026-12-31T00:01:00+00:00", "mock": False,
            },
        }

    # quick_ratio has no rounding-tie rows: claiming a non-failing fill in left_out_fills must fail.
    with pytest.raises(ValueError, match="left_out_fills"):
        prepare_merged_text(base_text, [rec([0])], {"quick_ratio": "accept"})
    merged, summary = prepare_merged_text(base_text, [rec([])], {"quick_ratio": "accept"})
    assert summary["added_count"] == 1 and merged.startswith(base_text)


# ---------------------------------------------------------------- planted-flaw bake-off helper


def test_planted_cases_are_code_invisible_and_scored_correctly(tmp_path):
    from v2_steps_graph import mock as v2mock
    from v2_steps_graph.planted import build_planted_cases, run_reviews, score_reviews
    from v2_steps_graph.schemas import Issue, ReviewOutput, ReviewScores

    tids = ("quick_ratio", "bank_capital_adequacy", "irr_flows")
    accepted = [
        {"template_id": tid, "steps": [v2mock.KNOWN_STEPS[tid][0]["text"]], "left_out_fills": []}
        for tid in tids
    ]
    cases = build_planted_cases(accepted, template_ids=tids, per_template=2)
    assert len(cases) == 12  # 6 clean + 6 flawed
    assert sum(1 for c in cases if c["kind"] == "flawed") == 6
    assert len({c["case_id"] for c in cases}) == 12
    # Every flawed case has a ground-truth flaw label and differs in solution text, not in answer.
    clean_by_key = {(c["template_id"], c["fill"]): c for c in cases if c["kind"] == "clean"}
    for c in cases:
        if c["kind"] == "flawed":
            cl = clean_by_key[(c["template_id"], c["fill"])]
            assert c["flaw_code"]
            assert c["review_row"]["solution"] != cl["review_row"]["solution"]
            assert c["review_row"]["answer"] == cl["review_row"]["answer"]

    # Synthetic scoring math: 4/6 flawed caught, 1/6 clean false-rejected.
    fake_records = []
    for i, c in enumerate(cases):
        if c["kind"] == "flawed":
            flagged = i % 3 != 0  # 4 of 6 flagged
            rev = ReviewOutput(
                analysis_en="checked",
                verdict="revise" if flagged else "pass",
                issues=[Issue(code="WRONG_FORMULA", severity="ERROR", explanation="x")] if flagged else [],
                scores=ReviewScores(method=3, language=3, clarity=3),
            ).model_dump()
        else:
            bad = c["case_id"].endswith("-00") and c["template_id"] == "quick_ratio"
            rev = ReviewOutput(
                analysis_en="checked",
                verdict="revise" if bad else "pass",
                issues=[Issue(code="UNNATURAL_KK", severity="ERROR", explanation="x")] if bad else [],
                scores=ReviewScores(method=3, language=3, clarity=3),
            ).model_dump()
        fake_records.append({"kind": c["kind"], "flaw_code": c["flaw_code"], "review": rev,
                             "tokens": {"prompt_tokens": 100, "completion_tokens": 20}, "cost": 0.001})
    s = score_reviews(fake_records)
    assert abs(s["planted_recall"] - 4 / 6) < 1e-9
    assert abs(s["false_reject_rate"] - 1 / 6) < 1e-9
    assert s["tokens"]["prompt_tokens"] == 1200 and s["cost_usd"] == pytest.approx(0.012)

    # End-to-end run_reviews with an injected fake client (zero network).
    from types import SimpleNamespace
    from v2_steps_graph.runtime import build_runtime
    from v2_steps_graph.common import load_config

    class FakeClient:
        def __init__(self):
            self.log = SimpleNamespace(spend=lambda concept_id=None: 0.0, records=lambda: [])
            self.calls = []

        def structured(self, role, messages, model_cls, meta, name=None):
            self.calls.append((role, messages, model_cls))
            # Flag items whose solution contains the planted percent-claim phrase.
            flawed = "пайыздық үлес ретінде" in messages[1]["content"]
            return ReviewOutput(
                analysis_en="checked",
                verdict="revise" if flawed else "pass",
                issues=[Issue(code="RATIO_AS_PERCENT", severity="ERROR", explanation="caught")] if flawed else [],
                scores=ReviewScores(method=3, language=3, clarity=3),
            )

    cfg = load_config()
    cfg["leak_check"]["against_track_b"] = False
    fc = FakeClient()
    rt = build_runtime(cfg, "planted-test", client=fc, run_dir_path=tmp_path / "planted")
    recs, summary = run_reviews(rt, cases, max_spend=0.35, mock=True)
    assert summary["reviews_completed"] == 12
    assert len(fc.calls) == 12 and all(role == "critic_b" for role, _, _ in fc.calls)
    assert summary["planted_recall"] > 0 and summary["false_reject_rate"] == 0


# ---------------------------------------------------------------- v2 prompt and static format batch checks


def test_param_units_and_prose_param_names_exclude_hidden_helpers():
    from v2_steps_graph.specs import non_prose_spec

    irr = non_prose_spec("irr_flows")
    assert irr["param_units"]["inv"] == "млн теңге" and irr["param_units"]["cf1"] == "млн теңге"
    assert "k_t" not in irr["all_param_names_for_prose"] and "w1" not in irr["all_param_names_for_prose"]
    assert set(irr["all_param_names_for_prose"]) == {"inv", "cf1", "cf2", "cf3"}

    npl = non_prose_spec("npl_and_coverage")
    assert npl["param_units"]["loans"] == "млрд теңге" and npl["param_units"]["npl_share"] == "%"

    roe = non_prose_spec("bank_roe_avg_equity")
    assert "roe_t" not in roe["all_param_names_for_prose"] and "g" not in roe["all_param_names_for_prose"]
    assert {"eq0", "eq1", "ni"} <= set(roe["all_param_names_for_prose"])

    qr = non_prose_spec("quick_ratio")
    assert "cr_t" not in qr["all_param_names_for_prose"]
    # Spec must still contain no v1 given/wording sentences (units are 1-2 word tokens only).
    tpl = _tpl("npl_and_coverage")
    for g in tpl["given"]:
        assert g not in json.dumps(npl, ensure_ascii=False)


def test_static_validation_reports_spaces_tags_and_easy_steps_together():
    tpl = _tpl("quick_ratio")
    bad = [
        {"text": "Берілгені: {cr_t} — <calc>1+1</calc> = [[qa|<calc>{ca} - {inv}</calc>]].", "when": None},
        {"text": "Келесі: [[qr|({ca} - {inv}) / {cl}]]", "when": None},
    ]
    res = validate_steps(tpl, bad, check_leak=False)
    errs = "\n".join(res["errors"])
    assert "spaces are NOT allowed" in errs
    assert "literal <calc>" in errs
    assert "never put <calc> tags inside" in errs
    assert "prose placeholder" in errs  # cr_t hidden helper blocked
    # Two steps on an easy template: static error reported explicitly before convert() serial failures.
    ok_syntax_two_steps = ["[[qa|{ca}-{inv}]]", "[[qr|{qa}/{cl}]]"]
    res2 = validate_steps(tpl, ok_syntax_two_steps, check_leak=False)
    assert any("EXACTLY ONE active step" in e for e in res2["errors"])


def test_steps_gen_v2_messages_build_cleanly(tmp_path):
    from v2_steps_graph.nodes.generate import first_user_message, revision_message, system_message
    from v2_steps_graph.schemas import RevisionRequest

    from v2_steps_graph.common import load_config

    cfg = load_config()
    cfg["prompts"] = {**cfg["prompts"], "gen": "steps_gen_v2"}
    cfg["leak_check"]["against_track_b"] = False
    from v2_steps_graph.runtime import build_runtime
    from v2_steps_graph import mock as v2mock

    rt = build_runtime(cfg, "gen-v2-test", mock_script=v2mock.MockScript(), run_dir_path=tmp_path / "genv2")
    import yaml
    from v2_steps_graph.specs import TEMPLATES_V2
    bp = tmp_path / "base48.yaml"
    bp.write_text(yaml.safe_dump(
        {"templates": yaml.safe_load(TEMPLATES_V2.read_text(encoding="utf-8"))["templates"][:48]},
        sort_keys=False, allow_unicode=True,
    ), encoding="utf-8")
    task = build_queue(v2_path=bp, only=["irr_flows"])[0]
    sm = system_message(rt)["content"]
    um = first_user_message(rt, task)["content"]
    rm = revision_message(rt, RevisionRequest(attempt=2, validation_errors=["test err"]), None)["content"]
    assert "NO SPACES" in sm and "EXAMPLE E" in sm
    assert '"cf1": "млн теңге"' in um and "k_t" not in um.split("Exact units of question parameters")[1].split("\n")[2]
    assert "{param_units}" not in um and "test err" in rm


def test_slot_reference_rules_reject_s_names_forward_and_unknown_refs():
    tpl = _tpl("simple_payback")
    bad = [
        "Жиынтық: [[c1|{cf1}]] млн теңге.",
        "Теріс: [[p1|{s_cum2}+{later}]] млн теңге.",
        "Келесі: [[p2|{c1}+{later}]] млн теңге.",
        "Соңғы: [[later|{inv}/{cf1}]] жыл.",
        "Өзі өзі: [[selfref|{selfref}+1]]",
    ]
    res = validate_steps(tpl, bad, check_leak=False)
    errs = "\n".join(res["errors"])
    assert "{s_cum2}" in errs and "ONLY in 'when'" in errs
    assert "{later}" in errs and "before it is computed" in errs
    assert "{selfref}" in errs


def test_select_review_rows_handles_when_branches():
    from v2_steps_graph.validation import select_review_rows

    rows = [
        {"fill": i, "answer": 10 * (i + 1), "params": {"x": i + 1}, "steps": {"k": i + 1}}
        for i in range(10)
    ]
    steps_yaml = [
        {"text": "Оң: [[a|1]]", "when": "ans > 50"},
        {"text": "Теріс емес: [[b|1]]", "when": "s_k <= 5"},
    ]
    chosen = select_review_rows(rows, steps_yaml, k=5)
    assert len(chosen) >= 4 and all("params" in r for r in chosen)


def test_review_output_schema_emits_issues_before_verdict():
    from v2_steps_graph.schemas import ReviewOutput, strict_schema

    assert list(ReviewOutput.model_fields) == ["analysis_en", "scores", "issues", "verdict"]
    s = strict_schema(ReviewOutput)
    props = s.get("properties") or {}
    assert list(props)[-1] == "verdict"


def test_static_suffix_check_explains_100_ge_trap():
    tpl = _tpl("npl_and_coverage")
    steps = ["Нәтижені 100-ге көбейтеміз: [[c|{prov}/{loans}*100]]%."]
    res = validate_steps(tpl, steps, check_leak=False)
    assert res["errors"] and any("жүзге" in e and "100-ге" in e for e in res["errors"])
    ok = validate_steps(tpl, ["Нәтижені жүзге көбейтеміз: [[c|{prov}/({loans}*{npl_share}/100)*100]]%."], check_leak=False)
    assert ok["errors"] == []


def test_review_export_and_compile_enforce_full_row_coverage(tmp_path):
    from v2_steps_graph import mock as v2mock
    from v2_steps_graph.review_export import compile_review, export_batches
    from v2_steps_graph.schemas import to_yaml_steps

    def cand(tid):
        return {
            "id": tid, "template_id": tid, "steps": to_yaml_steps(v2mock.KNOWN_STEPS[tid]),
            "solver": None, "left_out_fills": [],
            "provenance": {
                "run_id": "fake-paid-run", "template_id": tid,
                "models": {"writer": "w", "critic_a": "a", "critic_b": "b"},
                "prompt_versions": {"gen": "g", "critic_blind": "b", "critic_review": "r"},
                "attempts": 1, "code_commit": "c", "started_at": "2026-12-31T00:00:00+00:00",
                "finished_at": "2026-12-31T00:01:00+00:00", "mock": False,
            },
        }

    out = tmp_path / "packets"
    m = export_batches([cand("quick_ratio"), cand("irr_flows")], out, batch_size=25, existing_v2_ids=set())
    assert m["total_templates"] == 2 and m["total_rows"] == 60
    assert m["batch_files"] == ["batch_01.jsonl", "batch_02.jsonl", "batch_03.jsonl"]

    # Incomplete review (one row missing) must raise, never silently accept a template.
    rows = []
    for fn in m["batch_files"]:
        rows.extend(json.loads(line) for line in (out / fn).read_text(encoding="utf-8").splitlines() if line.strip())
    (out / "review_items.jsonl").write_text(
        "".join(json.dumps({"id": r["id"], "decision": "accept"}) + "\n" for r in rows[:-1]), encoding="utf-8"
    )
    with pytest.raises(ValueError, match="review coverage incomplete"):
        compile_review(out)

    # All reviewed; one irr row rejected -> quick_ratio accept, irr_flows reject.
    items = [{"id": r["id"], "decision": "accept"} for r in rows]
    irr_pos = next(i for i, r in enumerate(rows) if r["template_id"] == "irr_flows")
    items[irr_pos] = {"id": rows[irr_pos]["id"], "decision": "reject", "reason_codes": ["SIGN_ERROR"]}
    (out / "review_items.jsonl").write_text("".join(json.dumps(x) + "\n" for x in items), encoding="utf-8")
    s = compile_review(out)
    assert s["rows_total_reviewed"] == 60 and s["rows_accept"] == 59 and s["rows_reject"] == 1
    assert s["templates_accepted"] == 1 and s["accepted_template_ids"] == ["quick_ratio"]
    rev = {r["template_id"]: r["decision"] for r in [json.loads(l) for l in (out / "review.jsonl").read_text().splitlines()]}
    assert rev == {"quick_ratio": "accept", "irr_flows": "reject"}
