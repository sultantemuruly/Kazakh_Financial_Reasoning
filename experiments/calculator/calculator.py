"""The calculator behind <calc>...</calc>: numbers, + - * / ^, brackets, ln(x) and irr(a, b, ...).

The text comes from a language model, so it is parsed here and never passed to Python's eval().

    python calculator.py      # self-test
"""
import math
import re

TOKEN = re.compile(r"\s*(?:(\d+(?:\.\d+)?|\.\d+)|(ln|irr)|(.))", re.S)


class CalcError(ValueError):
    pass


def clean(text, inside_irr):
    """Accept the usual ways to write numbers: 1 234 567, 0,5 and 16%."""
    text = re.sub("[\u2212\u2013\u2014]", "-", text).replace("\u00d7", "*").replace("\u00b7", "*").replace("\u00f7", "/")
    text = text.replace("**", "^").replace("\u00a0", " ").replace("\u202f", " ")
    text = re.sub(r"(?<=\d) (?=\d{3}(?!\d))", "", text)
    if not inside_irr:                      # in irr(...) a comma separates the arguments
        text = re.sub(r"(?<=\d),(?=\d)", ".", text)
    return text


def irr(flows):
    """Yearly rate in % that makes the net present value zero (bisection)."""
    if len(flows) < 2 or min(flows) >= 0 or max(flows) <= 0:
        raise CalcError("irr needs negative and positive amounts")
    value = lambda r: sum(f / (1 + r) ** t for t, f in enumerate(flows))
    low, high = -0.99, 10.0
    if value(low) * value(high) > 0:
        raise CalcError("no irr")
    for _ in range(200):
        middle = (low + high) / 2
        if value(low) * value(middle) <= 0:
            high = middle
        else:
            low = middle
    return 100 * (low + high) / 2


class Parser:
    def __init__(self, text):
        if len(text) > 400:
            raise CalcError("too long")
        self.items = [m.groups() for m in TOKEN.finditer(clean(text, "irr" in text).strip()) if any(m.groups())]
        self.i = 0

    def peek(self):
        number, word, sign = self.items[self.i] if self.i < len(self.items) else (None, None, None)
        return number or word or sign

    def take(self, wanted=None):
        item = self.peek()
        if item is None or wanted and item != wanted:
            raise CalcError(f"expected {wanted or 'a number'}")
        self.i += 1
        return item

    def sum(self):
        value = self.product()
        while self.peek() in ("+", "-"):
            value = value + self.product() if self.take() == "+" else value - self.product()
        return value

    def product(self):
        value = self.sign()
        while self.peek() in ("*", "/"):
            value = value * self.sign() if self.take() == "*" else value / self.sign()
        return value

    def sign(self):
        if self.peek() in ("+", "-"):
            return self.sign() if self.take() == "+" else -self.sign()
        return self.power()

    def power(self):
        value = self.atom()
        while self.peek() == "%":
            self.take()
            value /= 100
        if self.peek() == "^":
            self.take()
            exponent = self.sign()          # 2^-3 and 2^3^2 work as usual
            if abs(exponent) > 2000:
                raise CalcError("power too large")
            value = value ** exponent
            if isinstance(value, complex):
                raise CalcError("root of a negative number")
        return value

    def atom(self):
        item = self.take()
        if item == "(":
            value = self.sum()
            self.take(")")
            return value
        if item == "ln":
            self.take("(")
            value = self.sum()
            self.take(")")
            return math.log(value)
        if item == "irr":
            self.take("(")
            flows = [self.sum()]
            while self.peek() in (",", ";"):
                self.take()
                flows.append(self.sum())
            self.take(")")
            return irr(flows)
        try:
            return float(item)
        except ValueError:
            raise CalcError(f"unexpected {item!r}") from None


def calculate(text):
    """The value of an expression. Raises CalcError for anything that is not a plain calculation."""
    try:
        parser = Parser(text)
        value = parser.sum()
        if parser.peek() is not None:
            raise CalcError(f"unexpected {parser.peek()!r}")
        if not math.isfinite(value):
            raise CalcError("not finite")
        return value
    except (ZeroDivisionError, OverflowError, RecursionError) as e:
        raise CalcError(type(e).__name__) from None
    except ValueError as e:
        raise e if isinstance(e, CalcError) else CalcError(str(e)) from None


def show(value):
    """10 significant digits, never fewer than the whole number, no exponent: 100902.4903"""
    if value == 0:
        return "0"
    decimals = max(0, 9 - math.floor(math.log10(abs(value))))
    text = f"{value:.{min(decimals, 15)}f}"
    text = text.rstrip("0").rstrip(".") if "." in text else text
    return "0" if text in ("-0", "") else text


def self_test():
    for text, value in {
        "2+3*4": 14, " 2 + 3 ": 5, "(2+3)*4": 20, "2^3^2": 512, "-2^2": -4, "2^-1": 0.5, "10-3-2": 5, "100/5/2": 10,
        "1 234 567 + 1": 1234568, "0,5*4": 2, "200*16%": 32, "12\u00d7(3\u22121)": 24, "1.5e": None, "": None,
        "ln(8)/ln(2)": 3, "irr(-100, 60, 60)": 13.0662386, "irr(-100; 110)": 10, "irr(100, 50)": None,
        "1/0": None, "9^9999": None, "9^999": None, "(-8)^(1/3)": None, "2+": None, "(2": None, "2 3": None,
        "__import__('os')": None, "x*2": None, "ln(0)": None, "P*0.01": None,
    }.items():
        try:
            found = calculate(text)
        except CalcError:
            found = None
        assert found == value or None not in (found, value) and abs(found - value) < 1e-6, (text, found)
    assert abs(calculate("2850000*0.01375/(1-1.01375^-36)") - 100902.490268) < 1e-5
    assert [show(v) for v in (100902.4902675, 0.0137500, 12, -0.5, 1234567890123.4, 1e-13, 0)] == \
        ["100902.4903", "0.01375", "12", "-0.5", "1234567890123", "0.0000000000001", "0"]
    print("calculator OK")


if __name__ == "__main__":
    self_test()
