"""Rounding and number formatting for dataset2 (style guide §3.2 and §5.5).

Written for dataset2; it follows the same conventions as the benchmark (space thousands
separator, decimal comma, round half up once at the end) without importing benchmark code.
"""

from __future__ import annotations

from decimal import ROUND_HALF_EVEN, ROUND_HALF_UP, Decimal

THOUSANDS_SEP = " "
DECIMAL_SEP = ","


def to_decimal(x) -> Decimal:
    """Exact Decimal for ints and Decimals; shortest round-trip repr for floats."""
    if isinstance(x, Decimal):
        return x
    if isinstance(x, bool):
        return Decimal(int(x))
    if isinstance(x, int):
        return Decimal(x)
    return Decimal(repr(float(x)))


SNAP = Decimal(1).scaleb(-9)


def round_half_up(x, digits: int) -> Decimal:
    """Round once, half away from zero (§5.5). Built-in round() is half-to-even and is never used.

    Float values are first snapped to 9 decimals, so that float noise cannot move an exact
    tie: 1.015 × 1.07 = 1.08605 is 1.0860499999999999 in binary, and without the snap 8.605%
    would round down to 8,60 instead of up to 8,61. No answer in dataset2 needs 9 decimals.
    """
    d = to_decimal(x)
    if isinstance(x, float):
        d = d.quantize(SNAP, rounding=ROUND_HALF_EVEN) if abs(d) < Decimal(10) ** 15 else d
    return d.quantize(Decimal(1).scaleb(-digits), rounding=ROUND_HALF_UP)


def rounded_float(x, digits: int) -> float:
    return float(round_half_up(x, digits))


def tolerance_for(digits: int) -> float:
    """Half a unit of the last stated digit (§5.5)."""
    return float(Decimal(5).scaleb(-(digits + 1)))


def format_number(x, digits: int) -> str:
    """15.0 -> '15,0'; 5000000 -> '5 000 000'; -3.456 (2) -> '-3,46'."""
    d = round_half_up(x, digits)
    if d == 0:
        d = abs(d)  # no '-0,00'
    sign = "-" if d < 0 else ""
    text = f"{abs(d):.{digits}f}"
    int_part, _, frac = text.partition(".")
    groups = []
    while len(int_part) > 3:
        groups.insert(0, int_part[-3:])
        int_part = int_part[:-3]
    groups.insert(0, int_part)
    out = sign + THOUSANDS_SEP.join(groups)
    if frac:
        out += DECIMAL_SEP + frac
    return out


def is_exact(x, digits: int) -> bool:
    """True when showing x with `digits` decimals loses nothing (used to pick '=' or '≈')."""
    # float noise only: 1e-9 absolute, or 1e-12 relative for large amounts (2e7 * 1e-12 = 2e-5)
    return abs(float(round_half_up(x, digits)) - float(x)) < max(1e-9, 1e-12 * abs(float(x)))


def format_answer(x, digits: int, unit: str) -> str:
    """'15,0%', '173 327 теңге', '1,45', '36 ай'."""
    num = format_number(x, digits)
    if unit == "%":
        return num + "%"
    if unit == "ratio":
        return num
    return f"{num} {unit}"


def decimals_of(step) -> int:
    """Number of decimals implied by a sampling step: 0.5 -> 1, 10 -> 0."""
    exp = to_decimal(step).normalize().as_tuple().exponent
    return max(0, -exp)
