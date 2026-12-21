"""dataset1 audit (dataset1/audit/): text helpers, the schema check, near-duplicate pairs, the seeded
reading lists, and the screen's prompt and verdict mapping with a stub client (no network).

The audit modules are loaded by path under d1_audit* names, like test_dataset1.py does: dataset2
has an audit/audit.py too, which its own tests import as `audit`.
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

D1 = Path(__file__).resolve().parents[1] / "dataset1"
AUDIT = D1 / "audit"
if str(D1) not in sys.path:  # pytest's pythonpath has it, after dataset2; never put it first
    sys.path.append(str(D1))


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


audit = _load("d1_audit", AUDIT / "audit.py")
screen = _load("d1_audit_screen", AUDIT / "screen.py")
CFG = audit.load_config()

EXCERPT = "Банк холдингі – банктің ірі қатысушысы болып табылатын заңды тұлға."


def _queue(term_id="law_banks_2026.p00002.d7bc42"):
    return {"term_id": term_id, "term_kk": "банк холдингі", "definition_kk": "",
            "excerpts": [{"passage_id": "law_banks_2026.kk.p00002", "source_id": "law_banks_2026", "text": EXCERPT},
                         {"passage_id": "x.kk.p00001", "source_id": "x", "text": "Басқа мәтін."}]}


def _record(task_type="explain_in_context", term_id="law_banks_2026.p00002.d7bc42"):
    wp = task_type in audit.WITH_PASSAGE
    user = (f"{audit.EXCERPT_LEAD}\n«{EXCERPT}»\n\nМәтінде «банк холдингі» нені білдіреді?" if wp
            else "Банк холдингі деген не?")
    return {
        "id": f"d1.{term_id}.t3.{task_type}", "term_id": term_id,
        "messages": [{"role": "user", "content": user}, {"role": "assistant", "content": "Ол – заңды тұлға."}],
        "task_type": task_type, "task_form": next(iter(CFG["task_forms"][task_type])), "with_passage": wp,
        "term_kk": "банк холдингі", "term2_kk": "банк" if task_type == "distinguish" else None,
        "term_origin": "legal_definition", "field": "banking", "source_id": "law_banks_2026",
        "passage_id": "law_banks_2026.kk.p00002", "support_passage_ids": ["law_banks_2026.kk.p00002"],
        "excerpt_passage_id": "law_banks_2026.kk.p00002" if wp else None,
        "run": "pilot-01", "split": "train", "writer_model": "w", "writer_reasoning": None, "critic_model": "c",
        "critic_verdict": "accept", "prompt_versions": {"writer": "writer_v1"},
    }


# ---------------------------------------------------------------- text helpers


def test_bare_question_splits_excerpt_and_question():
    exc, q = audit.bare_question(_record()["messages"][0]["content"])
    assert exc == EXCERPT and q.endswith("нені білдіреді?")
    assert audit.bare_question("Салық деген не?") == (None, "Салық деген не?")


def test_cut_issues():
    assert audit.cut_issues("Бұл – салық.") == []
    assert audit.cut_issues("") == ["empty"]
    assert any("final punctuation" in m for m in audit.cut_issues("Бұл – салық"))
    assert any("unbalanced" in m for m in audit.cut_issues("Бұл «салық."))


def test_mixed_and_russian_words():
    assert audit.mixed_words("Бaнк пен банк") == ["Бaнк"]  # Latin «a» inside a Cyrillic word
    assert audit.mixed_words("ISIN коды") == []  # a Latin-only word is not mixed
    assert audit.russian_words("Банк и клиент") == ["и"]


def test_numbers_and_thousands_dot():
    assert ("301241", "number") in audit.numbers("301 241 мың теңге")
    assert ("20", "percent") in audit.numbers("мөлшерлеме 20%")
    assert ("2024", "year") in audit.numbers("2024 жылы")
    assert ("1.5", "number") in audit.numbers("1,5 млрд")
    assert "301241" in audit.number_set("301.241 мың теңге")  # statements write 301.241 for 301 241
    assert "1.5" in audit.number_set("1,5 млрд")


def test_term_phrase_in_needs_the_words_together():
    assert audit.term_phrase_in("жеке тұлға", "Бұл жеке тұлғаның кірісі.")
    assert not audit.term_phrase_in("жеке тұлға", "жеке кәсіпкер және басқа да ұйымдар мен заңды тұлға")


# ---------------------------------------------------------------- checks


def test_check_schema_accepts_a_good_record():
    for tt in ("explain_in_context", "define", "distinguish"):
        assert audit.check_schema(_record(tt), CFG, _queue()) == [], tt


def test_check_schema_flags_broken_records():
    r = _record()
    r["messages"][0]["content"] = r["messages"][0]["content"].replace("ірі қатысушысы", "қатысушысы")
    assert "shown excerpt differs from the queue's excerpt 1" in audit.check_schema(r, CFG, _queue())
    r = _record()
    r["split"] = "test"
    r["field"] = "astrology"
    out = audit.check_schema(r, CFG, _queue())
    assert "split 'test'" in out and "field 'astrology'" in out
    r = _record("define")
    r["term2_kk"] = "банк"
    del r["writer_reasoning"]
    out = audit.check_schema(r, CFG, _queue())
    assert any(m.startswith("keys differ") for m in out) and any(m.startswith("term2_kk") for m in out)
    assert "term not in any run's queue.jsonl" in audit.check_schema(_record(), CFG, None)


def test_near_pairs_finds_only_close_sets():
    a = set(range(100))
    b = set(range(10, 110))  # Jaccard 90/110 = 0.818
    c = set(range(500, 520))
    pairs = audit.near_pairs([a, b, c], 0.6)
    assert [(min(i, j), max(i, j)) for i, j, _ in pairs] == [(0, 1)]
    assert abs(pairs[0][2] - 90 / 110) < 1e-9


def test_reading_lists_are_seeded_and_stratified():
    rows = []
    for f in CFG["fields"]:
        for k in range(30):
            r = _record("define", term_id=f"{f}_src.p{k:05d}.abcdef")
            r["field"] = f
            rows.append(r)
    a = audit.reading_lists(CFG, rows, flagged={rows[1]["id"]}, n_sample=40, n_terms=5)
    b = audit.reading_lists(CFG, list(reversed(rows)), flagged={rows[1]["id"]}, n_sample=40, n_terms=5)
    assert a == b
    assert len(a["sample"]) == 40 and rows[1]["id"] not in a["sample"]
    per_field = {f: sum(1 for i in a["sample"] if i.startswith(f"d1.{f}_")) for f in CFG["fields"]}
    assert set(per_field.values()) == {5}


# ---------------------------------------------------------------- screen (no network)


class _StubClient:
    def __init__(self, verdicts):
        self.verdicts = verdicts
        self.messages = None

    def structured(self, role, messages, schema, meta):
        self.messages = messages
        return schema(verdicts=self.verdicts)


def test_screen_messages_show_all_excerpts_and_mark_the_shown_one():
    rows = [_record("explain_in_context"), _record("define")]
    msgs = screen.screen_messages(CFG, _queue(), rows)
    assert [m["role"] for m in msgs] == ["system", "user"]
    user = msgs[1]["content"]
    assert "Excerpt 1 (law_banks_2026)" in user and "Excerpt 2 (x)" in user
    assert "Example 1 (explain_in_context) [excerpt 1 shown]" in user
    assert "Example 2 (define)\n" in user
    assert audit.EXCERPT_LEAD not in user  # the question is shown bare, the excerpts once above


def test_screen_term_maps_verdicts_and_missing_ones():
    rows = [_record("explain_in_context"), _record("define")]
    stub = _StubClient([screen.ScreenVerdict(example_index=1, verdict="flag", severity="major", reason="x")])
    out = screen.screen_term(stub, CFG, _queue(), rows)
    assert [(o["id"], o["verdict"], o["severity"]) for o in out] == [
        (rows[0]["id"], "flag", "major"), (rows[1]["id"], "error", None)]
    stub = _StubClient([screen.ScreenVerdict(example_index=k, verdict="ok", severity="major", reason="")
                        for k in (1, 2)])
    assert all(o["verdict"] == "ok" and o["severity"] is None for o in screen.screen_term(stub, CFG, _queue(), rows))
