"""The training-pool extract reuses the benchmark extractor; these cover the adilet reader and the paths."""

import json
from pathlib import Path

import extract as dx

FIXTURE = Path(__file__).parent / "fixtures/adilet_Z070000234_excerpt.json"


def test_adilet_law_becomes_headings_and_clean_paragraphs():
    parsed = dx.bx.parse_adilet_json(FIXTURE, "kk")
    heads = [e.text for e in parsed.elements if e.kind == "heading"]
    paras = [e.text for e in parsed.elements if e.kind == "para"]
    assert heads[0] == "Бухгалтерлік есеп пен қаржылық есептілік туралы"  # short Kazakh title, Latin і fixed
    assert "1-бап. Осы Заңда пайдаланылатын негізгі ұғымдар" in heads
    assert "7-бап. Бухгалтерлік құжаттама" in heads
    text = " ".join(paras)
    assert "МАЗМҰНЫ" not in heads
    for junk in ("Ескерту", "РҚАО", "№ 71-VIII", "МАЗМҰНЫ", "Заңдарымен", "Алып тасталды"):
        assert junk not in text, junk
    assert any(p.startswith("1. Бухгалтерлік құжаттама") for p in paras)


def test_repealed_article_stub_is_junk():
    for stub in ("55-бап. Алып тасталды - ҚР 2003.07.10 № 483 (01.01.2004 бастап қолданысқа енгізіледі) Заңымен.",
                 "36-1-бап. Алып тасталды", "3. Алып тасталды"):
        assert dx.bx.ADILET_JUNK_PARA.match(stub), stub
    assert not dx.bx.ADILET_JUNK_PARA.match("55-бап. Ұлттық Банктің сыртқы экономикалық қызметі")


def test_extract_file_writes_to_the_datasets_folder(tmp_path):
    job = {
        "source_id": "law_accounting", "lang": "kk", "topic": "accounting", "license": "official_public",
        "path": str(FIXTURE), "rel_path": "sources/raw/law_accounting/kk.json", "sha256": "x",
        "base_dir": str(tmp_path), "out_dir": str(tmp_path / "out"),
    }
    res = dx.bx.extract_file(job)
    assert (tmp_path / "out/law_accounting/kk.md").exists()
    assert res["passages"] and all(p["source_id"] == "law_accounting" for p in res["passages"])
    assert not (dx.BENCH_EXTRACT.parent / "out/law_accounting").exists()


def test_configure_points_every_path_at_datasets():
    dx.configure()
    assert dx.bx.SOURCES_YAML == dx.SOURCES / "sources.yaml"
    assert dx.bx.PASSAGES == dx.HERE / "passages.jsonl"
    assert dx.bx.REPORT == dx.HERE / "out/report.md"
    assert dx.bx.GENERATED_BY == "datasets/extract/extract.py"
