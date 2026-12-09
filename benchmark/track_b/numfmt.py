"""Rounding and number formatting for Track B (style guide §3.2 and §5.5)."""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal

# §3.2 allows a normal space or U+00A0 as the thousands separator; Track B uses a normal space everywhere.
THOUSANDS_SEP = " "
DECIMAL_SEP = ","


def to_decimal(x) -> Decimal:
    """Exact Decimal for ints and Decimals; shortest round-trip repr for floats."""
    if isinstance(x, Decimal):
        return x
    if isinstance(x, int):
        return Decimal(x)
    return Decimal(repr(float(x)))


def round_half_up(x, digits: int) -> Decimal:
    """Round once, half away from zero (§5.5). Never use built-in round() for answers."""
    return to_decimal(x).quantize(Decimal(1).scaleb(-digits), rounding=ROUND_HALF_UP)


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


def format_answer(x, digits: int, unit: str) -> str:
    """Answer string in the unit the question asks for: '15,0%', '173 327 теңге', '1,45'."""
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
