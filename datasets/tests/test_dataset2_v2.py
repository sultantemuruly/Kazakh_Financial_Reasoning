"""dataset2 v2: calculator steps on top of the v1 questions."""

from __future__ import annotations

import re

import pytest

import generate as v1
import generate_v2 as v2
from calculator import calculate, show
from style import check_example

NUMBER = re.compile(r"\d+(?:\.\d+)?")
FORMULA_NUMBERS = {"1", "12", "100"}  # may stand in a formula without being in the question
AVERAGE = re.compile(r"(\([0-9.]+\+[0-9.]+\))/2")  # the only place where a 2 needs no source

DATE = re.compile(r"\b(\d\d)\.(\d\d)\.\d{4}\b")


@pytest.fixture(scope="module")
def v1_rows():
    return {(r["template_id"], r["fill"]): r for r in v1.generate()}


def test_same_questions_answers_and_split_as_v1(v2_rows, v1_rows):
    for r in v2_rows:
        old = v1_rows[r["template_id"], r["fill"]]
        for key in ("question", "answer", "tolerance", "split", "params"):
            assert r[key] == old[key], (r["id"], key)


def test_only_the_listed_rows_are_left_out(v2_rows, v1_rows):
    """Each listed row really fails, and nothing else is missing."""
    steps = v2.load_steps()
    templates = {t["id"]: t for t in v1.load_templates()}
    expected = {key for key in v1_rows if key[0] in steps}
    assert v2.LEFT_OUT == expected - {(r["template_id"], r["fill"]) for r in v2_rows}
    for tid, fill in v2.LEFT_OUT:
        assert v1_rows[tid, fill]["split"] == "train"
        with pytest.raises(ValueError, match="does not round"):
            v2.convert(v1_rows[tid, fill], templates[tid], steps[tid])


def test_ids_and_questions_are_unique(v2_rows):
    assert len({r["id"] for r in v2_rows}) == len({r["question"] for r in v2_rows}) == len(v2_rows)


def test_style(v2_rows):
    """style.py was written for decimal commas and takes a calculator result like -0.36 for a minus zero."""
    for r in v2_rows:
        checked = {**r, "solution": re.sub(r"= -0\.(?=\d*[1-9])", "= -0,", r["solution"])}
        assert not any(found := check_example(checked)), (r["id"], found)


def test_every_number_in_a_calculation_has_a_source(v2_rows):
    """Each number is in the question or the given lines (which turn "ай сайын" into 12 times a year),
    is an earlier result, or belongs to a formula. Quarters bring a 4; a date brings its day and month."""
    for r in v2_rows:
        given = r["question"] + "\n" + r["solution"].split(v2.STEPS_HEADER)[0]
        given = re.sub(r"(?<=\d) (?=\d{3}(?!\d))", "", given).replace(",", ".")
        known = set(NUMBER.findall(given)) | FORMULA_NUMBERS
        known |= {"4"} if "тоқсан" in r["question"] else set()
        known |= {str(int(part)) for date in DATE.findall(given) for part in date}
        for expression, result in v2.CALC.findall(r["solution"]):
            assert set(NUMBER.findall(AVERAGE.sub(r"\1", expression))) <= known, (r["id"], expression)
            known.add(result.lstrip("-"))


def test_every_result_is_what_the_calculator_prints(v2_rows):
    """Read without v2.CALC: the whole text after "</calc> = ", up to the next space or bracket."""
    for r in v2_rows:
        assert r["messages"][1]["content"] == r["solution"], r["id"]
        for part in r["solution"].split("<calc>")[1:]:
            expression, after = part.split("</calc> = ")
            shown = re.split(r"[\s;)%]", after, maxsplit=1)[0].removesuffix(".")
            assert shown == show(calculate(expression)), (r["id"], expression)


@pytest.mark.parametrize(("old", "new", "why"), [
    ("</calc> = ", "</calc> = 9", "is not"),
    ("<calc>", "<calc>0,5+", "plain expression"),
    ("</calc> = ", "</calc> ", "without a result"),
])
def test_check_finds_a_broken_calculation(v2_rows, old, new, why):
    row = v2_rows[0]
    v2.check_solution(row)
    with pytest.raises(ValueError, match=why):
        v2.check_solution({**row, "solution": row["solution"].replace(old, new, 1)})


def test_check_finds_a_wrong_answer_and_spaced_digits(v2_rows):
    row = v2_rows[0]
    with pytest.raises(ValueError, match="does not round"):
        v2.check_solution({**row, "answer": row["answer"] + 1})
    with pytest.raises(ValueError, match="spaces between digits"):
        v2.check_solution({**row, "solution": row["solution"] + " 100 902"})


@pytest.mark.parametrize("tid", sorted(v2.ROUNDED_UP))
def test_whole_periods_are_rounded_up(v2_rows, tid):
    rows = [r for r in v2_rows if r["template_id"] == tid]
    assert any(float(v2.CALC.findall(r["solution"])[-1][1]) % 1 < 0.5 for r in rows)
    for r in rows:
        assert 0 < r["answer"] - float(v2.CALC.findall(r["solution"])[-1][1]) < 1, r["id"]
        assert "жоғары қарай" in r["solution"], r["id"]
        with pytest.raises(ValueError, match="does not round"):
            v2.check_solution({**r, "answer": r["answer"] - 1})


def test_wording_follows_the_numbers(v2_rows):
    """Conditional steps: profit or loss, dividends above or below the threshold, interest added more than
    once a year or once. Both cases occur."""
    for tid, phrases, positive in (
        ("asset_disposal_result", ("бұл – пайда", "бұл – залал"), lambda r: r["answer"] > 0),
        ("dividend_withholding", ("шекті сомадан асады", "шекті сомадан аспайды"),
         lambda r: r["params"]["shares"] * r["params"]["dps"] > 230000 * r["params"]["mrp"]),
        ("compound_growth", ("кезеңге бөлеміз", "мөлшерлемені бөлмейміз"), lambda r: r["params"]["m"] > 1),
    ):
        rows = [r for r in v2_rows if r["template_id"] == tid]
        assert {positive(r) for r in rows} == {True, False}, tid
        for r in rows:
            assert [p in r["solution"] for p in phrases] == [positive(r), not positive(r)], r["id"]


def test_check_finds_a_second_step_in_an_easy_question(v2_rows):
    row = next(r for r in v2_rows if r["difficulty"] == "easy")
    longer = row["solution"].replace("\n\n**Жауабы:**", "\n2-қадам. Артық қадам.\n\n**Жауабы:**")
    with pytest.raises(ValueError, match="easy question"):
        v2.check_solution({**row, "solution": longer})


def test_held_out_type_is_refused(tmp_path):
    path = tmp_path / "t.yaml"
    path.write_text('templates:\n  - {id: wacc, steps: ["[[x|1+1]]"]}\n', encoding="utf-8")
    with pytest.raises(ValueError, match="held-out"):
        v2.load_steps(path)
