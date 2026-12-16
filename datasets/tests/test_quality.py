"""Tests for the passage quality filter."""

import json

import quality as q

SENTENCES = (
    "Қор депозиттерге кепілдік беру жүйесін басқарады және салымшыларға өтемақы төлейді. "
    "Есепті жылы қатысушы банктердің саны өзгерген жоқ, ал кепілдік берілетін депозиттердің көлемі өсті."
)


def test_sentence_and_list_endings_are_not_fragments():
    assert not q.is_fragment("Банк есеп береді.")
    assert not q.is_fragment("Осы Заңда мынадай ұғымдар пайдаланылады:")
    assert not q.is_fragment("1) депозит – салымшының ақшасы;")
    assert not q.is_fragment("Ол «тұрақты» деп аталады.»")


def test_bullet_lines_and_table_rows_are_fragments():
    assert q.is_fragment("Тәуекелдерді басқару жүйесін дамыту")
    assert q.is_fragment("Таза пайда 197 450 210 300")


def test_measure_weights_fragments_by_words():
    m = q.measure("Тәуекелдер\n\n" + SENTENCES)
    assert m["words"] == 1 + q.word_count(SENTENCES)
    assert 0 < m["fragment_share"] < 0.1


def test_short_passage_is_dropped():
    assert q.verdict(q.measure("Банк есеп береді."), 30, 0.5) == "short"


def test_bullet_list_passage_is_dropped():
    bullets = "\n\n".join(f"Цифрлық арналар арқылы шағын және орта бизнесті қаржыландыру бағыты {i}" for i in range(6))
    assert q.verdict(q.measure(bullets), 30, 0.5) == "fragments"


def test_normal_passage_with_heading_is_kept():
    text = "Депозиттерге кепілдік беру\n\n" + SENTENCES + "\n\n" + SENTENCES
    assert q.verdict(q.measure(text), 30, 0.5) is None


def test_run_writes_outputs_and_short_report(tmp_path, monkeypatch):
    rows = [
        {"passage_id": "a.kk.p00001", "source_id": "a", "text": SENTENCES + "\n\n" + SENTENCES},
        {"passage_id": "a.kk.p00002", "source_id": "a", "text": "Банк есеп береді."},
    ]
    src = tmp_path / "in.jsonl"
    src.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n", encoding="utf-8")
    for name, path in {"INPUT": src, "KEPT": tmp_path / "k.jsonl", "DROPPED": tmp_path / "d.jsonl",
                       "REPORT": tmp_path / "r.md"}.items():
        monkeypatch.setattr(q, name, path)
    report = q.run(30, 0.5)
    assert [json.loads(x)["passage_id"] for x in (tmp_path / "k.jsonl").read_text().splitlines()] == ["a.kk.p00001"]
    assert json.loads((tmp_path / "d.jsonl").read_text())["rule"] == "short"
    assert "1 kept" in report and "1 dropped as short" in report
