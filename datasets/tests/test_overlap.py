"""Tests for the n-gram overlap check."""

import overlap as o

ITEM = "Банктің бір жылдағы таза пайдасы 197 млрд теңгені, ал орташа меншікті капиталы 910 млрд теңгені құрады."


def test_numbers_are_masked_and_case_folded():
    assert o.tokens("Пайдасы 1 234,5 млрд") == o.tokens("пайдасы 98,1 МЛРД") == ["пайдасы", "0", "млрд"]


def test_latin_lookalikes_inside_kazakh_words_are_fixed():
    assert o.tokens("шiлде") == o.tokens("шілде")


def test_template_placeholders_break_ngrams():
    texts = o.template_texts({"templates": [{"id": "t", "wordings": ["бір екі үш {x} төрт бес алты жеті"]}]})
    assert o.ngrams(o.tokens(texts[0][1]), 4) == [("төрт", "бес", "алты", "жеті")]


def test_item_overlap_drops_passage_even_with_other_numbers():
    idx = o.build_index([("B-0001", ITEM)], 8)
    passage = "Есепті жылы банктің бір жылдағы таза пайдасы 55 млрд теңгені, ал орташа меншікті капиталы 300 млрд теңгені құрады."
    res = o.check_passage(passage, idx, {}, 8, 13, 0.1)
    assert res and res["reason"] == "item" and res["benchmark_ref"] == "B-0001"


def test_unrelated_passage_is_kept():
    idx = o.build_index([("B-0001", ITEM)], 8)
    assert o.check_passage("Қор депозиттерге кепілдік беру жүйесін басқарады және өтемақы төлейді.", idx, {}, 8, 13, 0.1) is None


def test_document_overlap_uses_the_share_threshold():
    doc = " ".join(f"сөз{i}" for i in range(40))
    doc_idx = o.build_index([("halyk_ar_2023.kk.p00001", doc)], 13)
    mostly_same = doc + " " + " ".join(f"басқа{i}" for i in range(10))
    res = o.check_passage(mostly_same, {}, doc_idx, 8, 13, 0.1)
    assert res and res["reason"] == "doc" and res["share"] >= 0.1
    small = " ".join(f"сөз{i}" for i in range(13)) + " " + " ".join(f"басқа{i}" for i in range(300))
    assert o.check_passage(small, {}, doc_idx, 8, 13, 0.1) is None


def test_benchmark_items_load_from_the_repo():
    texts = o.item_texts()
    ids = {t[0] for t in texts}
    assert any(i.startswith("A.") for i in ids) and any(i.startswith("B-") for i in ids)
    assert any(i.startswith("template:") for i in ids)


def test_clean_benchmark_docs_are_not_blocklisted():
    import yaml

    blocked = {d["source_id"] for d in yaml.safe_load(o.BLOCKLIST.read_text(encoding="utf-8"))["documents"]}
    assert not blocked & set(o.BENCHMARK_CLEAN_DOCS)
