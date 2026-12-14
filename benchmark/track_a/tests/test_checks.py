"""Every validate check (one passing and one failing case), the shuffle, and the schemas."""

import sys
from collections import Counter
from pathlib import Path

import pytest

from ta_helpers import S, para
from schemas import (
    BlindAnswer, Concept, CritiqueOutput, MCQDraft, MinerOutput, RenderedItem, TrackAItem, strict_schema,
)
from tools import checks
from tools.shuffle import place, render

PASSAGE = {"passage_id": "p", "text": para(0, 1, 2)}
TERM = "өтімділік"


def good(**over) -> MCQDraft:
    d = {
        "concept_id": "c", "subtype": "near_synonyms",
        "question_kk": "Банктің қысқа мерзімді міндеттемелерін уақытында өтеу қабілеті қалай аталады?",
        "correct_option_kk": "Өтімділік",
        "distractors": [
            {"text_kk": "Рентабельділік", "why_wrong": "profitability"},
            {"text_kk": "Кірістілік", "why_wrong": "return"},
            {"text_kk": "Капиталдандыру", "why_wrong": "capitalisation"},
        ],
        "key_terms_kk": ["өтімділік"], "evidence_quote": S[0], "excerpt_span": None,
        "rationale": "liquidity", "changes": [],
    }
    d.update(over)
    return MCQDraft.model_validate(d)


def errs(draft, term=TERM, style_guide=None):
    from runtime import BENCH

    return checks.run_checks(draft, PASSAGE, term, str(BENCH / "../docs/kazakh_style_guide.md"))


def test_good_draft_passes():
    e, w = errs(good())
    assert e == [] and w == []


@pytest.mark.parametrize("bad", ["Тек басшылар үшін", "Жойылады", "Нөлге тең болады", "Барлығы өседі"])
def test_absolute_wording_is_an_error(bad):
    d = good(distractors=[{"text_kk": bad, "why_wrong": "x"}, {"text_kk": "Кірістілік", "why_wrong": "x"},
                          {"text_kk": "Капиталдандыру", "why_wrong": "x"}])
    assert any("absolute" in e for e in errs(d)[0])


def test_absolute_regex_ignores_longer_words():
    assert not checks.ABSOLUTE.search("Тексеру нәтижесі және барлау")


def test_term_implication_needs_two_quantity_options():
    q = "Банктің өтімділік қоры азайса, өтімділік коэффициенті мен рентабельділік қалай өзгереді?"
    one_word = good(subtype="term_implication", question_kk=q, correct_option_kk="Төмендейді",
                    distractors=[{"text_kk": t, "why_wrong": "x"} for t in ("Өседі", "Өзгермейді", "Екі есе өседі")])
    assert any("single word" in e for e in errs(one_word)[0])
    full = good(subtype="term_implication", question_kk=q,
                correct_option_kk="Өтімділік төмендейді, рентабельділік өседі",
                distractors=[{"text_kk": t, "why_wrong": "x"} for t in (
                    "Өтімділік өседі, рентабельділік төмендейді", "Өтімділік те, рентабельділік те төмендейді",
                    "Өтімділік өзгермейді, рентабельділік өседі")])
    assert not any("single word" in e for e in errs(full)[0])
    one_effect = full.model_copy(update={"correct_option_kk": "Өтімділік коэффициенті айтарлықтай төмендейді"})
    assert any("single word" in e for e in errs(one_effect)[0])


def test_latin_regex_matches_track_b():
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "track_b"))
    import checks as track_b_checks  # track_b/checks.py

    assert checks.LATIN_IN_CYRILLIC.pattern == track_b_checks.LATIN_IN_CYRILLIC.pattern
    assert checks.LATIN_IN_CYRILLIC.flags == track_b_checks.LATIN_IN_CYRILLIC.flags


@pytest.mark.parametrize("over,needle", [
    ({"evidence_quote": "Мұндай сөйлем мәтінде жоқ."}, "not an exact substring"),
    ({"evidence_quote": " ".join([S[0]] * 6)}, "not an exact substring"),
    ({"distractors": [{"text_kk": "өтімділік!", "why_wrong": "x"}, {"text_kk": "Кірістілік", "why_wrong": "x"},
                      {"text_kk": "Капиталдандыру", "why_wrong": "x"}]}, "four distinct"),
    ({"distractors": [{"text_kk": "Барлығы дұрыс", "why_wrong": "x"}, {"text_kk": "Кірістілік", "why_wrong": "x"},
                      {"text_kk": "Капиталдандыру", "why_wrong": "x"}]}, "all of the above"),
    ({"correct_option_kk": "Өтiмдiлiк"}, "Latin letter"),  # Latin i
    ({"question_kk": "Банктің міндеттемелерін өтеу қабілеті қалай аталады"}, "must end with"),
    ({"question_kk": "Банктің міндеттемелерін өтеу қабілеті қалай аталады?", "correct_option_kk": "Төлем қабілеті",
      "key_terms_kk": ["төлем қабілеті"]}, "appears in neither"),
    ({"question_kk": "Қысқа мерзімді міндеттемелерді өтеу қабілетін не көрсетеді?",
      "correct_option_kk": "Өтімділік, яғни өтеу қабілеті"}, "only the correct option repeats"),
])
def test_each_error(over, needle):
    e, _ = errs(good(**over))
    assert any(needle in x for x in e), e


def test_quote_whitespace_and_quotes_ignored():
    assert checks.quote_in_passage("«" + S[0].replace(" ", "  ") + "»", PASSAGE["text"])
    assert not checks.quote_in_passage("", PASSAGE["text"])


def test_polite_imperative_ending_ok():
    e, _ = errs(good(question_kk="Банктің қысқа мерзімді міндеттемелерін өтеу қабілетін білдіретін ұғымды көрсетіңіз."))
    assert e == []


def test_excerpt_checks():
    d = good(subtype="interpret_in_context", excerpt_span={"start": 0, "end": 1})
    assert errs(d)[0] == []
    assert checks.excerpt_text(d, PASSAGE["text"]) == S[0] + " " + S[1]
    assert errs(good(subtype="interpret_in_context"))[0] == []  # no excerpt: a scenario question
    assert any("outside" in x for x in errs(good(subtype="interpret_in_context", excerpt_span={"start": 5, "end": 99}))[0])
    long_p = {"passage_id": "p", "text": " ".join(["Өтімділік маңызды көрсеткіш болып саналады"] * 20) + "."}
    e, _ = checks.run_checks(good(subtype="interpret_in_context", excerpt_span={"start": 0, "end": 0},
                                  evidence_quote="Өтімділік маңызды"), long_p, TERM,
                             str(Path(__file__).resolve().parents[3] / "docs/kazakh_style_guide.md"))
    assert any("over 60 words" in x for x in e)
    _, w = errs(good(excerpt_span={"start": 0, "end": 0}))
    assert any("ignored" in x for x in w)
    # S[1] says the ratio is current assets over current liabilities: a key that restates it leaks.
    leak = good(subtype="interpret_in_context", excerpt_span={"start": 1, "end": 1},
                question_kk="Үзіндідегі «өтімділік коэффициенті» нені білдіреді?",
                correct_option_kk="Ағымдағы активтердің міндеттемелерге қатынасы",
                distractors=[{"text_kk": t, "why_wrong": "x"} for t in (
                    "Таза пайданың капиталға қатынасы", "Несиенің депозитке қатынасы", "Табыстың шығынға қатынасы")])
    assert any("repeats excerpt word" in x for x in errs(leak)[0])


def test_leak_check_matches_short_derived_and_compound_roots():
    def leak(q, key, others):
        return checks.leaked_words(good(question_kk=q, correct_option_kk=key,
                                        distractors=[{"text_kk": o, "why_wrong": "x"} for o in others]))

    # pilot-03: the stem says «банк», only the key has «Банктік» (4-letter root, -тік suffix)
    assert leak("Банк клиенттің міндеттемесін өтейтінін жазбаша растаса, бұл қалай аталады?",
                "Банктік кепілдік", ["Аккредитив", "Кепілгерлік", "Инкассо"]) == ["банк"]
    # a root inside a compound: «мерзімдегі» -> «Ұзақмерзімді»
    assert leak("Бір жылдан асатын мерзімдегі міндеттемелер қалай аталады?",
                "Ұзақмерзімді міндеттемелер", ["Ағымдағы міндеттемелер", "Шартты міндеттемелер", "Кейінге қалдырылған салық"]) == ["мерзім"]
    # a synonym with no shared root is not a leak (style guide §8)
    assert leak("Бір-бірімен өзара қатысы бар клиенттер тобы қалай аталады?",
                "Байланысқан клиенттер", ["Үлестес тұлғалар", "Корпоративтік клиенттер", "Бөлшек клиенттер"]) == []


def test_leak_check_skips_auxiliary_and_generic_roots_from_pilot_05():
    def leak(q, key, others):
        return checks.leaked_words(good(question_kk=q, correct_option_kk=key,
                                        distractors=[{"text_kk": o, "why_wrong": "x"} for o in others]))

    # «рұқсат етілсе» vs «қамтамасыз етілген»: the auxiliary verb is not a leak
    assert leak("Шарт бойынша бөліп төлеуге рұқсат етілсе, міндеттеме қалай аталады?",
                "Ішінара қамтамасыз етілген", ["Толық кепілдендірілген", "Кепілсіз", "Мерзімі өткен"]) == []
    # «ел», «есеп», «зейнетақы» run through the whole topic
    assert leak("Елдегі зейнетақы жүйесінде есеп қалай жүргізіледі?",
                "Елден тыс зейнетақы есебі", ["Жеке шот", "Бюджет", "Салық"]) == []
    # real hits still fire
    assert leak("Валюта бағамы өзгерсе, қандай құрал қолданылады?",
                "Валюталық своп", ["Акция", "Облигация", "Вексель"]) == ["валю"]
    assert leak("Бұл міндеттелген төлем қалай аталады?",
                "Міндеттелген жарна", ["Ерікті жарна", "Сыйақы", "Өсімпұл"]) == ["міндеттел"]
    assert leak("Активтерді басқару шарты қалай аталады?",
                "Сенімгерлік басқару", ["Кепіл", "Жалдау", "Сыйға тарту"]) == ["басқару"]


def test_warnings():
    # batch-01: a clearly longest key is an error now (sent back to the writer)
    e, w = errs(good(correct_option_kk="Өтімділік, яғни төлем жасау мүмкіндігі"))
    assert any("clearly the longest" in x for x in e) and not any("clearly the longest" in x for x in w)
    # longer than average but not the longest by 20%: the milder warning
    _, w = errs(good(correct_option_kk="Өтімділік деңгейі",
                     distractors=[{"text_kk": t, "why_wrong": "x"} for t in ("Рентабельділік деңгейі", "Кіріс", "Пайда")]))
    assert any("30% longer" in x for x in w) and not any("clearly the longest" in x for x in w)
    # generic and auxiliary roots are not leaks (pilot-04: «келеді» / «келетін», «қаржы»)
    assert checks.leaked_words(good(question_kk="Банк қаржылық тәуекелді бағалағысы келеді. Қай көрсеткіш қажет?",
                                    correct_option_kk="Қаржылық тұрақтылық болып келетін көрсеткіш",
                                    distractors=[{"text_kk": t, "why_wrong": "x"} for t in (
                                        "Өтімділік көрсеткіші", "Рентабельділік көрсеткіші", "Кірістілік көрсеткіші")])) == []
    long_q = "Банктің " + "қысқа мерзімді " * 20 + "міндеттемелерін өтеу қабілеті қалай аталады?"
    assert any("over 35 words" in x for x in errs(good(question_kk=long_q))[1])
    e, w = errs(good(key_terms_kk=["өтімділік"]), term="кастодиан")
    assert any("not in style guide" in x for x in w)


def test_shuffle_balances_letters_over_seeds():
    counts = Counter(place(s)[0] for s in range(4000))
    assert all(900 <= counts[i] <= 1100 for i in range(4)), counts


def test_render_keeps_options_and_marks_gold():
    d = good()
    for seed in range(20):
        r = render(d, seed)
        assert r.options_kk[r.answer] == d.correct_option_kk
        assert sorted(r.options_kk.values()) == sorted([d.correct_option_kk] + [x.text_kk for x in d.distractors])
        assert r.distractor_notes[r.answer] == "CORRECT"
    assert render(d, 7) == render(d, 7)


def _walk(node, path="$"):
    if isinstance(node, dict):
        yield path, node
        for k, v in node.items():
            yield from _walk(v, f"{path}.{k}")
    elif isinstance(node, list):
        for i, v in enumerate(node):
            yield from _walk(v, f"{path}[{i}]")


@pytest.mark.parametrize("model", [MinerOutput, MCQDraft, BlindAnswer, CritiqueOutput])
def test_strict_schemas(model):
    sch = strict_schema(model)
    for path, node in _walk(sch):
        assert "$ref" not in node and "prefixItems" not in node, path
        if node.get("type") == "object":
            assert node["additionalProperties"] is False, path
            assert set(node["required"]) == set(node["properties"]), path


def test_schemas_round_trip_and_forbid_extra():
    d = good()
    assert MCQDraft.model_validate_json(d.model_dump_json()) == d
    with pytest.raises(Exception):
        MCQDraft.model_validate({**d.model_dump(), "extra": 1})
    with pytest.raises(Exception):
        MCQDraft.model_validate({**d.model_dump(), "distractors": d.model_dump()["distractors"][:2]})
    with pytest.raises(Exception):
        CritiqueOutput.model_validate({"verdict": "pass", "term_dependent": True, "issues": [],
                                       "scores": {"correctness": 4, "single_answer": 3, "naturalness": 3, "term_dependence": 3}})
    c = Concept(concept_id="x", term_kk="т", term_stem="т", concept_en="t", passage_id="p", source_id="s",
                topic="banking", subtype="near_synonyms", evidence_quote="q")
    assert Concept.model_validate_json(c.model_dump_json()) == c
    r = RenderedItem(question_kk="?", context_kk=None, options_kk={"A": "1", "B": "2", "C": "3", "D": "4"},
                     answer="A", distractor_notes={"A": "CORRECT", "B": "", "C": "", "D": ""})
    assert RenderedItem.model_validate_json(r.model_dump_json()) == r
    assert "track" in TrackAItem.model_fields


def test_made_up_abbreviations_in_options():
    # pilot-05: «(ННШ)» attached to a distractor, found nowhere in the passage or style guide
    opts = ["Нақты несиелік шығын (ННШ)", "Күтілетін кредиттік залал", "Қосылған құн салығы (ҚҚС)", "Резерв"]
    assert checks.made_up_abbreviations(opts, "Банк ҚҚС төлейді.", "") == ["ННШ"]
    assert checks.made_up_abbreviations(opts, "", "| ҚҚС | ... | ННШ |") == []
    assert checks.made_up_abbreviations(["Резерв (ЖІӨ-ге)"], "", "") == []  # not a bracketed abbreviation


def test_abbreviation_term_spelled_out_is_present():
    # final/ re-run false alarms: the mined term is «ККЗ» / «ETF», the item spells it out
    text = "Банк күтілетін кредиттік зиян сомасын бағалайды. Күтілетін кредиттік зиян"
    assert checks.abbreviation_spelled_out("ККЗ", text, "")
    passage = "алғашқы биржалық инвестициялық қорлардың (ETF) пайларымен сауда"
    assert checks.abbreviation_spelled_out("ETF", "Биржалық инвестициялық қор", passage)
    assert not checks.abbreviation_spelled_out("ETF", "Хедж-қор", passage)
    assert not checks.abbreviation_spelled_out("ККЗ", "Кредиттік тәуекел", "")
    assert not checks.abbreviation_spelled_out("өтімділік", "өтімділік", "")  # not an abbreviation
    d = good(question_kk="Банк қарыздар бойынша қандай шаманы бағалайды?", correct_option_kk="Күтілетін кредиттік зиян")
    e, _ = errs(d, term="ККЗ")
    assert not any("appears in neither" in x for x in e)


def test_key_clearly_longest_is_an_error():
    def drs(*texts):
        return [{"text_kk": t, "why_wrong": "x"} for t in texts]

    # batch-01: the key was the only long option
    long_key = good(correct_option_kk="Орталық контрагенттің функциялары",
                    distractors=drs("Есеп айырысу функциялары", "Клирингілік функциялар", "Депозитарлық функциялар"))
    assert checks.key_clearly_longest(long_key)
    # one or two letters longer is not a cue
    close = good(correct_option_kk="Таза комиссиялық табыс",
                 distractors=drs("Таза пайыздық кіріс", "Таза пайда", "Операциялық табыс"))
    assert not checks.key_clearly_longest(close)
    assert not checks.key_clearly_longest(good(correct_option_kk="Банктік", distractors=drs("Банк", "Кепіл", "Шот")))


def test_mixed_loan_words():
    mixed = checks.mixed_loan_words
    assert mixed(["Қарыз алушы банктен несие алды.", "Несие сомасы"]) == []        # «қарыз алушы» is fixed
    assert mixed(["Бюджеттік кредит қайтарылады.", "Несиені өтеу"]) == []          # fixed term
    assert mixed(["Кредиттік тәуекел", "Несие портфелі"]) == []                    # adjective
    assert mixed(["Банк шағын бизнесті кредиттеу кезінде қарыздарды талдады."]) == []  # verbal noun
    assert mixed(["Мемлекеттік қарыз өсті.", "Несие мөлшерлемесі"]) == []          # state debt
    assert mixed(["Қарыз алушы банкке қарызын өтеді.", "Несиені ұйымдастыру комиссиясы"]) == ["несие", "қарыз"]
    assert mixed(["Проблемалық кредиттер", "Кешіктірілген қарыздар"]) == ["кредит", "қарыз"]
