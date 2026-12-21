"""dataset1: legal-definition patterns, dedup and caps, queue stratification and exclude_runs,
code checks, leak-check scores, and a full generate.py run with Track A's MockClient (no network).

dataset1 modules are loaded by path under d1_* names: dataset2 also has generate.py and
leak_check.py, and pytest's pythonpath lists dataset2 first.
"""

from __future__ import annotations

import copy
from collections import Counter, defaultdict
import importlib.util
import json
import sys
from pathlib import Path

import pytest

D1 = Path(__file__).resolve().parents[1] / "dataset1"
if str(D1) not in sys.path:  # pytest's pythonpath has it, after dataset2; never put it first
    sys.path.append(str(D1))


def _load(name: str, file: str):
    spec = importlib.util.spec_from_file_location(name, D1 / file)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


common = _load("common", "common.py")
terms = _load("d1_terms", "terms.py")
tq = _load("d1_term_queue", "term_queue.py")
checks = _load("checks", "checks.py")
gen = _load("d1_generate", "generate.py")
leak = _load("d1_leak_check", "leak_check.py")
mine = _load("d1_mine_terms", "mine_terms.py")
from d1_mock import MockScript  # noqa: E402

CFG = common.load_config()


# ---------------------------------------------------------------- fixtures


def passage(pid: str, text: str, source: str | None = None, title: str = "") -> dict:
    src = source or pid.split(".kk.")[0]
    return {"passage_id": pid, "source_id": src, "lang": "kk", "section_title": title, "text": text}


BANK_LAW = """Осы Заңда мынадай негізгі ұғымдар пайдаланылады:

1) «депозиттік сертификат» – банк шығаратын, салым сомасын және сыйақыны алу құқығын куәландыратын бағалы қағаз;

2) бақылау – мынадай шарттардың бірі:

бір тұлға дауыс беретін акциялардың елу пайыздан астамын иеленген;

бір тұлғаның атқарушы органның жартысын сайлау мүмкіндігі болған;

3) кредиттік тәуекел — қарыз алушының міндеттемелерін орындамауынан туындайтын шығын ықтималдығы;
"""

DEP_TEXT = ("Осы баптың мақсаттары үшін банктің субординарлық борышы деп банктің қамтамасыз етілмеген "
            "борыштық міндеттемесі түсініледі. Мұндай борыш банк таратылған кезде соңғы кезекте өтеледі. "
            "Тауардың жойылуы орын алған оқиға тауардың шығыны деп түсініледі. "
            "Сондай-ақ «қор биржасы» деп түсініледі.")


@pytest.fixture
def cfg(tmp_path):
    c = copy.deepcopy(CFG)
    c["paths"]["runs"] = str(tmp_path / "runs")
    c["paths"]["out"] = str(tmp_path / "out")
    c["terms"]["exclude_runs"] = []
    return c


def pool() -> list[dict]:
    rep = ("Банк күтілетін кредиттік шығындарға резерв құрады. Қарыз портфелінің сапасы жақсарды, "
           "сондықтан провизиялар азайды. Таза пайыздық маржа тұрақты болып қалды. ")
    rows = [passage("law_banks_2026.kk.p00001", BANK_LAW, title="1-бап. Осы Заңда пайдаланылатын негізгі ұғымдар"),
            passage("law_banks_2026.kk.p00002", DEP_TEXT, title="12-бап. Субординарлық борыш")]
    for i in range(1, 25):
        rows.append(passage(f"bcc_ar_2023.kk.p{i:05d}", rep * 6))
        rows.append(passage(f"kmg_ar_2023.kk.p{i:05d}", ("Компания өтімділік тәуекелін басқарады. Қарыз капиталы мен "
                                                       "меншікті капиталдың арақатынасы өзгерді. ") * 8))
    return rows


# ---------------------------------------------------------------- terms.py


def test_numbered_items_with_quotes_dashes_and_multiline():
    got = dict(terms.numbered_definitions(BANK_LAW))
    assert "депозиттік сертификат" in got            # «» stripped, – dash
    assert got["депозиттік сертификат"].startswith("банк шығаратын")
    assert "кредиттік тәуекел" in got                # — dash
    assert "бақылау" in got                          # multi-line item keeps its sub-paragraphs
    assert "елу пайыздан астамын" in got["бақылау"] and "жартысын сайлау" in got["бақылау"]
    assert "кредиттік тәуекел" not in got["бақылау"]


def test_numbered_item_with_bucan_ari_bracket():
    text = ("Осы Кодексте мынадай негізгі ұғымдар пайдаланылады:\n\n"
            "5) әлеуметтік аударымдарды төлеуші (бұдан әрі – төлеуші) – әлеуметтік аударымдарды төлейтін жұмыс беруші;\n\n"
            "6) жарна – төлем;\n")
    got = dict(terms.numbered_definitions(text))
    assert got["әлеуметтік аударымдарды төлеуші"] == "әлеуметтік аударымдарды төлейтін жұмыс беруші"
    assert got["жарна"] == "төлем"


def test_dep_pattern_strips_preamble_and_skips_unbounded_terms():
    got = dict(terms.dep_definitions(DEP_TEXT))
    assert "банктің субординарлық борышы" in got
    assert got["банктің субординарлық борышы"].startswith("банктің қамтамасыз етілмеген")
    # «… тауардың шығыны деп түсініледі»: nothing between деп and түсініледі, no «»: skipped
    assert not any("шығыны" in t for t in got)
    assert "қор биржасы" in got  # quoted term before «деп түсініледі» is taken


def test_extract_only_legal_sources_and_definition_articles(cfg):
    rows = terms.extract(pool(), cfg)
    assert {r["source_id"] for r in rows} == {"law_banks_2026"}
    assert all(r["term_origin"] == "legal_definition" and r["field"] == "banking" for r in rows)
    assert rows == sorted(rows, key=lambda r: (r["passage_id"], r["term_kk"]))


# ---------------------------------------------------------------- dedup, caps, queue


def term_row(term, source="bcc_ar_2023", pid=None, field="banking", origin="mined", definition=""):
    return {"term_kk": term, "definition_kk": definition, "passage_id": pid or f"{source}.kk.p00001",
            "source_id": source, "field": field, "term_origin": origin}


def test_same_term_merges_forms_but_keeps_distinct_terms():
    assert common.same_term("амортизацияланған құн", "амортизацияланған құнын")
    assert common.same_term("депозиттер", "депозиттерді")
    assert not common.same_term("бағалы қағаз", "борыштық бағалы қағаздар")
    assert not common.same_term("эмиссиялық бағалы қағаздар", "құжаттық бағалы қағаздар")


def test_group_by_stem_prefers_legal_definition():
    rows = [term_row("кредиттік тәуекел"), term_row("кредиттік тәуекелі"),
            term_row("кредиттік тәуекел", "law_banks_2026", origin="legal_definition", definition="шығын ықтималдығы")]
    g = tq.group_by_stem(rows)
    assert len(g) == 1
    assert g[0]["term_origin"] == "legal_definition" and g[0]["n_passages"] == 2


def test_reject_patterns(cfg):
    assert tq.reject_reason(term_row("банк лицензиясы"), cfg)
    assert tq.reject_reason(term_row("уәкілетті орган"), cfg)
    assert tq.reject_reason(term_row("шарт"), cfg)
    assert tq.reject_reason(term_row("медициналық-әлеуметтік сараптама", "social_code", origin="legal_definition",
                                     definition="мүгедектікті белгілеу"), cfg)
    assert tq.reject_reason(term_row("таза пайыздық маржа"), cfg) is None


def test_document_cap():
    rows = [dict(term_row(f"термин{i} сөзі", "tax_code_2026"), stem=f"t{i}", n_passages=1) for i in range(10)]
    rows += [dict(term_row("басқа ұғым", "bcc_ar_2023"), stem="b", n_passages=1)]
    kept, dropped = tq.cap_per_document(rows, 3)
    assert sum(1 for r in kept if r["source_id"] == "tax_code_2026") == 3
    assert len(dropped) == 7


def test_pick_is_stratified_and_capped():
    fields = ["banking", "insurance", "capital_markets"]
    rows = []
    for f in fields:
        for i in range(10):
            src = "tax_code_2026" if f == "banking" else f"src_{f}_{i % 3}"
            rows.append(dict(term_row(f"{f} термин {i}", src, field=f), stem=f"{f}{i}", n_passages=1))
    out = tq.pick(rows, 12, fields, 0.25, 1, "r1")
    by_field = {f: sum(1 for r in out if r["field"] == f) for f in fields}
    assert len(out) == 12
    assert by_field["banking"] == 3            # its only source is capped at 25% of 12
    assert by_field["insurance"] >= 4 and by_field["capital_markets"] >= 4
    assert out == tq.pick(rows, 12, fields, 0.25, 1, "r1")                  # deterministic


def test_task_types_follow_shares():
    tt = tq.assign_task_types(100, CFG["task_shares"], CFG["tasks_per_term"])
    assert all(len(set(t)) == len(t) and len(t) in set(CFG["tasks_per_term"]) for t in tt)
    total = sum(len(t) for t in tt)
    for name, share in CFG["task_shares"].items():
        got = sum(name in t for t in tt) / total
        assert abs(got - share) < 0.03, (name, got)


def build_pool_files(cfg):
    out = common.out_dir(cfg)
    common.write_jsonl(out / "terms_legal.jsonl", terms.extract(pool(), cfg))
    mined = [term_row("күтілетін кредиттік шығындар", pid="bcc_ar_2023.kk.p00003"),
             term_row("таза пайыздық маржа", pid="bcc_ar_2023.kk.p00004"),
             term_row("өтімділік тәуекелі", "kmg_ar_2023", pid="kmg_ar_2023.kk.p00002", field="corporate_finance_risk"),
             term_row("қарыз капиталы", "kmg_ar_2023", pid="kmg_ar_2023.kk.p00003", field="corporate_finance_risk")]
    common.write_jsonl(out / "terms_mined.jsonl", mined)


def test_queue_build_and_exclude_runs(cfg):
    build_pool_files(cfg)
    cfg["terms"]["max_doc_share"] = 0.5
    q1, stats = tq.build(cfg, tq.load_terms(cfg), pool(), "r1", 4)
    assert len(q1) == 4
    assert all(q["excerpts"] and q["task_types"] for q in q1)
    assert all(common.word_count(e["text"]) <= cfg["limits"]["excerpt_words"] for q in q1 for e in q["excerpts"])
    common.write_jsonl(common.run_dir(cfg, "r1") / "queue.jsonl", q1)
    q2, _ = tq.build(cfg, tq.load_terms(cfg), pool(), "r2", 10, exclude_runs=["r1"])
    used = {q["term_kk"] for q in q1}
    assert not used & {q["term_kk"] for q in q2}
    with pytest.raises(FileNotFoundError):
        tq.build(cfg, tq.load_terms(cfg), pool(), "r3", 2, exclude_runs=["missing-run"])


def test_excerpt_limits_and_keeps_text():
    text = " ".join(f"Сөйлем {i} қарапайым мәтін." for i in range(80)) + " Мұнда таза пайыздық маржа аталады. " + \
           " ".join(f"Соңғы {i} сөйлем." for i in range(80))
    e = common.excerpt(text, "таза пайыздық маржа", 40)
    assert "таза пайыздық маржа" in e and common.word_count(e) <= 40
    assert e in text  # whole sentences, unchanged


# ---------------------------------------------------------------- code checks


LIM = CFG["limits"]
PASSAGES = ["Банк күтілетін кредиттік шығындарға резерв құрады, өйткені қарыз алушылардың бір бөлігі "
            "міндеттемелерін уақытында орындамауы мүмкін және бұл шығындар алдын ала бағаланады, ал резервтің "
            "мөлшері әр есепті күнге қайта қаралып, пайда немесе залал құрамында танылады."]


def task(tt, q, a, t2=None):
    return {"task_type": tt, "term2_kk": t2, "question": q, "user": q, "assistant": a}


def test_checks_accept_a_good_task():
    t = task("define", "Күтілетін кредиттік шығындар деген не?",
             "Күтілетін кредиттік шығындар – қарыз алушы төлемейтін жағдайда банк болашақта жоғалтуы мүмкін соманың бағасы. "
             "Банк оны алдын ала резерв ретінде таниды.")
    errors, _ = checks.check_task(t, "күтілетін кредиттік шығындар", ["define"], [], PASSAGES, LIM)
    assert errors == []


@pytest.mark.parametrize("t,expect", [
    (task("define", "Бұл не?", "Ол банктегі ақша."), "term not in the task"),
    (task("name_term", "Күтілетін кредиттік шығындар қалай аталады?", "Бұл – күтілетін кредиттік шығындар."),
     "name_term: the question contains the term"),
    (task("distinguish", "Күтілетін кредиттік шығындар мен резервтің айырмашылығы неде?", "Біріншісі – бағалау. Екіншісі – сома.", None),
     "distinguish: no second term"),
    (task("define", "Күтілетін кредиттік шығындар деген не? A) бір B) екі", "Күтілетін кредиттік шығындар – болжам."),
     "user: lettered options"),
    (task("define", "Күтілетін кредиттік шығындар деген не?", "Күтілетін кредиттік шығындар – " + "сөз " * 130 + "."),
     "answer"),
    (task("define", "Күтілетін кредиттік шығындар деген не?",
          "Күтілетін кредиттік шығындар. Бір. Екі. Үш. Төрт. Бес."), "sentences"),
    (task("define", "Күтілетін кредиттік шығындар деген не?",
          "Күтілетін кредиттік шығындар: банк күтілетін кредиттік шығындарға резерв құрады, өйткені қарыз алушылардың бір бөлігі "
          "міндеттемелерін уақытында орындамауы мүмкін және бұл шығындар алдын ала бағаланады, ал резервтің мөлшері әр "
          "есепті күнге қайта қаралады."), "copies"),
    (task("define", "Күтілетін кредиттік шығындар деген не?", "Күтілетін кредиттік шығындар – iшкi бағалау."),
     "Latin letter inside a Cyrillic word"),
    (task("define", "Күтілетін кредиттік шығындар деген не?", "Күтілетін кредиттік шығындар – {x} сома."), "leftover brace"),
])
def test_checks_reject(t, expect):
    errors, _ = checks.check_task(t, "күтілетін кредиттік шығындар", ["define", "name_term", "distinguish"], [],
                                  PASSAGES, LIM)
    assert any(expect in e for e in errors), errors


@pytest.mark.parametrize("term,question,rejected", [
    ("банк холдингі", "Банк акцияларының көп бөлігін иеленетін заңды тұлға қалай аталады?", False),  # one generic word
    ("банк холдингі", "Банкті бақылайтын холдинг қалай аталады?", True),                          # head word
    ("мемлекеттік бюджет", "Мемлекеттің кірістері мен шығыстарының жоспары қалай аталады?", False),
    ("гудвилл", "Гудвилл қалай аталады?", True),
    ("тұрақты қаржыландыру", "Экологиялық жобаларға қаражат тартуды қаржыда не дейді?", False),       # frame word
    ("міндетті зейнетақы жарналарының салымшысы", "Зейнетақы қорында шоты бар адам қалай аталады?", False),
    ("міндетті зейнетақы жарналарының салымшысы", "Міндетті зейнетақы жарналарын төлейтін адам қалай аталады?", True),
])
def test_name_term_giveaway(term, question, rejected):
    assert checks._uses_term_words(term, question) is rejected


def test_avoided_term_not_flagged_inside_longer_word():
    _, w = checks.style_issues("Грант – қайтарымсыз қаржы.", "assistant")
    assert not any("avoided" in x for x in w)


def test_forms_balanced_and_deterministic():
    types = tq.assign_task_types(200, CFG["task_shares"], CFG["tasks_per_term"])
    forms = tq.assign_forms(types, CFG["task_forms"], 1, "r1")
    assert forms == tq.assign_forms(types, CFG["task_forms"], 1, "r1")
    for t, w in CFG["task_forms"].items():
        got = Counter(f for tt, ff in zip(types, forms) for x, f in zip(tt, ff) if x == t)
        n = sum(got.values())
        for f, share in w.items():
            assert abs(got[f] / n - share) < 0.05, (t, f, got)


def test_earlier_terms_uses_processed_terms(cfg):
    rd = common.run_dir(cfg, "old")
    common.write_jsonl(rd / "queue.jsonl", [{"term_kk": "а"}, {"term_kk": "б"}])
    assert tq.earlier_terms(rd.parent, ["old"]) == ["а", "б"]
    common.write_jsonl(rd / "term_results.jsonl", [{"term_kk": "а"}])
    assert tq.earlier_terms(rd.parent, ["old"]) == ["а"]


def test_checks_type_not_assigned_or_repeated():
    t = task("define", "Күтілетін кредиттік шығындар деген не?", "Күтілетін кредиттік шығындар – болжамды шығын.")
    assert any("not assigned" in e for e in checks.check_task(t, "күтілетін кредиттік шығындар", ["name_term"], [], [], LIM)[0])
    assert any("repeated" in e for e in checks.check_task(t, "күтілетін кредиттік шығындар", ["define"], ["define"], [], LIM)[0])


# ---------------------------------------------------------------- leak check


def test_leak_normalisation_and_scores(cfg):
    items = [{"id": "A.x", "question_kk": "Банктің бірінші деңгейдегі капиталы қалай аталады деген сұраққа жауап беріңіз?",
              "context_kk": "Мәтін үзіндісінің мазмұны мұнда болады және ол ұзақ сөйлемнен тұрады.",
              "options_kk": {"A": "Бірінші деңгейдегі капитал", "B": "Екінші деңгейдегі капитал",
                             "C": "Жарғылық капитал", "D": "Резервтік капитал"}, "key_terms_kk": ["бірінші деңгейдегі капитал"]}]
    b = leak.Benchmark(cfg, items_a=items, texts_b=[("B-1", "Банктің таза пайдасы 97 млрд теңгені құрады және өсті.")],
                       doc_texts=[])
    def ex(user, ans, wp=False):
        return {"messages": [{"role": "user", "content": user}, {"role": "assistant", "content": ans}], "with_passage": wp}
    copy_ex = ex("Банктің бірінші деңгейдегі капиталы қалай аталады деген сұраққа жауап беріңіз?", "Бірінші деңгейдегі капитал.")
    r = b.check(copy_ex)
    assert r["shared_8grams"] and r["flagged"] and r["jaccard"] > 0.5
    # numbers are masked: Track B wording with another figure still matches
    r2 = b.check(ex("Банктің таза пайдасы 125 млрд теңгені құрады және өсті. Бұл неге маңызды?", "Түсіндіріңіз."))
    assert r2["shared_8grams"]
    clean = b.check(ex("Сақтандыру сыйлықақысы деген не?", "Сақтандыру шарты бойынша төленетін ақы."))
    assert not clean["flagged"] and clean["jaccard"] < 0.2
    passage_ex = ex(f"{gen.EXCERPT_LEAD}\n«Мәтін үзіндісінің мазмұны мұнда болады және ол ұзақ сөйлемнен тұрады.»\n\nНе айтылған?", "Жауап.", True)
    assert b.check(passage_ex)["context_jaccard"] > 0.9
    pairs, hit = leak.term_overlap(["бірінші деңгейдегі капиталы", "сақтандыру сыйлықақысы"], items)
    assert pairs == [("бірінші деңгейдегі капиталы", "бірінші деңгейдегі капитал")] and hit == {"A.x"}


def test_split_user():
    u = f"{gen.EXCERPT_LEAD}\n«Бір. Екі.»\n\nСұрақ?"
    assert leak.split_user(u) == ("Бір. Екі.", "Сұрақ?")
    assert leak.split_user("Жай сұрақ?") == (None, "Жай сұрақ?")


def test_calibration_file_is_valid():
    rows = common.read_jsonl(common.dpath(CFG, "calibration"))
    ids = {json.loads(line)["id"] for line in (Path(__file__).resolve().parents[2] / "benchmark/track_a/final/items.jsonl")
           .read_text(encoding="utf-8").splitlines() if line.strip()}
    assert len(rows) == 10 and {r["track_a_id"] for r in rows} <= ids
    assert len({r["field"] for r in rows}) == 8


# ---------------------------------------------------------------- full mock runs


def write_pool(cfg, tmp_path):
    p = tmp_path / "pool.jsonl"
    common.write_jsonl(p, pool())
    return str(p)


def test_mine_terms_mock(cfg, tmp_path):
    pf = write_pool(cfg, tmp_path)
    assert mine.main(["--run", "mine-t", "--passages", "10", "--mock", "--pool", pf, "--config", _cfg_file(cfg, tmp_path)]) == 0
    rows = common.read_jsonl(Path(cfg["paths"]["out"]) / "terms_mined.jsonl")
    assert rows and all(r["term_origin"] == "mined" for r in rows)
    # sampling is stratified by source and deterministic
    sample = mine.sample_passages(pool(), 10, 1, cfg["mining"], set(cfg["legal_sources"]))
    assert {p["source_id"] for p in sample} == {"bcc_ar_2023", "kmg_ar_2023"}
    assert sample == mine.sample_passages(pool(), 10, 1, cfg["mining"], set(cfg["legal_sources"]))


def test_mine_sources_option(cfg):
    sample = mine.sample_passages(pool(), 10, 1, cfg["mining"], set(cfg["legal_sources"]), sources={"kmg_ar_2023"})
    assert len(sample) == 10 and {p["source_id"] for p in sample} == {"kmg_ar_2023"}


def test_mine_skips_passages_of_earlier_runs(cfg, tmp_path):
    pf = write_pool(cfg, tmp_path)
    cp = _cfg_file(cfg, tmp_path)
    runs = Path(cfg["paths"]["runs"])
    assert mine.main(["--run", "mine-a", "--passages", "10", "--mock", "--pool", pf, "--config", cp]) == 0
    first = mine.mined_passage_ids(runs)
    assert len(first) == 10
    # a passage that gave no terms is known only from the call log: drop its rows and it still counts
    rows = common.read_jsonl(runs / "mine-a" / "mined_terms.jsonl")
    gone = rows[0]["passage_id"]
    common.write_jsonl(runs / "mine-a" / "mined_terms.jsonl", [r for r in rows if r["passage_id"] != gone])
    assert gone in mine.mined_passage_ids(runs)
    # the next run draws only new passages, even with the same seed; a run does not skip its own
    assert mine.mined_passage_ids(runs, skip_run="mine-a") == set()
    assert mine.main(["--run", "mine-b", "--passages", "10", "--mock", "--pool", pf, "--config", cp,
                      "--sources", "bcc_ar_2023"]) == 0
    second = {r["passage_id"] for r in common.read_jsonl(runs / "mine-b" / "mined_terms.jsonl")}
    assert second and not (second & first)
    assert all(pid.startswith("bcc_ar_2023.") for pid in second)
    assert mine.main(["--run", "mine-c", "--passages", "5", "--mock", "--pool", pf, "--config", cp,
                      "--sources", "no_such_source"]) == 2


def _cfg_file(cfg, tmp_path) -> str:
    import yaml
    cpath = tmp_path / "config.yaml"
    cpath.write_text(yaml.safe_dump(cfg, allow_unicode=True), encoding="utf-8")
    return str(cpath)


def test_generate_mock_full_run(cfg, tmp_path):
    build_pool_files(cfg)
    cfg["terms"]["max_doc_share"] = 0.5
    pf = write_pool(cfg, tmp_path)
    cp = _cfg_file(cfg, tmp_path)
    assert tq.main(["--run", "m1", "--terms", "6", "--config", cp, "--pool", pf]) == 0
    queue = common.read_jsonl(Path(cfg["paths"]["runs"]) / "m1" / "queue.jsonl")
    assert gen.main(["--run", "m1", "--mock", "--config", cp, "--pool", pf]) == 0
    rd = Path(cfg["paths"]["runs"]) / "m1"
    ex = common.read_jsonl(rd / "examples.jsonl")
    rej = common.read_jsonl(rd / "rejected.jsonl")
    assert ex and (rd / "summary.md").exists() and (rd / "llm_calls.jsonl").exists()
    keys = {"id", "messages", "task_type", "with_passage", "term_kk", "term2_kk", "term_origin", "field", "source_id",
            "passage_id", "run", "split", "writer_model", "critic_model", "critic_verdict", "prompt_versions"}
    for e in ex:
        assert keys <= set(e)
        assert e["split"] is None and e["critic_verdict"] == "accept" and e["run"] == "m1"
        assert [m["role"] for m in e["messages"]] == ["user", "assistant"]
        assert e["with_passage"] == e["messages"][0]["content"].startswith(gen.EXCERPT_LEAD)
    # the mock rejects one task by code (position 3) and one by the critic (position 4)
    stages = {r["stage"] for r in rej}
    assert "code" in stages and "critic" in stages
    assert len({e["id"] for e in ex}) == len(ex)
    # rerun: everything replays, nothing new is paid, outputs are identical
    calls_before = len(common.read_jsonl(rd / "llm_calls.jsonl"))
    before = (rd / "examples.jsonl").read_bytes()
    assert gen.main(["--run", "m1", "--mock", "--config", cp, "--pool", pf]) == 0
    assert len(common.read_jsonl(rd / "llm_calls.jsonl")) == calls_before
    assert (rd / "examples.jsonl").read_bytes() == before
    assert len(queue) == 6
    # leak check marks every example
    res = leak.run(cfg, rd, bench=leak.Benchmark(cfg, items_a=[], texts_b=[], doc_texts=[]))
    assert all("leak_flagged" in e for e in res["examples"])


def test_generate_spend_stop(cfg, tmp_path):
    build_pool_files(cfg)
    cfg["terms"]["max_doc_share"] = 0.5
    cfg["generate"]["term_reserve_usd"] = 0.0015   # mock calls cost $0.001 each, two per term
    cfg["generate"]["jobs"] = 1
    pf = write_pool(cfg, tmp_path)
    cp = _cfg_file(cfg, tmp_path)
    assert tq.main(["--run", "m2", "--terms", "6", "--config", cp, "--pool", pf]) == 0
    assert gen.main(["--run", "m2", "--mock", "--max-spend", "0.005", "--config", cp, "--pool", pf]) == 0
    rd = Path(cfg["paths"]["runs"]) / "m2"
    calls = [c for c in common.read_jsonl(rd / "llm_calls.jsonl") if not c.get("replayed")]
    spent = sum(c.get("cost") or 0 for c in calls)
    assert spent <= 0.005 + 1e-9
    results = common.read_jsonl(rd / "term_results.jsonl")
    assert 0 < len(results) < 6
    assert "spend cap" in (rd / "summary.md").read_text(encoding="utf-8")


def test_paid_run_needs_max_spend(cfg, tmp_path, capsys):
    build_pool_files(cfg)
    cfg["terms"]["max_doc_share"] = 0.5
    pf = write_pool(cfg, tmp_path)
    cp = _cfg_file(cfg, tmp_path)
    tq.main(["--run", "m3", "--terms", "2", "--config", cp, "--pool", pf])
    assert gen.main(["--run", "m3", "--config", cp, "--pool", pf]) == 2
    assert mine.main(["--run", "mine-x", "--passages", "3", "--config", cp, "--pool", pf]) == 2


@pytest.mark.parametrize("term,why", [
    ("RASK", "latin letters"),
    ("P&A операциясы", "latin letters"),
    ("банктің ірі қатысушылары мен банк холдингтері", "same word twice"),
    ("лизингтік мәмілелер лизинг", "pattern"),
    ("активтер мен міндеттемелерді тану мен өлшеу", None),       # «мен» twice is a conjunction
    ("салықтық мониторингте тұрған салық төлеуші", None),       # салықтық ≠ салық: kept
])
def test_reject_latin_and_run_together(term, why):
    got = tq.reject_reason(term_row(term), CFG)
    assert (got is None) if why is None else (got or "").startswith(why), got


def test_names_excluded():
    assert common.names_excluded("2023 жылы Отбасы банкі арқылы қарыз берілді.", "baiterek_ar_2023", CFG) == "Отбасы банк"
    assert common.names_excluded("салымшы өз қаражатын БЖЗҚ-ға аударған жағдайда", "kdif_ar_2021", CFG) == "БЖЗҚ"
    assert common.names_excluded("ҚМГ операциялық үлесін (ҚТО-ны қоспағанда)", "kmg_ar_2024", CFG) == "ҚТО"
    assert common.names_excluded("бірыңғай жинақтаушы зейнетақы қоры", "social_code", CFG) is None  # the law's own text
    assert common.names_excluded("Көп балалы отбасыларға көмек көрсетіледі.", "nbk_fsr_2025", CFG) is None
    assert common.names_excluded("ҚТОҒАН емес", "x", CFG) is None


def test_support_passage_skips_excluded_names():
    ps = tq.PassageStems([passage("a.kk.p00001", "Таза пайыздық маржа өсті."),
                          passage("b.kk.p00001", "Отбасы банкі бойынша таза пайыздық маржа өсті."),
                          passage("c.kk.p00001", "Таза пайыздық маржа тұрақты.")])
    row = {**term_row("таза пайыздық маржа", "a", pid="a.kk.p00001"), "stem": "таза", "found_in": ["b.kk.p00001", "c.kk.p00001"]}
    assert tq.support_passages(row, ps, 1, CFG) == ["a.kk.p00001", "c.kk.p00001"]


def test_leak_check_flags_excluded_name_in_excerpt():
    bench = leak.Benchmark(CFG, items_a=[], texts_b=[], doc_texts=[])
    ex = {"messages": [{"role": "user", "content": f"{common.EXCERPT_LEAD}\n«2023 жылы Отбасы банкі арқылы қарыз берілді.»\n\nНеге?"},
                       {"role": "assistant", "content": "Себебі."}], "excerpt_passage_id": "baiterek_ar_2023.kk.p00043"}
    assert any("excluded organisation" in r for r in bench.check(ex)["reasons"])


# ---------------------------------------------------------------- whole-term matching (after batch-02)


@pytest.mark.parametrize("term,text,ok", [
    ("сақтандыру агенті", "16) сақтандыру агенті – тізілімге енген тұлға;", True),
    ("сақтандыру агенті", "сақтандыру ұйымының басшы қызметкері;", False),           # half the words only
    ("қаржыландыру көлемі", "Қаржы компанияларына берілген кредит көлемі өсті.", False),  # «қаржы» is no prefix match
    ("номиналды құн", "акцияның номиналды құны 100 теңге", True),                       # 3-letter stem, inflected
    ("валюталық жұп", "валюталық жұптар бойынша сауда", True),
    ("ішкі кредиттік рейтинг", "банктің ішкі кредиттік рейтингісінің деңгейі", True),   # final г ~ к
    ("эмиссиялық бағалы қағаздарды орналастыру", "орналастырылатын эмиссиялық бағалы қағаздар", True),
    ("іс-қимыл журналдары", "пайдаланушылардың іс-қимыл журналдары сақталады", True),   # hyphenated word
    ("банктің ірі қатысушылары мен банк холдингтері", "банктің ірі қатысушылары және банк холдингтері", True),
    ("сақтандыру төлемі", "сақтандыру өтемақыларын төлеудің тәуекелі", False),
])
def test_full_term_in_text(term, text, ok):
    assert common.full_term_in_text(term, text) is ok


ARTICLE = ("11) сенімгерлік басқару шарты – сақтандыру ұйымы арасында жасалған шарт. "
           + " ".join(f"{i}) басқа ұғым – сақтандыру нарығындағы қарапайым мәтін." for i in range(12, 16))
           + " 16) сақтандыру агенті – сақтандыру агенттерінің тізіліміне енген жеке тұлға. "
           + " ".join(f"{i}) соңғы ұғым – мәтін." for i in range(17, 60)))


def test_excerpt_centres_on_the_sentence_with_the_whole_term():
    e = common.excerpt(ARTICLE, "сақтандыру агенті", 40)
    assert "16) сақтандыру агенті" in e and common.word_count(e) <= 40
    # the old half-match picked item 11, the first sentence with «сақтандыру»
    assert common.term_in_text("сақтандыру агенті", "11) сенімгерлік басқару шарты – сақтандыру ұйымы арасында жасалған шарт.")


def test_miner_check_needs_the_whole_term():
    text = "Қор депозиттерге кепілдік беру жүйесінің жұмыс істеуін қамтамасыз етеді."
    assert mine.check_term("агент банк", text, 6) == "not in passage"
    assert mine.check_term("депозиттерге кепілдік беру жүйесі", text, 6) is None


def test_queue_drops_term_whose_own_passage_lacks_it(cfg):
    build_pool_files(cfg)
    cfg["terms"]["max_doc_share"] = 0.5
    out = common.out_dir(cfg)
    rows = common.read_jsonl(out / "terms_mined.jsonl")
    # mined from a passage that has «маржа» but not «пайыздық маржа тәуекелі» in full
    rows.append(term_row("пайыздық маржа тәуекелі", pid="bcc_ar_2023.kk.p00005"))
    common.write_jsonl(out / "terms_mined.jsonl", rows)
    q, stats = tq.build(cfg, tq.load_terms(cfg), pool(), "r1", 50)
    assert "пайыздық маржа тәуекелі" not in {x["term_kk"] for x in q}
    assert stats["dropped_term_not_in_passage"] >= 1
    for x in q:  # every excerpt 1 shows the whole term
        assert common.full_term_in_text(x["term_kk"], x["excerpts"][0]["text"])


def test_same_concept_groups_fold_terms(cfg):
    cfg["terms"]["same_concept"] = [["базистік пункт", "базистік тармақ"],
                                    ["кепілдік берілген өтем", "кепілді өтем", "өтем төлеу"]]
    concepts = tq.concept_groups(cfg)
    rows = [{"term_kk": t, "term_origin": "mined", "n_passages": 1, "stem": common.stem_key(t)}
            for t in ["базистік пункт", "базистік тармақ", "кепілді өтем", "өтем төлеу", "ақша массасы"]]
    kept, dropped = tq.dedup_roots(rows, concepts)
    kept_terms = {r["term_kk"] for r in kept}
    assert len(kept) == 3 and len(dropped) == 2 and "ақша массасы" in kept_terms
    assert len(kept_terms & {"базистік пункт", "базистік тармақ"}) == 1   # one term per group
    assert len(kept_terms & {"кепілді өтем", "өтем төлеу"}) == 1
    # a group's term used in an earlier run excludes the other forms
    later = [{"term_kk": "кепілдік берілген өтем", "stem": "x"}, {"term_kk": "ақша массасы", "stem": "y"}]
    left, gone = tq.exclude(later, ["кепілді өтем"], concepts)
    assert [r["term_kk"] for r in left] == ["ақша массасы"] and len(gone) == 1


def test_leak_check_flags_excerpt_without_the_term():
    bench = leak.Benchmark(CFG, items_a=[], texts_b=[], doc_texts=[])
    ex = {"term_kk": "сақтандыру агенті", "excerpt_passage_id": "law_insurance_activity.kk.p00006",
          "messages": [{"role": "user", "content": f"{common.EXCERPT_LEAD}\n«12) мінсіз іскерлік бедел – сақтандыру ұйымының басшысына қойылатын талап.»\n\nНені білдіреді?"},
                       {"role": "assistant", "content": "Мұнда."}]}
    assert "excerpt lacks the term" in bench.check(ex)["reasons"]
    ex["messages"][0]["content"] = f"{common.EXCERPT_LEAD}\n«16) сақтандыру агенті – тізілімге енген тұлға.»\n\nНені білдіреді?"
    assert "excerpt lacks the term" not in bench.check(ex)["reasons"]
    # each word somewhere but never together is flagged too (dataset1 audit: «жеке тұлға», C1/C2)
    ex["term_kk"] = "жеке тұлға"
    ex["messages"][0]["content"] = (f"{common.EXCERPT_LEAD}\n«Жеке кредиттік тарих беріледі. Мұнда АХҚО органына "
                                    f"тиесілі заңды тұлға аталады.»\n\nНені білдіреді?")
    assert "excerpt lacks the term" in bench.check(ex)["reasons"]
    ex["messages"][0]["content"] = f"{common.EXCERPT_LEAD}\n«Жеке тұлғаның кірісі салынады.»\n\nНені білдіреді?"
    assert "excerpt lacks the term" not in bench.check(ex)["reasons"]


@pytest.mark.parametrize("term, text, ok", [
    ("жеке тұлға", "Бұл жеке тұлғаның кірісі.", True),
    ("жеке тұлға", "жеке кәсіпкер және басқа да ұйымдар мен заңды тұлға", False),
    ("банк холдингі", "банк холдингі – заңды тұлға", True),
    ("банк холдингі", "банк операцияларын жүзеге асыратын ұйым мен оның ірі қатысушысы болып табылатын холдингі", False),
    ("валюта бағамы тәуекелі", "валюта бағамы бойынша тәуекелі", True),  # one word between: within slack
])
def test_term_phrase_in(term, text, ok):
    assert common.term_phrase_in(term, text) is ok


# ---------------------------------------------------------------- build.py (final build)


build = _load("d1_build", "build.py")


def _ex(run: str, term_id: str, k: int, field: str, n: int, task_type: str = "define") -> dict:
    """A clean example whose question + answer differ from every other example's (seeded word mix)."""
    rng = common.seeded(7, run, term_id, k)
    word = lambda: "".join(rng.choice("абвгдежзиклмнопрстуфхқңғүұөәі") for _ in range(7))  # noqa: E731
    q = " ".join(word() for _ in range(10)) + "?"
    a = " ".join(word() for _ in range(15)) + "."
    return {"id": f"d1.{term_id}.t{k}.{task_type}", "term_id": term_id, "run": run, "field": field,
            "messages": [{"role": "user", "content": q}, {"role": "assistant", "content": a}],
            "task_type": task_type, "task_form": None, "with_passage": False, "term_kk": f"термин {n}",
            "term2_kk": None, "term_origin": "mined", "source_id": "bcc_ar_2023", "passage_id": "bcc_ar_2023.kk.p00001",
            "support_passage_ids": [], "excerpt_passage_id": None, "split": None, "writer_model": "w",
            "writer_reasoning": {"effort": "medium"}, "critic_model": "c", "critic_verdict": "accept",
            "critic_reason": "ok", "warnings": [], "prompt_versions": {"writer": "writer_v3", "critic": "critic_v2"},
            "leak_flagged": False}


def _write_run(cfg: dict, run: str, rows: list[dict]) -> None:
    rd = Path(cfg["paths"]["runs"]) / run
    rd.mkdir(parents=True, exist_ok=True)
    common.write_jsonl(rd / "examples.jsonl", rows)


def _build_cfg(cfg: dict, runs: list[str], drop_ids=None) -> dict:
    cfg["build"] = {"runs": runs, "dev_share": 0.05, "drop_ids": drop_ids or []}
    return cfg


EMPTY_BENCH = lambda c: leak.Benchmark(c, items_a=[], texts_b=[], doc_texts=[])  # noqa: E731


def _two_runs(cfg: dict) -> None:
    n = 0
    for run, n_terms in (("r1", 40), ("r2", 50)):
        rows = []
        for t in range(n_terms):
            n += 1
            field = ("banking", "insurance", "pensions_social")[t % 3]
            rows += [_ex(run, f"{run}.term{t:03d}", k, field, n) for k in (1, 2, 3)]
        _write_run(cfg, run, rows)


def test_build_split_is_by_term_and_stratified(cfg):
    _two_runs(_build_cfg(cfg, ["r1", "r2"]))
    res = build.build(cfg, bench=EMPTY_BENCH(cfg))
    recs = res["files"]["dataset1.jsonl"]
    assert len(recs) == 270 and not res["xdups"] and not res["hand"]
    splits = {}
    for r in recs:
        assert splits.setdefault(r["term_id"], r["split"]) == r["split"]  # one term, one split
        assert list(r) == build.RECORD_KEYS
    for field in ("banking", "insurance", "pensions_social"):
        n_f = sum(1 for r in recs if r["field"] == field)
        dev_f = sum(1 for r in recs if r["field"] == field and r["split"] == "dev")
        assert 0 < dev_f <= 0.05 * n_f and 0.05 * n_f - dev_f < 3  # never over 5%, short by less than a term
        train_f, train_n = n_f - dev_f, sum(1 for r in recs if r["split"] == "train")
        assert train_f / train_n >= n_f / len(recs) - 0.01  # train keeps the field's share
    assert [r["id"] for r in recs] == sorted(r["id"] for r in recs)
    assert len(res["files"]["train.jsonl"]) + len(res["files"]["dev.jsonl"]) == 270


def test_build_drop_list_and_leak_flags(cfg):
    _two_runs(_build_cfg(cfg, ["r1", "r2"], [{"id": "d1.r2.term007.t2.define", "reason": "test"}]))
    rd = Path(cfg["paths"]["runs"]) / "r1"
    rows = common.read_jsonl(rd / "examples.jsonl")
    # an excerpt task whose excerpt lacks the term is flagged by the fresh leak check and left out
    rows[0]["messages"][0]["content"] = f"{common.EXCERPT_LEAD}\n«Банк резерв құрады.»\n\nНені білдіреді?"
    rows[0]["with_passage"], rows[0]["term_kk"] = True, "субординарлық борыш"
    common.write_jsonl(rd / "examples.jsonl", rows)
    res = build.build(cfg, bench=EMPTY_BENCH(cfg))
    ids = {r["id"] for r in res["files"]["dataset1.jsonl"]}
    assert "d1.r2.term007.t2.define" not in ids and [e["id"] for e in res["hand"]] == ["d1.r2.term007.t2.define"]
    assert rows[0]["id"] not in ids and [e["id"] for e in res["flagged"]] == [rows[0]["id"]]
    assert [m["id"] for m in res["mismatch"]] == [rows[0]["id"]]  # stored False, now flagged
    assert len(ids) == 270 - 2
    # a drop id that the leak check already left out is listed, not an error
    cfg["build"]["drop_ids"] = [rows[0]["id"]]
    res = build.build(cfg, bench=EMPTY_BENCH(cfg))
    assert res["hand_gone"] == [rows[0]["id"]] and not res["hand"] and len(res["final"]) == 270 - 1
    # a drop id found in no run stops the build
    cfg["build"]["drop_ids"] = ["d1.nowhere.t1.define"]
    with pytest.raises(SystemExit):
        build.build(cfg, bench=EMPTY_BENCH(cfg))


def _concept_rows() -> list[dict]:
    """60 terms in two fields; terms 0-3 are one same_concept group, terms 10 and 11 share a stem key."""
    rows = []
    for t in range(60):
        field = ("insurance", "banking")[t % 2]
        name = {0: "кепілдік берілген өтем", 1: "кепілді өтем", 2: "өтем төлеу", 3: "кепілдікті өтеу",
                10: "резервтік актив", 11: "резервтік активтер"}.get(t, f"термин {chr(1072 + t % 30)}{t:02d}")
        for k in (1, 2, 3):
            e = _ex("r1", f"r1.term{t:03d}", k, field, t)
            e["term_kk"] = name
            rows.append(e)
    rows[0]["field"] = "banking"  # a unit may touch two fields
    return rows


def test_concept_units_join_groups_and_stems():
    groups = [["кепілдік берілген өтем", "кепілді өтем", "өтем төлеу", "кепілдікті өтеу"]]
    unit = build.concept_units(_concept_rows(), groups)
    assert len({unit[f"r1.term{t:03d}"] for t in range(4)}) == 1
    assert unit["r1.term010"] == unit["r1.term011"] == "r1.term010"
    assert len(set(unit.values())) == 60 - 3 - 1


@pytest.mark.parametrize("seed", [20261218, 1, 2, 3, 4, 5, 6, 7])
def test_split_keeps_each_concept_in_one_split(seed):
    groups = [["кепілдік берілген өтем", "кепілді өтем", "өтем төлеу", "кепілдікті өтеу"]]
    rows = _concept_rows()
    split = build.split_by_concept(rows, seed, 0.10, groups)
    unit = build.concept_units(rows, groups)
    by_unit = defaultdict(set)
    for t, u in unit.items():
        by_unit[u].add(split[t])
    assert all(len(s) == 1 for s in by_unit.values())  # no concept group in both train and dev
    for field in ("insurance", "banking"):
        n = sum(1 for e in rows if e["field"] == field)
        dev = sum(1 for e in rows if e["field"] == field and split[e["term_id"]] == "dev")
        assert 0 < dev <= 0.10 * n
    assert split == build.split_by_concept(list(reversed(rows)), seed, 0.10, groups)  # order-free


def test_split_without_groups_is_the_split_by_term():
    rows = []
    for t in range(40):
        rows += [_ex("r1", f"r1.term{t:03d}", k, ("banking", "insurance")[t % 2], t) for k in (1, 2, 3)]
    for e in rows:
        e["term_kk"] = f"термин {e['term_id'][-3:]}"  # distinct stem keys: one term per unit
    split = build.split_by_concept(rows, 20261218, 0.05)
    old = {}
    for field in ("banking", "insurance"):
        terms = sorted({e["term_id"] for e in rows if e["field"] == field})
        common.seeded(20261218, "split", field).shuffle(terms)
        dev = 0
        for t in terms:
            old[t] = "dev" if dev + 3 <= 0.05 * 60 + 1e-9 else "train"
            dev += 3 if old[t] == "dev" else 0
    assert split == old


def test_built_dataset1_has_no_concept_in_both_splits():
    """The committed config's groups on the built file, when there is one (out/ is gitignored)."""
    path = common.DATASETS / CFG["paths"]["out"] / "dataset1.jsonl"
    if not path.exists():
        pytest.skip("no built dataset1 (run dataset1/build.py)")
    rows = common.read_jsonl(path)
    unit = build.concept_units(rows, CFG["terms"]["same_concept"])
    by_unit = defaultdict(set)
    for r in rows:
        by_unit[unit[r["term_id"]]].add(r["split"])
    assert [u for u, s in by_unit.items() if len(s) > 1] == []


def test_build_cross_run_dedup_keeps_the_earlier_example(cfg):
    _two_runs(cfg)
    r1 = common.read_jsonl(Path(cfg["paths"]["runs"]) / "r1" / "examples.jsonl")
    rd2 = Path(cfg["paths"]["runs"]) / "r2"
    r2 = common.read_jsonl(rd2 / "examples.jsonl")
    r2[5]["messages"] = copy.deepcopy(r1[4]["messages"])  # same question and answer as an r1 example
    common.write_jsonl(rd2 / "examples.jsonl", r2)
    res = build.build(_build_cfg(cfg, ["r1", "r2"]), bench=EMPTY_BENCH(cfg))
    ids = {r["id"] for r in res["files"]["dataset1.jsonl"]}
    assert r1[4]["id"] in ids and r2[5]["id"] not in ids
    assert [d["id"] for d in res["xdups"]] == [r2[5]["id"]]
    # the run order decides: with r2 first, the r2 example is kept
    res = build.build(_build_cfg(cfg, ["r2", "r1"]), bench=EMPTY_BENCH(cfg))
    ids = {r["id"] for r in res["files"]["dataset1.jsonl"]}
    assert r2[5]["id"] in ids and r1[4]["id"] not in ids


def test_build_is_byte_identical_across_hash_seeds(cfg, tmp_path):
    import os
    import subprocess
    _two_runs(_build_cfg(cfg, ["r1", "r2"], ["d1.r1.term003.t1.define"]))
    cp = _cfg_file(cfg, tmp_path)
    script = (
        "import sys; from pathlib import Path; sys.path.insert(0, sys.argv[1]);"
        "import build, common;"
        "cfg = common.load_config(sys.argv[2]);"
        "lk = build.leak_mod();"
        "build.build(cfg, bench=lk.Benchmark(cfg, items_a=[], texts_b=[], doc_texts=[]), out=Path(sys.argv[3]))"
    )
    files = []
    for seed in ("1", "4242"):
        out = tmp_path / f"out{seed}"
        env = {**os.environ, "PYTHONHASHSEED": seed}
        subprocess.run([sys.executable, "-c", script, str(build.HERE), cp, str(out)], check=True, env=env,
                       cwd=str(build.DATASETS))
        files.append({n: (out / n).read_bytes() for n in build.FILES})
    assert files[0] == files[1]
    assert files[0]["dataset1.jsonl"].count(b"\n") == 269 and files[0]["dev.jsonl"]


# ---------------------------------------------------------------- rejudge.py and build.rejudge


rejudge = _load("d1_rejudge", "rejudge.py")


def _write_verdicts(cfg: dict, run: str, prompt: str, ids: list[str], reject: set[str]) -> None:
    rows = [{"id": i, "verdict": "reject" if i in reject else "accept", "code": "WRONG_ANSWER" if i in reject else None,
             "reason": "test"} for i in ids]
    common.write_jsonl(Path(cfg["paths"]["runs"]) / run / f"rejudge-{prompt}" / "verdicts.jsonl", rows)


def test_build_rejudge_drops_rejected_ids(cfg):
    _two_runs(_build_cfg(cfg, ["r1", "r2"]))
    rd = Path(cfg["paths"]["runs"]) / "r1"
    rows = common.read_jsonl(rd / "examples.jsonl")
    for e in rows:
        e["prompt_versions"] = {"writer": "writer_v1", "critic": "critic_v1"}
    common.write_jsonl(rd / "examples.jsonl", rows)
    bad = {rows[1]["id"], rows[7]["id"]}
    _write_verdicts(cfg, "r1", "critic_v2", [e["id"] for e in rows], bad)
    cfg["build"]["rejudge"] = {"r1": "critic_v2"}
    res = build.build(cfg, bench=EMPTY_BENCH(cfg))
    recs = res["files"]["dataset1.jsonl"]
    assert len(recs) == 270 - 2 and not bad & {r["id"] for r in recs}
    assert {e["id"] for e in res["rejudged"]} == bad and res["rejudge_info"]["r1"]["judged"] == 120
    assert {r["prompt_versions"]["critic"] for r in recs if r["run"] == "r1"} == {"critic_v1+critic_v2"}
    assert {r["prompt_versions"]["critic"] for r in recs if r["run"] == "r2"} == {"critic_v2"}
    # the stored run files keep their own critic version
    assert {e["prompt_versions"]["critic"] for e in common.read_jsonl(rd / "examples.jsonl")} == {"critic_v1"}


def test_build_rejudge_needs_a_complete_verdicts_file(cfg):
    _two_runs(_build_cfg(cfg, ["r1", "r2"]))
    cfg["build"]["rejudge"] = {"r1": "critic_v2"}
    with pytest.raises(SystemExit, match="missing"):
        build.build(cfg, bench=EMPTY_BENCH(cfg))
    rows = common.read_jsonl(Path(cfg["paths"]["runs"]) / "r1" / "examples.jsonl")
    _write_verdicts(cfg, "r1", "critic_v2", [e["id"] for e in rows[:-1]], set())  # one clean example not judged
    with pytest.raises(SystemExit, match="covers 119 of 120"):
        build.build(cfg, bench=EMPTY_BENCH(cfg))


def _mock_run(cfg, tmp_path, run: str) -> tuple[str, Path]:
    build_pool_files(cfg)
    cfg["terms"]["max_doc_share"] = 0.5
    pf = write_pool(cfg, tmp_path)
    cp = _cfg_file(cfg, tmp_path)
    assert tq.main(["--run", run, "--terms", "6", "--config", cp, "--pool", pf]) == 0
    assert gen.main(["--run", run, "--mock", "--config", cp, "--pool", pf]) == 0
    return cp, Path(cfg["paths"]["runs"]) / run


def test_rejudge_mock_writes_a_verdict_per_example(cfg, tmp_path):
    cp, rd = _mock_run(cfg, tmp_path, "m1")
    before = {p.name: p.read_bytes() for p in rd.iterdir() if p.is_file()}
    ex = common.read_jsonl(rd / "examples.jsonl")
    assert rejudge.main(["--run", "m1", "--prompt", "critic_v2", "--mock", "--config", cp], bench=EMPTY_BENCH(cfg)) == 0
    out = rd / "rejudge-critic_v2-mock"
    vs = common.read_jsonl(out / "verdicts.jsonl")
    assert sorted(v["id"] for v in vs) == sorted(e["id"] for e in ex)
    assert {"id", "verdict", "code", "reason"} <= set(vs[0])
    assert all((v["code"] is None) == (v["verdict"] == "accept") for v in vs)
    calls = [c for c in common.read_jsonl(out / "llm_calls.jsonl") if "tokens" in c]
    assert {c["role"] for c in calls} == {"critic"} and {c["prompt_version"] for c in calls} == {"critic_v2"}
    assert len(calls) == len({e["term_id"] for e in ex})
    # the critic saw the bare question: no excerpt lead in a task's user line
    users = calls[0]["request"]["messages"][1]["content"]
    assert gen.EXCERPT_LEAD not in users
    # nothing else in the run folder changed
    assert {p.name: p.read_bytes() for p in rd.iterdir() if p.is_file()} == before
    # a disagreement between the writer log and examples.jsonl stops it
    ex[0]["messages"][1]["content"] += " Өзгертілді."
    common.write_jsonl(rd / "examples.jsonl", ex)
    with pytest.raises(SystemExit, match="disagree"):
        rejudge.main(["--run", "m1", "--prompt", "critic_v2", "--dry-run", "--config", cp], bench=EMPTY_BENCH(cfg))


def test_rejudge_stops_at_its_cap(cfg, tmp_path):
    cp, rd = _mock_run(cfg, tmp_path, "m2")
    n_terms = len({e["term_id"] for e in common.read_jsonl(rd / "examples.jsonl")})
    # mock calls cost $0.001; the reserve is 3 x the config estimate (~$0.0008)
    assert rejudge.main(["--run", "m2", "--prompt", "critic_v2", "--mock", "--max-spend", "0.003", "--config", cp],
                        bench=EMPTY_BENCH(cfg)) == 1
    out = rd / "rejudge-critic_v2-mock"
    paid = [c for c in common.read_jsonl(out / "llm_calls.jsonl") if "tokens" in c and not c.get("replayed")]
    assert sum(c["cost"] for c in paid) <= 0.003 + 1e-9
    vs = common.read_jsonl(out / "verdicts.jsonl")
    assert 0 < len({v["term_id"] for v in vs}) < n_terms
    assert rejudge.main(["--run", "m2", "--prompt", "critic_v2", "--config", cp], bench=EMPTY_BENCH(cfg)) == 2  # paid needs a cap
