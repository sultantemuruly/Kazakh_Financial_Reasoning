import pytest
"""Stage 1 queue building, postprocess, pilot checks and the CLIs in mock mode (no network)."""

import csv
import json
from collections import Counter

import yaml

import mine
import pilot_checks
import postprocess
import run as run_cli
from ta_helpers import S
from mock import MockScript
from schemas import ConceptCandidate


def cand(pid, idx, term, topic="banking", source="halyk_ar_2023", subtypes=None, quote=None, digits=0.0, drop=None):
    return {
        "passage_id": pid, "source_id": source, "topic": topic, "index": idx,
        "candidate": {"term_kk": term, "concept_en": "x", "evidence_quote": quote or S[0],
                      "suitable_subtypes": subtypes or ["pick_instrument", "interpret_in_context", "term_implication", "near_synonyms"],
                      "why_testable": "x", "is_company_specific": False},
        "drop_reason": drop, "passage_digit_share": digits,
    }


def test_best_per_stem_prefers_longer_quote():
    rows = [cand("a.kk.p1", 1, "өтімділігі", quote="Қысқа дәйексөз."), cand("a.kk.p2", 1, "өтімділік", quote=S[0])]
    best = mine.best_per_stem(rows)
    assert len(best) == 1 and best[0]["passage_id"] == "a.kk.p2"


def test_queue_quotas_source_cap_and_subtypes():
    rows = []
    for t, src in [("banking", "halyk_ar_2023"), ("pensions", "enpf_ar_2025"), ("capital_markets", "kase_ar_2025"),
                   ("mortgages", "otbasy_ar_2025"), ("insurance", "ardfm_insurance_market_reform_2026")]:
        for i in range(10):
            rows.append(cand(f"{src}.kk.p{i:05d}", 1, f"термин{t}{chr(1072 + i)}", topic=t, source=src))
    rows.append(cand("x.kk.p1", 1, "алынып тасталған", drop="quote not in passage"))
    q = mine.build_concept_queue(rows, 20, ["pick_instrument", "interpret_in_context", "term_implication", "near_synonyms"], 0.2, 7)
    assert len(q) == 20
    assert max(Counter(c.source_id for c in q).values()) <= 4
    st = Counter(c.subtype for c in q)
    assert max(st.values()) - min(st.values()) <= 2
    assert len({c.concept_id for c in q}) == 20
    assert q == mine.build_concept_queue(rows, 20, ["pick_instrument", "interpret_in_context", "term_implication", "near_synonyms"], 0.2, 7)


@pytest.mark.parametrize("seed", range(10))
def test_short_queue_is_balanced_across_subtypes(seed):
    subtypes = ["pick_instrument", "interpret_in_context", "term_implication", "near_synonyms"]
    rows = [cand(f"s{t}.kk.p{i:05d}", 1, f"термин{t}{chr(1072 + i)}", topic=topic, source=f"s{t}")
            for t, topic in enumerate(["banking", "pensions", "capital_markets", "mortgages", "insurance", "tax"])
            for i in range(3)]
    st = Counter(c.subtype for c in mine.build_concept_queue(rows, 6, subtypes, 1.0, seed))
    assert len(st) == 4 and max(st.values()) == 2


def test_queue_follows_subtype_weights():
    subtypes = ["pick_instrument", "interpret_in_context", "term_implication", "near_synonyms"]
    weights = {"near_synonyms": 0.4, "pick_instrument": 0.25, "interpret_in_context": 0.2, "term_implication": 0.15}
    rows = [cand(f"s{t}.kk.p{i:05d}", 1, f"термин{t}{chr(1072 + i)}", topic=topic, source=f"s{t}")
            for t, topic in enumerate(["banking", "pensions", "capital_markets", "mortgages", "insurance", "tax"])
            for i in range(10)]
    st = Counter(c.subtype for c in mine.build_concept_queue(rows, 20, subtypes, 1.0, 3, weights))
    assert st == {"near_synonyms": 8, "pick_instrument": 5, "interpret_in_context": 4, "term_implication": 3}
    st = Counter(c.subtype for c in mine.build_concept_queue(rows, 20, subtypes, 1.0, 3, {"near_synonyms": 1}))
    assert set(st) == {"near_synonyms"}


def test_queue_skips_repeated_concepts(tmp_path):
    rows = [cand("a.kk.p00001", 1, "мемлекеттік бюджет балансы", source="a"),
            cand("b.kk.p00001", 1, "мемлекеттік бюджет тапшылығы", source="b"),
            cand("c.kk.p00001", 1, "таза комиссиялық табыс", source="c")]
    subtypes = ["near_synonyms"]
    terms = [c.term_kk for c in mine.build_concept_queue(rows, 3, subtypes, 1.0, 1)]
    assert len(terms) == 2 and "таза комиссиялық табыс" in terms
    run = tmp_path / "pilot-01"
    run.mkdir()
    (run / "concept_queue.jsonl").write_text(json.dumps({"term_kk": "бюджет тапшылығы мемлекеттік"}, ensure_ascii=False) + "\n",
                                             encoding="utf-8")
    exclude = mine.earlier_terms(tmp_path, ["pilot-01"])
    terms = [c.term_kk for c in mine.build_concept_queue(rows, 3, subtypes, 1.0, 1, exclude_terms=exclude)]
    assert terms == ["таза комиссиялық табыс"]
    with pytest.raises(FileNotFoundError):
        mine.earlier_terms(tmp_path, ["pilot-99"])


def test_queue_respects_suitable_subtypes():
    rows = [cand(f"h.kk.p{i}", 1, f"сөз{chr(1072 + i)}", subtypes=["near_synonyms"]) for i in range(5)]
    q = mine.build_concept_queue(rows, 5, ["pick_instrument", "near_synonyms"], 1.0, 1)
    assert {c.subtype for c in q} == {"near_synonyms"}


def test_check_candidate():
    p = {"text": " ".join([S[0], S[1]])}
    ok = ConceptCandidate(term_kk="өтімділігі", concept_en="liquidity", evidence_quote=S[0],
                          suitable_subtypes=["near_synonyms"], why_testable="x", is_company_specific=False)
    assert mine.check_candidate(ok, p, 60) is None
    assert mine.check_candidate(ok.model_copy(update={"evidence_quote": "Жоқ сөйлем."}), p, 60) == "quote not in passage"
    assert mine.check_candidate(ok.model_copy(update={"is_company_specific": True}), p, 60) == "company specific"
    assert mine.check_candidate(ok.model_copy(update={"term_kk": "фьючерс"}), p, 60) == "term not in passage"


def test_check_candidate_v2_rules():
    p = {"text": " ".join([S[0], S[1]])}
    ok = ConceptCandidate(term_kk="өтімділігі", concept_en="liquidity", evidence_quote=S[0],
                          confusable_terms_kk=["төлем қабілеттілігі", "рентабельділік"],
                          suitable_subtypes=["near_synonyms"], why_testable="x", is_company_specific=False)
    assert mine.check_candidate(ok, p, 60, ["кодекс"], 2) is None
    assert mine.check_candidate(ok, p, 60, ["^өтімді"], 2) == "rejected term pattern: ^өтімді"
    one = ok.model_copy(update={"confusable_terms_kk": ["рентабельділік", " "]})
    assert mine.check_candidate(one, p, 60, [], 2) == "fewer than 2 confusable terms"
    assert mine.check_candidate(one, p, 60) is None  # v1 behaviour when the config sets no minimum


def test_writer_message_lists_confusable_terms(make_rt):
    from mock import MockScript
    from nodes.generate import first_user_message
    from ta_helpers import concept

    rt = make_rt(MockScript())
    c = concept().model_copy(update={"confusable_terms_kk": ["төлем қабілеттілігі", "рентабельділік"]})
    p = rt.index.get_passage(c.passage_id)
    assert "«төлем қабілеттілігі», «рентабельділік»" in first_user_message(rt, c, p)["content"]
    assert "(none given)" in first_user_message(rt, concept(), p)["content"]


def test_all_critics_use_the_review_rules(make_rt):
    from mock import MockScript
    from nodes.critic import review_system

    rt = make_rt(MockScript())
    assert rt.cfg["prompts"]["critic_review"] == "critic_review_v7"
    assert rt.cfg["prompts"]["reference_review"] == "critic_review_v7"
    for role in ("critic_review", "reference_review"):
        system = review_system(rt, role)
        assert "Track A critic prompt block" in system and "You are strict" not in system


def test_sample_is_seeded():
    ps = [{"passage_id": f"p{i:03d}", "topic": "banking" if i % 2 else "tax"} for i in range(50)]
    a = mine.sample_passages(ps, 5, 1)
    assert a == mine.sample_passages(ps, 5, 1) and len(a) == 10
    assert a != mine.sample_passages(ps, 5, 2)


def test_mock_end_to_end(cfg, tmp_path, monkeypatch):
    cfg_path = tmp_path / "config.yaml"
    cfg_path.write_text(yaml.safe_dump(cfg, allow_unicode=True), encoding="utf-8")
    (tmp_path / "blocklist.yaml").write_text("documents:\n  - source_id: halyk_ar_2023\n    used_by: [track_b/real_data.yaml]\n", encoding="utf-8")
    assert mine.main(["--run", "e2e", "--per-topic", "5", "--concepts", "20", "--mock", "--config", str(cfg_path)]) == 0
    assert run_cli.main(["--run", "e2e", "--mock", "--mock-scenario", "accept", "--config", str(cfg_path)]) == 0
    rd = tmp_path / "runs" / "e2e"
    assert (rd / "report.md").exists() and (rd / "concept_queue.jsonl").exists()
    n_queue = sum(1 for _ in open(rd / "concept_queue.jsonl"))
    n_done = sum(1 for _ in open(rd / "candidates.jsonl")) + (sum(1 for _ in open(rd / "gave_up.jsonl")) if (rd / "gave_up.jsonl").exists() else 0)
    assert n_queue == n_done > 0
    assert run_cli.main(["--run", "e2e", "--mock", "--reference-critic", "--config", str(cfg_path)]) == 0
    assert (rd / "reference_critiques.jsonl").exists()
    assert postprocess.main(["--run", "e2e", "--config", str(cfg_path), "--offline"]) == 0
    rows = list(csv.DictReader(open(rd / "review_sheet.csv", encoding="utf-8-sig")))
    assert len(rows) >= 2 and "decision_accept_edit_reject" in rows[0]
    bl = yaml.safe_load((tmp_path / "blocklist.yaml").read_text(encoding="utf-8"))
    assert {d["source_id"] for d in bl["documents"]} >= {r["source_id"] for r in rows}
    halyk = next(d for d in bl["documents"] if d["source_id"] == "halyk_ar_2023")
    assert halyk["used_by"][0] == "track_b/real_data.yaml"
    report = (rd / "report.md").read_text(encoding="utf-8")
    for needle in ("Acceptance rate", "Per concept", "Tokens per call", "blind accuracy", "Full-run concept count", "Reference critic"):
        assert needle in report

    # pilot checks: reviewer decisions + one hand-made flawed copy
    for i, r in enumerate(rows):
        r["decision_accept_edit_reject"] = "reject" if i == 0 else "accept"
    with open(rd / "review_sheet.csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    flawed = tmp_path / "flawed.jsonl"
    flawed.write_text(json.dumps({"id": rows[-1]["id"], "flaw": "grammar", "question_kk": rows[-1]["question_kk"] + " қате"}, ensure_ascii=False) + "\n", encoding="utf-8")
    assert pilot_checks.main(["--run", "e2e", "--mock", "--flawed", str(flawed), "--config", str(cfg_path)]) == 0
    md = (rd / "pilot_checks.md").read_text(encoding="utf-8")
    assert "critic_a" in md and "key_swap" in md and "grammar" in md


def test_pilot_metrics_flag_key_swaps(make_rt, cfg):
    """A critic that answers the original correct option flags every key-swapped copy."""
    from graph import build_graph
    from langgraph.checkpoint.memory import InMemorySaver

    from ta_helpers import concept

    rt = make_rt(MockScript(), run_id="pm")
    g = build_graph(rt, InMemorySaver())
    for n in (1, 2, 3):
        c = concept(n=n)
        g.invoke({"concept": c.model_dump()}, {"configurable": {"thread_id": c.concept_id}})
    items = rt.read_jsonl("candidates.jsonl")
    correct = {it["id"]: it["options_kk"][it["answer"]] for it in items}

    def script(role, messages, meta, req):
        if meta.node.endswith("_blind"):
            text = messages[-1]["content"]
            letter = next(L for L in "ABCD" if f"{L}) Бірінші түсіндірме" in text)
            return {"content": json.dumps({"answer": letter, "reason": "r"})}
        return MockScript()(role, messages, meta, req)

    rt.client.script = script
    sheet = {it["id"]: "accept" for it in items}
    m = pilot_checks.evaluate(rt, sheet, [], cfg["seed"], n_swap=3)
    for role in ("critic_a", "critic_b"):
        assert m[role]["flawed_flagged"] == (3, 3)
        assert m[role]["good_passed"] == (3, 3)
        assert m[role]["blind_accuracy"] == (3, 3)
        assert m[role]["agreement"] == (3, 3)
    assert correct


def test_dedup_and_balance():
    def item(i, stem_term, score, q):
        return {"id": f"A.{i}", "subtype": "near_synonyms", "topic": "banking", "question_kk": q,
                "options_kk": {"A": "бір", "B": "екі", "C": "үш", "D": "төрт"}, "answer": "A",
                "key_terms_kk": [stem_term], "provenance": {"concept_id": str(i)},
                "critic_scores": {"critic_a": {"correctness": score, "single_answer": 3, "naturalness": 3, "term_dependence": 3}}}

    items = [item(1, "өтімділік", 2, "Бірінші сұрақ мәтіні қандай?"), item(2, "өтімділігі", 3, "Мүлде басқа сұрақ?"),
             item(3, "кірістілік", 3, "Бірінші сұрақ мәтіні қандай?")]
    kept, dropped = postprocess.dedup(items, {})
    assert [k["id"] for k in kept] == ["A.2", "A.3"] and dropped[0]["dropped_for"] == "A.2"
    many = [item(i, f"т{i}", 3, f"с{i}?") for i in range(10)]
    bal = postprocess.balance_letters(many, 1)
    counts = Counter(x["answer"] for x in bal)
    assert max(counts.values()) - min(counts.values()) <= 1
    for x in bal:
        assert x["options_kk"][x["answer"]] == "бір"


def test_near_duplicates_flagged():
    sims = postprocess.tfidf_cosine_pairs(["Банктің өтімділігі қалай өзгереді?", "Банктің өтімділігі қалай өзгереді ?", "Мүлде басқа"])
    assert sims[(0, 1)] > 0.8 and sims[(0, 2)] < 0.3


def test_warning_codes_are_never_errors():
    from nodes.critic import enforce_severity
    from schemas import CritiqueOutput

    def issue(code, severity):
        return {"code": code, "severity": severity, "location": "item", "explanation": "x", "suggested_fix": None}

    scores = {"correctness": 3, "single_answer": 3, "naturalness": 3, "term_dependence": 3}
    only_other = CritiqueOutput(verdict="revise", term_dependent=True, issues=[issue("OTHER", "ERROR")], scores=scores)
    fixed = enforce_severity(only_other)
    assert fixed.verdict == "pass" and fixed.issues[0].severity == "WARNING"

    mixed = CritiqueOutput(
        verdict="revise", term_dependent=False,
        issues=[issue("TOO_LONG", "ERROR"), issue("TERM_NOT_NEEDED", "ERROR")], scores=scores,
    )
    fixed = enforce_severity(mixed)
    assert fixed.verdict == "revise" and [i.severity for i in fixed.issues] == ["WARNING", "ERROR"]

    unusable = CritiqueOutput(verdict="concept_unusable", term_dependent=False, issues=[issue("OTHER", "ERROR")], scores=scores)
    assert enforce_severity(unusable).verdict == "concept_unusable"


def test_single_weak_distractor_is_a_warning():
    from nodes.critic import enforce_severity
    from schemas import CritiqueOutput

    def weak(loc):
        return {"code": "DISTRACTOR_IMPLAUSIBLE", "severity": "ERROR", "location": loc, "explanation": "x", "suggested_fix": None}

    scores = {"correctness": 3, "single_answer": 3, "naturalness": 3, "term_dependence": 3}
    one = enforce_severity(CritiqueOutput(verdict="revise", term_dependent=True, issues=[weak("C")], scores=scores))
    assert one.verdict == "pass" and one.issues[0].severity == "WARNING"
    # the same letter twice is still one distractor
    same = enforce_severity(CritiqueOutput(verdict="revise", term_dependent=True, issues=[weak("C"), weak("C")], scores=scores))
    assert same.verdict == "pass"
    two = enforce_severity(CritiqueOutput(verdict="revise", term_dependent=True, issues=[weak("B"), weak("C")], scores=scores))
    assert two.verdict == "revise" and {i.severity for i in two.issues} == {"ERROR"}
    item = enforce_severity(CritiqueOutput(verdict="revise", term_dependent=True, issues=[weak("item")], scores=scores))
    assert item.verdict == "revise"


def test_writer_message_adds_curator_hint_only_when_set(make_rt):
    from mock import MockScript
    from nodes.generate import first_user_message
    from ta_helpers import concept

    rt = make_rt(MockScript())
    p = rt.index.get_passage(concept().passage_id)
    assert "CURATOR NOTE" not in first_user_message(rt, concept(), p)["content"]
    c = concept().model_copy(update={"writer_hint": "Сұрақта «ара» түбірін қолданба."})
    msg = first_user_message(rt, c, p)["content"]
    assert "CURATOR NOTE" in msg and msg.rstrip().endswith("Сұрақта «ара» түбірін қолданба.")
