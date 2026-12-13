"""Tools: passages, filters, BM25, terms and stemming, alignment, coverage, prompts."""

import json

import pytest

from ta_helpers import S, make_passages
from prompts import fill, load_prompt
from runtime import BENCH
from tools import coverage, terms
from tools.alignment import en_by_section, get_en_reference, load_alignment
from tools.passages import (
    PassageIndex, cyrillic_share, digit_share, filter_passages, load_passages, looks_like_chart_label,
    split_sentences, truncate, word_count,
)

POOL = ["halyk_ar_2023", "enpf_ar_2025", "kase_ar_2025"]
FILTER = {"min_words": 80, "max_words": 450, "min_cyrillic_share": 0.7, "max_digit_share": 0.25}


def test_load_passages_by_language(passages_file):
    assert {r["lang"] for r in load_passages(passages_file, ("kk",))} == {"kk"}
    assert len(load_passages(passages_file)) == len(make_passages())


def test_filter_keeps_pool_kk_and_length(passages_file):
    kept = filter_passages(load_passages(passages_file), POOL, FILTER)
    ids = [p["passage_id"] for p in kept]
    assert ids == sorted(ids)
    assert "kase_ar_2025.kk.p00002" not in ids  # too short
    assert "tax_code_2026.kk.p00001" not in ids  # not in the pool
    assert "halyk_ar_2023.en.p00001" not in ids  # English
    assert "halyk_ar_2023.kk.p00001" in ids


def test_filter_rejects_digits_and_latin():
    base = {"passage_id": "x", "source_id": "halyk_ar_2023", "lang": "kk", "section_title": "Тақырып"}
    digits = {**base, "text": " ".join(["12 345 678 910"] * 30 + ["Банк"] * 80)}
    latin = {**base, "text": " ".join(["Halyk Bank annual report liquidity"] * 30)}
    assert filter_passages([digits, latin], POOL, FILTER) == []
    assert digit_share("ab12") == 0.5
    assert cyrillic_share("абв abc") == 0.5
    assert word_count("Бір екі, үш.") == 3


def test_chart_label_titles():
    assert looks_like_chart_label("2021 2022 2023")
    assert looks_like_chart_label("12,5%")
    assert not looks_like_chart_label("Өтімділік тәуекелі")
    assert not looks_like_chart_label(None)


def test_split_sentences_and_truncate():
    sents = split_sentences(S[0] + " " + S[1] + "\n\n" + S[2])
    assert sents == [S[0], S[1], S[2]]
    assert truncate("а" * 10, 20) == "а" * 10
    assert truncate("а" * 30, 20).endswith("[… truncated]")


def test_bm25_search_and_topic_filter(passages_file):
    idx = PassageIndex(load_passages(passages_file), POOL)
    hits = idx.search_passages("пенсия зейнетақы кірістілігі", k=2)
    assert hits[0]["passage_id"] == "enpf_ar_2025.kk.p00001"
    assert all(h["topic"] == "banking" for h in idx.search_passages("рентабельділігі", topic="banking", k=5))
    assert idx.search_passages("облигация", topic="tax") == []  # tax not in the pool
    assert idx.search_passages("облигацияның купондық", k=1) == idx.search_passages("облигацияның купондық", k=1)


def test_neighbors(passages_file):
    idx = PassageIndex(load_passages(passages_file), POOL)
    n = idx.get_neighbors("halyk_ar_2023.kk.p00002", 1, 1)
    assert [p["passage_id"] for p in n] == ["halyk_ar_2023.kk.p00001", "halyk_ar_2023.kk.p00003"]
    assert idx.get_neighbors("halyk_ar_2023.kk.p00001", 1, 0) == []
    with pytest.raises(KeyError):
        idx.get_passage("nope")


@pytest.mark.parametrize("a,b", [
    ("өтімділігі", "өтімділік"), ("капиталдың", "капитал"), ("активтердің", "активтер"),
    ("депозиттер", "депозит"), ("мөлшерлемесі", "мөлшерлеме"), ("«Өтімділік»", "өтімділік"),
    ("Меншікті капиталдың рентабельділігі (ROE)", "меншікті капитал рентабельділік"),
])
def test_term_stem_groups_forms(a, b):
    assert terms.term_stem(a) == terms.term_stem(b)


def test_term_stem_keeps_short_words():
    assert terms.term_stem("пайыз") == "пайыз"
    assert terms.term_stem("ҚҚС") == "ққс"


def test_lookup_term(style_guide):
    hits = terms.lookup_term(style_guide, "өтімділігі")
    assert "өтімділік" in [h["preferred"] for h in hits]
    assert terms.lookup_term(style_guide, "Revenue")[0]["preferred"] == "түсім"
    assert terms.lookup_term(style_guide, "фьючерс") == []


def test_style_guide_sections(style_guide):
    assert terms.prompt_section(style_guide, "3.1").startswith("### 3.1 Script")
    assert "Track A critic prompt block" in terms.named_section(style_guide, "Track A critic prompt block")
    block = terms.terms_block(style_guide, ["2.3"])
    assert "### 2.3" in block and "### 2.1" not in block and "Preferred" in block
    with pytest.raises(KeyError):
        terms.prompt_section(style_guide, "9.9")


def test_review_rules_cover_every_issue_code(style_guide):
    """Every ERROR and WARNING code the critics can return is defined in the review rules."""
    from schemas import ERROR_CODES, WARNING_CODES

    rules = terms.named_section(style_guide, "Track A critic prompt block")
    missing = [c for c in ERROR_CODES + WARNING_CODES if c not in rules]
    assert not missing, f"codes missing from style guide §8 Track A critic block: {missing}"


def test_alignment_reference(passages_file, alignment_file):
    rows = load_passages(passages_file)
    al = load_alignment(alignment_file)
    en = en_by_section(rows)
    ref = get_en_reference(rows[0], al, en)
    assert ref.startswith("REFERENCE ONLY") and "Liquidity" in ref
    low = next(r for r in rows if r["passage_id"] == "halyk_ar_2023.kk.p00002")
    assert get_en_reference(low, al, en) is None  # confidence 0.3 < 0.5


def test_coverage(tmp_path):
    assert coverage.list_covered_concepts(tmp_path) == []
    recs = [{"id": "A.b", "topic": "banking", "key_terms_kk": ["x"], "subtype": "near_synonyms", "question_kk": "?"},
            {"id": "A.a", "topic": "tax", "key_terms_kk": ["y"], "subtype": "near_synonyms", "question_kk": "?"}]
    (tmp_path / "candidates.jsonl").write_text("".join(json.dumps(r) + "\n" for r in recs), encoding="utf-8")
    assert [r["id"] for r in coverage.list_covered_concepts(tmp_path)] == ["A.a", "A.b"]
    assert [r["id"] for r in coverage.list_covered_concepts(tmp_path, "banking")] == ["A.b"]


@pytest.mark.parametrize(
    "version", ["mine_v1", "mine_v2", "gen_v1", "gen_v2", "gen_v3", "gen_v4", "gen_v5", "critic_blind_v1", "critic_review_v1", "critic_review_v2", "critic_review_v3", "critic_review_v4", "critic_review_v5", "critic_review_v6", "critic_review_v7"]
)
def test_prompts_load(version):
    parts = load_prompt(str(BENCH / "../docs/prompts/track_a"), version)
    assert "system" in parts and "user" in parts


def test_fill_requires_every_field_and_keeps_values():
    assert fill("A) {A} {x_1}", A="{не}", x_1="b") == "A) {не} b"
    with pytest.raises(KeyError):
        fill("{a} {B}", a=1)
    assert fill('{"start": i}') == '{"start": i}'


def test_label_pack_has_rules_terms_and_no_verdicts(style_guide):
    from label_pack import build_pack

    item = {"id": "A.x.kk.p00001.c1", "subtype": "near_synonyms", "topic": "banking", "key_terms_kk": ["өтімділік"],
            "source": {"passage_id": "x.kk.p00001"}, "context_kk": None,
            "question_kk": "Сұрақ?", "options_kk": {"B": "Екі", "A": "Бір", "C": "Үш", "D": "Төрт"}, "answer": "A",
            "critic_warnings": ["secret verdict"]}
    pack = build_pack([item], {"x.kk.p00001": "Үзінді мәтіні."}, style_guide, "pilot-x")
    assert "Track A critic prompt block" in pack and "Preferred" in pack
    assert "Үзінді мәтіні." in pack and pack.index("A) Бір") < pack.index("B) Екі")
    assert "secret verdict" not in pack
