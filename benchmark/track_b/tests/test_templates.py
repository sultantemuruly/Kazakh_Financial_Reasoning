"""Template, rendering, QA-check and generation tests (style guide §4 and §8)."""

import random
from collections import Counter

import pytest

import checks
import generate as g
from rules import CONSTRAINTS, DERIVE
from solvers import CONSTANTS, SOLVERS

TEMPLATES, NEW_TERMS = g.load_templates()
IDS = [t["id"] for t in TEMPLATES]


@pytest.fixture(scope="module")
def generated():
    return g.generate(g.TOTAL, g.BASE_SEED, TEMPLATES, NEW_TERMS)


def test_templates_pass_template_checks():
    assert g.validate_templates(TEMPLATES) == []


def test_template_coverage():
    by_topic = Counter(t["topic"] for t in TEMPLATES)
    assert set(by_topic) == set(g.TOPICS)
    for tp in g.TOPICS:
        diffs = {t["difficulty"] for t in TEMPLATES if t["topic"] == tp}
        assert diffs == {"easy", "medium", "hard"}, tp
    assert {"npv_3_years", "npv_4_years", "npv_5_years"} <= set(IDS)  # §4.6


def test_yaml_constraints_match_rules():
    for t in TEMPLATES:
        in_code = [desc for desc, _ in CONSTRAINTS.get(t["id"], [])]
        assert t["constraints"] == in_code, t["id"]
    assert set(CONSTRAINTS) <= set(IDS)


def test_yaml_derived_match_rules():
    rng = random.Random(0)
    for t in TEMPLATES:
        values, _ = g.sample_values(t, rng)
        produced = set(DERIVE[t["id"]](values)) if t["id"] in DERIVE else set()
        assert produced == set(t["derived"]), t["id"]


@pytest.mark.parametrize("tid", IDS)
@pytest.mark.parametrize("frac", [0.0, 1 / 3, 2 / 3, 1.0])
def test_wordings_render_at_min_max_and_middle(tid, frac):
    t = next(t for t in TEMPLATES if t["id"] == tid)
    sampled = {n: g.grid_value(s, int((g.grid_size(s) - 1) * frac + 0.5)) for n, s in t["variables"].items()}
    values = g.with_derived(t, sampled)
    for w in t["wordings"]:
        text = g.render(t, w, values)
        assert "{" not in text and "}" not in text
        assert checks.render_errors(text) == []


@pytest.mark.parametrize("tid", IDS)
def test_all_wordings_same_problem_and_answer(tid):
    """Every wording shows the same inputs, so the solver gives every wording the same answer."""
    t = next(t for t in TEMPLATES if t["id"] == tid)
    rng = random.Random(tid)
    for _ in range(5):
        values, _ = g.sample_values(t, rng)
        params = g.shown_params(t, values)
        answers = set()
        for w in t["wordings"]:
            text = g.render(t, w, values)
            for name in params:
                spec = t["variables"].get(name, {})
                shown = (
                    spec["labels"][values[name]]
                    if "labels" in spec
                    else g.format_number(values[name], g.var_decimals(t, name, values[name]))
                )
                assert shown in text, (tid, name, shown)
            for name in checks.placeholders(w) & set(CONSTANTS):
                assert f"{CONSTANTS[name]}%" in text
            answers.add(SOLVERS[t["solver"]](params)[0])
        assert len(answers) == 1


def test_generation_balance(generated):
    items, stats = generated
    assert len(items) == g.TOTAL
    topics = Counter(i["topic"] for i in items)
    assert set(topics) == set(g.TOPICS)
    assert all(40 <= n <= 45 for n in topics.values()), topics
    diff = Counter(i["difficulty"] for i in items)
    for d, share in g.DIFFICULTY_SHARE.items():
        assert abs(diff[d] / len(items) - share) <= 0.03, diff
    per_template = Counter(i["template_id"] for i in items)
    assert max(per_template.values()) <= g.TOTAL * g.MAX_TEMPLATE_SHARE
    assert len({(i["template_id"], i["question"]) for i in items}) == len(items)


def test_generated_items_are_clean(generated):
    items, _ = generated
    for i in items:
        t = next(t for t in TEMPLATES if t["id"] == i["template_id"])
        assert checks.render_errors(i["question"]) == []
        assert checks.rounding_errors(i["question"], i["round"]) == []
        assert checks.unit_errors(i["question"], i["unit"]) == []
        assert checks.avoid_errors(i["question"]) == []
        assert i["tolerance"] == g.tolerance_for(i["round"])
        assert i["answer_numeric"] == SOLVERS[t["solver"]](i["params"])[0]
        assert i["answer"] == g.format_answer(i["answer_numeric"], i["round"], i["unit"])
        assert i["split"] is None


def test_generation_is_reproducible(tmp_path):
    a, b = tmp_path / "a.jsonl", tmp_path / "b.jsonl"
    g.main(["--out", str(a)])
    g.main(["--out", str(b)])
    assert a.read_bytes() == b.read_bytes()
    c = tmp_path / "c.jsonl"
    g.main(["--out", str(c), "--seed", "1"])
    assert c.read_bytes() != a.read_bytes()


# ---------------------------------------------------------------- the §8 checks themselves


def test_check_latin_inside_cyrillic():
    assert checks.render_errors("ішкі кірістілік нормасы") == []
    assert checks.render_errors("iшкi кірістілік нормасы")  # Latin i
    assert checks.render_errors("Halyk Bank-тің EBITDA-ны") == []


def test_check_number_format():
    assert checks.render_errors("17.1%")
    assert checks.render_errors("5000 теңге")
    assert checks.render_errors("5 000 теңге, 17,1%, 2025 жылы") == []


def test_check_placeholder_suffix():
    t = {**TEMPLATES[0], "paraphrase_wordings": [1]}
    base = "Банктің бір жылдағы таза пайдасы {net_income} млрд теңге, капиталы {equity} млрд теңге. ROE қанша пайызды құрайды? Жауапты ондық үлеске дейін дөңгелектеңіз."
    ok = [base, base.replace("ROE қанша", "Таза пайданың капиталға қатынасы қанша")]
    assert checks.template_errors({**t, "wordings": ok}, {"roe": 1}, CONSTANTS) == []
    bad = [base, base.replace("{equity} млрд теңге.", "{equity}-ға тең.")]
    assert any("suffix" in e for e in checks.template_errors({**t, "wordings": bad}, {"roe": 1}, CONSTANTS))
    assert not checks.PLACEHOLDER_SUFFIX.search("{rate}%-ға")
    m = checks.PLACEHOLDER_SUFFIX.search("{k}-жылы")
    assert m and m.group(1).startswith(checks.ORDINAL_UNITS)


def test_check_rounding_sentence_and_unit():
    q = "ROE-ді есептеңіз. Жауапты пайызбен беріп, ондық үлеске дейін дөңгелектеңіз."
    assert checks.rounding_errors(q, 1) == []
    assert checks.rounding_errors(q, 2)
    assert checks.rounding_errors("ROE-ді есептеңіз.", 1)
    assert checks.unit_errors(q, "%") == []
    assert checks.unit_errors("ROE-ді есептеңіз. Жауапты ондық үлеске дейін дөңгелектеңіз.", "%")
    assert checks.unit_errors("Жауапты млн теңгемен беріп, жүздік үлеске дейін дөңгелектеңіз.", "теңге")


def test_check_avoid_terms():
    assert checks.avoid_errors("Проценттік ставка 15%.")
    assert checks.avoid_errors("жылдық тиімді сыйақы мөлшерлемесін (ЖТСМ) есептеңіз")
    assert checks.avoid_errors("жабдықтың баланстық құны") == []


def test_check_answer_in_question():
    assert checks.answer_in_question("ROE 15,0% болды", 15.0, 1)
    assert not checks.answer_in_question("капитал 115,07 млрд", 15.07, 2)


def test_check_warnings():
    w = checks.warnings_for("Банк кредит берді, несие сомасы үлкен.", NEW_TERMS, paraphrase=True)
    kinds = {x.split(":")[0] for x in w}
    assert {"paraphrase", "acceptable_term", "two_names_one_concept"} <= kinds
