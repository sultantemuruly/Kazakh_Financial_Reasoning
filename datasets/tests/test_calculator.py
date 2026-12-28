"""The v2 calculator (dataset2/calculator.py): arithmetic, leftovers, irr, bad input, display."""

from __future__ import annotations

import re

import pytest

from calculator import CalcError, calculate, show

CALC = re.compile(r"<calc>(.*?)</calc>", re.S)


def decimal_commas(text: str) -> list[str]:
    """The <calc> expressions in `text` with a comma between two digits.

    Training data separates irr() amounts with a comma and a space, so such a comma is always
    a decimal comma, inside irr() too."""
    return [e for e in CALC.findall(text) if re.search(r"\d,\d", e)]


@pytest.mark.parametrize(
    "text, want",
    [
        ("2+3*4", 14),
        (" 2 + 3 ", 5),
        ("(2+3)*4", 20),
        ("10-3-2", 5),
        ("100/5/2", 10),
        ("2^3^2", 512),
        ("-2^2", -4),
        ("2^-1", 0.5),
        ("5--3", 8),
        ("1 234 567 + 1", 1234568),
        ("0,5*4", 2),
        ("200*16%", 32),
        ("12\u00d7(3\u22121)", 24),
        ("ln(8)/ln(2)", 3),
        ("sqrt(144)", 12),
        ("2*sqrt(3^2+4^2)", 10),
        ("sqrt(2)^2", 2),
        ("144^0.5", 12),
        ("144^(1/2)", 12),
        ("2850000*0.01375/(1-1.01375^-36)", 100902.490268),
    ],
)
def test_arithmetic(text, want):
    assert calculate(text) == pytest.approx(want, rel=1e-11)


@pytest.mark.parametrize("text", ["822-476.8-244.4-100.8", "1234567.89-1234567-0.89", "0.3-0.1-0.2", "0.1+0.2-0.3", "-0.3+0.1+0.2"])
def test_leftover_becomes_zero(text):
    assert calculate(text) == 0
    assert show(calculate(text)) == "0"


def test_leftover_becomes_zero_inside_a_longer_expression():
    assert calculate("5*(822-476.8-244.4-100.8)+7") == 7
    with pytest.raises(CalcError):  # a true division by zero, not by 1e-14
        calculate("1/(0.3-0.1-0.2)")


@pytest.mark.parametrize(
    "text, want, shown",
    [
        ("1/10^13", 1e-13, "0.0000000000001"),
        ("0+1/10^13", 1e-13, "0.0000000000001"),
        ("3/10^13-1/10^13", 2e-13, "0.0000000000002"),
        ("1+1/10^13-1", 1e-13, None),
        ("1000000.01-1000000", 0.01, None),
        ("1000000000000.5-1000000000000", 0.5, "0.5"),
    ],
)
def test_real_small_result_stays(text, want, shown):
    value = calculate(text)
    assert value == pytest.approx(want, rel=1e-2)
    if shown:
        assert show(value) == shown


@pytest.mark.parametrize(
    "text, want",
    [
        ("irr(-100, 110)", 10),
        ("irr(-100; 110)", 10),
        ("irr(-100, 60, 60)", 13.0662386),
        ("irr(-100, 50, 50)", 0),
        ("irr(-100, 50)", -50),
        ("irr(-100.5, 60, 60)", 100 * (120 / (-60 + (60**2 + 4 * 60 * 100.5) ** 0.5) - 1)),  # quadratic formula
        ("irr(-(60+40), 2*55)", 10),
    ],
)
def test_irr(text, want):
    assert calculate(text) == pytest.approx(want, abs=1e-6)


def test_irr_makes_npv_zero():
    r = calculate("irr(-850.5, 210, 340.2, 415, 120)") / 100
    assert -850.5 + 210 / (1 + r) + 340.2 / (1 + r) ** 2 + 415 / (1 + r) ** 3 + 120 / (1 + r) ** 4 == pytest.approx(0, abs=1e-8)


def test_decimal_comma_in_irr_changes_the_question():
    """Why training data must use a decimal point: this is read as -100, 5 and 60."""
    assert calculate("irr(-100,5, 60)") == calculate("irr(-100, 5, 60)")
    assert calculate("irr(-100,5, 60)") != pytest.approx(calculate("irr(-100.5, 60)"), abs=1)


@pytest.mark.parametrize(
    "text",
    [
        "", "2+", "(2", "2 3", "1.5e", "x*2", "P*0.01", "a=2+3", "__import__('os')", "1" * 401,
        "1/0", "ln(0)", "sqrt(-4)", "(-4)^0.5", "sqrt 4", "(-8)^(1/3)", "9^999", "9^9999", "((((" * 90,
        "irr(100, 50)", "irr(-100, -50)", "irr(-100)", "irr()", "irr(-100, 60",
    ],
)
def test_bad_input_is_a_calc_error(text):
    with pytest.raises(CalcError):
        calculate(text)


@pytest.mark.parametrize(
    "value, want",
    [
        (100902.4902675, "100902.4903"),
        (0.01375, "0.01375"),
        (12, "12"),
        (100, "100"),
        (-0.5, "-0.5"),
        (1234567890123.4, "1234567890123"),
        (1e-13, "0.0000000000001"),
        (0, "0"),
        (-0.0, "0"),
    ],
)
def test_show(value, want):
    assert show(value) == want


def test_decimal_comma_check_finds_them():
    assert decimal_commas("<calc>0,5*4</calc>") == ["0,5*4"]
    assert decimal_commas("<calc>irr(-100,5, 60)</calc>") == ["irr(-100,5, 60)"]
    assert decimal_commas("<calc>irr(-100.5, 60)</calc> = 5 ≈ 5,00") == []


def test_v2_rows_have_no_decimal_comma_in_calc(v2_rows):
    assert any("<calc>" in r["solution"] for r in v2_rows)
    assert {r["id"]: found for r in v2_rows if (found := decimal_commas(r["question"] + r["solution"]))} == {}
