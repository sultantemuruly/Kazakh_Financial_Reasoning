"""Consistency checks over all dataset2 records (audit, 2026-12-21).

    uv run python dataset2/audit/audit.py                # reads dataset2/out/*.jsonl
    uv run python dataset2/audit/audit.py --json out.json --no-leak

Checks (each prints a count; flagged records are listed for reading, they are not all errors):
  given_in_question   every number in «Берілгені» appears in the question
  answer_line         «Жауабы» equals answer_text, and answer_text formats `answer`
  last_step           the last step's value rounds (half up) to the answer
  step_arithmetic     each «a op b = c» / «≈ c» in a step re-evaluates to c within the error that
                      the displayed rounding of its operands and result can explain
  rounding_sentence   the §3.6 sentence matches `round` (or is absent when round_sentence is false)
  unit_fixed          the question fixes the answer unit (by its ending or the rounding sentence)
  range               every sampled variable lies inside the range declared in templates_kk.yaml
  realism             negative shown amounts, answers outside a sane band per template, payback past
                      the horizon, payment not above the first month's interest, etc.
  duplicates          exact duplicate questions, a question in both train and dev, dev = 2/template
  constants           tax and pension constants in solvers.py and in the template text agree with
                      the law values in recompute.LAW, and no wording hard-codes a rate
  leak                dataset2/leak_check.py --no-report (Track B) flags nothing
Does not import solvers.py, generate.py or numfmt.py. No network, no LLM.
"""

from __future__ import annotations

import argparse
import json
import math
import re
import subprocess
import sys
from collections import Counter, defaultdict
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from recompute import LAW, numbers_in, round_half_up  # noqa: E402  (audit's own helpers)

D2 = HERE.parent
DATA = D2 / "out" / "dataset2.jsonl"
TEMPLATES = D2 / "templates_kk.yaml"
SOLVERS_SRC = D2 / "solvers.py"
ROOT = D2.parent  # datasets/

ROUND_WORDS = {0: "бүтін санға дейін", 1: "ондық үлеске дейін", 2: "жүздік үлеске дейін", 3: "мыңдық үлеске дейін"}


# ------------------------------------------------------------------ formatting (fresh)


def fmt(x: float, digits: int) -> str:
    d = Decimal(repr(float(x))).quantize(Decimal(1).scaleb(-digits), rounding=ROUND_HALF_UP)
    if d == 0:
        d = abs(d)
    sign = "-" if d < 0 else ""
    s = f"{abs(d):.{digits}f}"
    ip, _, fp = s.partition(".")
    groups = []
    while len(ip) > 3:
        groups.insert(0, ip[-3:])
        ip = ip[:-3]
    groups.insert(0, ip)
    return sign + " ".join(groups) + ("," + fp if fp else "")


def fmt_answer(x: float, digits: int, unit: str) -> str:
    n = fmt(x, digits)
    return n + "%" if unit == "%" else n if unit == "ratio" else f"{n} {unit}"


# ------------------------------------------------------------------ solution parsing


def split_solution(sol: str) -> tuple[list[str], list[str], str]:
    m = re.match(r"\*\*Берілгені:\*\*\n(.*?)\n\n\*\*Шешуі:\*\*\n(.*?)\n\n\*\*Жауабы:\*\* (.*)\.$", sol, re.S)
    if not m:
        raise ValueError("layout")
    given = [g[2:] for g in m.group(1).split("\n")]
    steps = [re.sub(r"^\d+-қадам\. ", "", s) for s in m.group(2).split("\n")]
    return given, steps, m.group(3)


def label_free(line: str, r: dict) -> str:
    """Drop numbers that are labels, not inputs: ordinals and ranges («1-тоқсан», «1–3-жылдардың»),
    unit definitions («1 АЕК –», «1 доллар =», «мерзімі – 1 жыл» for a one-year question), and the
    capitalisation count that restates a label of the question («жылына 12 рет» for «ай сайын»)."""
    line = re.sub(r"\b\d+(?:[–-]\d+)?-(?=[а-яәғқңөұүһі])", "", line)
    line = re.sub(r"\b1 (?=АЕК|доллар)", "", line)
    if r["template_id"] == "deposit_offer_compare":
        line = line.replace("мерзімі – 1 жыл", "мерзімі – жыл")
    m = re.search(r"жылына (\d+) рет", line)
    labels = {12: "ай сайын", 4: "тоқсан сайын", 2: "жарты жылда", 1: "жылына бір рет"}
    if m and labels.get(int(m.group(1)), "§") in r["question"]:
        line = line.replace(m.group(0), "жылына рет")
    return line


NUM_RE = r"(-?(?:\d{1,3}(?: \d{3})+|\d+)(?:,\d+)?)(?![\d])"


def list_steps(r: dict, steps: list[str]) -> list[str]:
    """Steps that show values as lists, not as «a op b = c»: recompute each shown value."""
    p, tid, out = r["params"], r["template_id"], []

    def near(shown: float, true: float, dec: int) -> bool:
        return abs(shown - true) <= 0.5 * 10 ** -dec + 1e-9

    if tid == "irr_flows":
        m = re.search(r"(\d+)% мөлшерлемеде NPV ([≈=]) (-?[\d ,]+) млн теңге \(оң\), (\d+)% мөлшерлемеде NPV "
                      r"([≈=]) (-?[\d ,]+) млн теңге \(теріс\)", steps[1])
        if not m:
            return ["irr step 2 not parsed"]
        for rate_s, val_s, sign in ((m.group(1), m.group(3), 1), (m.group(4), m.group(6), -1)):
            rate = float(rate_s)
            npv = -p["inv"] + sum(p[f"cf{t}"] / (1 + rate / 100) ** t for t in (1, 2, 3))
            shown = float(val_s.replace(" ", "").replace(",", "."))
            if not near(shown, npv, 4) or (npv > 0) != (sign > 0):
                out.append(f"irr step 2: NPV at {rate}% shown {shown}, is {npv:.4f}")
    if tid == "discounted_payback":
        pvs = [p[f"cf{t}"] / (1 + p["rate"] / 100) ** t for t in range(1, 6)]
        shown_pv = [float(x.replace(" ", "").replace(",", ".")) for x in re.findall(NUM_RE, steps[0].split(":", 1)[1])]
        cum, cums = -p["inv"], []
        for v in pvs:
            cum += v
            cums.append(cum)
        shown_cum = [float(x.replace(" ", "").replace(",", ".")) for x in
                     re.findall(r"\d-жыл " + NUM_RE, steps[1])]
        if len(shown_pv) != 5 or any(not near(a, b, 2) for a, b in zip(shown_pv, pvs)):
            out.append(f"discounted pv list {shown_pv} vs {[round(x, 2) for x in pvs]}")
        if len(shown_cum) != 5 or any(not near(a, b, 2) for a, b in zip(shown_cum, cums)):
            out.append(f"discounted cum list {shown_cum} vs {[round(x, 2) for x in cums]}")
    if tid == "simple_payback":
        cums, c = [], 0.0
        for t in range(1, 6):
            c += p[f"cf{t}"]
            cums.append(c)
        shown = [float(x.replace(" ", "").replace(",", ".")) for x in
                 re.findall(r"жылдан кейін " + NUM_RE, steps[0])]
        if len(shown) != 5 or any(not near(a, b, 1) for a, b in zip(shown, cums)):
            out.append(f"payback cum list {shown} vs {[round(x, 1) for x in cums]}")
    return out


# ------------------------------------------------------------------ step arithmetic

TOKEN_NUM = re.compile(r"-?(?:\d{1,3}(?: \d{3})+|\d+)(?:,\d+)?(?![\d])")
SUPERSCRIPT = {"⁰": "0", "¹": "1", "²": "2", "³": "3", "⁴": "4", "⁵": "5", "⁶": "6", "⁷": "7", "⁸": "8", "⁹": "9"}
ALLOWED = re.compile(r"^[\d\s,.+\-−×/()^%⁰¹²³⁴⁵⁶⁷⁸⁹]*$")


def to_python(expr: str) -> tuple[str, list[float], list[float]] | None:
    """Kazakh arithmetic -> python with placeholders x0..xn, plus each number's value and the
    half-unit of its displayed decimals. None if the text is not pure arithmetic."""
    e = expr.strip().rstrip(".;").strip()
    e = re.sub(r"\bln\(", "LN(", e)
    if not e or not ALLOWED.match(e.replace("LN(", "(")):
        return None
    if not re.search(r"\d", e):
        return None
    vals, halfs = [], []

    def num(m: re.Match) -> str:
        t = m.group(0)
        frac = t.split(",")[1] if "," in t else ""
        vals.append(float(t.replace(" ", "").replace(",", ".")))
        halfs.append(0.5 * 10 ** -len(frac))
        return f" x{len(vals) - 1} "

    # a leading minus that is an operator, not a sign, is written "−" (U+2212); ASCII "-" is a sign
    e = TOKEN_NUM.sub(num, e)
    e = re.sub(r"(x\d+)\s*%", r"(\1/100)", e)  # 14,5% is one value: x / 14,5% = x / 0.145
    e = e.replace("−", "-").replace("×", "*").replace("^", "**").replace("%", "/100")
    for k, v in SUPERSCRIPT.items():
        e = e.replace(k, f"**{v}")
    e = e.replace("LN(", "log(")
    return e, vals, halfs


def eval_with(e: str, xs: list[float]) -> float:
    ns = {f"x{i}": v for i, v in enumerate(xs)}
    ns["log"] = math.log
    return float(eval(e, {"__builtins__": {}}, ns))  # noqa: S307 (built from our own regex tokens)


def bound(e: str, xs: list[float], halfs: list[float]) -> tuple[float, float]:
    """Value and a first-order bound on the error from the displayed rounding of each operand."""
    f0 = eval_with(e, xs)
    err = 0.0
    for i, (x, h) in enumerate(zip(xs, halfs)):
        dx = max(abs(x) * 1e-7, 1e-12)
        up = list(xs)
        up[i] = x + dx
        try:
            g = (eval_with(e, up) - f0) / dx
        except (ValueError, ZeroDivisionError, OverflowError):
            continue
        err += abs(g) * h
    return f0, err


EQ_SPLIT = re.compile(r"\s(=|≈)\s")


def step_equations(step: str) -> list[tuple[str, str, str]]:
    """(left, sign, right) pairs inside one step, sentence by sentence."""
    out = []
    for sent in re.split(r"(?<=[.;])\s(?=\S)", step):
        parts = EQ_SPLIT.split(sent)
        # parts = [seg0, sign, seg1, sign, seg2, ...]
        for k in range(0, len(parts) - 2, 2):
            left = parts[k].rsplit(":", 1)[-1]
            out.append((left, parts[k + 1], parts[k + 2]))
    return out


def right_expr(seg: str) -> str:
    """The arithmetic at the start of the right-hand side, up to the first word."""
    m = re.match(r"^[\d\s,+\-−×/()^%⁰¹²³⁴⁵⁶⁷⁸⁹]+", seg)
    if not m:
        return ""
    s = m.group(0).rstrip()
    s = re.sub(r"\s*\($", "", s)  # «1,1667% (0,011667)» -> keep the part before the bracket
    s = re.sub(r"\s\(\d[\d,]*\)?$", "", s)
    return s.rstrip(" ,")


def check_steps(steps: list[str]) -> list[str]:
    problems = []
    for si, step in enumerate(steps, start=1):
        for left, sign, right in step_equations(step):
            lp = to_python(left)
            rtext = right_expr(right)
            rp = to_python(rtext) if rtext else None
            if lp is None or rp is None:
                continue
            try:
                lv, lerr = bound(*lp)
                rv, rerr = bound(*rp)
            except (ValueError, ZeroDivisionError, OverflowError, SyntaxError, TypeError):
                continue
            tol = lerr + rerr + 1e-9 * max(1.0, abs(lv))
            if abs(lv - rv) > tol * 1.0001:
                problems.append(f"step {si}: «{left.strip()} {sign} {rtext}» gives {lv:.6g}, off by "
                                f"{abs(lv - rv):.3g} (display allows {tol:.3g})")
            if sign == "=" and abs(lv - rv) > 1e-9 * max(1.0, abs(lv)) and lerr == 0 and rerr == 0:
                problems.append(f"step {si}: «=» on an inexact result «{left.strip()} = {rtext}»")
    return problems


def last_value(step: str) -> float | None:
    """The value after the last «=» or «≈» in the last step (or the last number if none)."""
    tail = re.split(r"\s[=≈]\s", step)[-1]
    nums = TOKEN_NUM.findall(tail)
    if not nums:
        return None
    return float(nums[0].replace(" ", "").replace(",", "."))


# ------------------------------------------------------------------ realism

# Sane band for the answer per template (in the question's unit). Outside = flagged for reading.
BANDS = {
    "bank_roe_avg_equity": (0, 40), "bank_roa": (0, 6), "bank_capital_adequacy": (8, 30),
    "bank_loan_to_deposit": (40, 130), "bank_nim": (1, 10), "bank_profit_then_roe": (0, 40),
    "cost_to_income": (20, 80), "npl_and_coverage": (30, 200), "insurance_combined_ratio": (40, 140),
    "nominal_to_effective_rate": (0, 25), "irr_flows": (0, 60), "simple_payback": (1, 5),
    "discounted_payback": (1, 5), "profitability_index": (0.5, 2.5), "wacc": (5, 30),
    "current_ratio_co": (0.3, 4), "debt_to_equity_co": (0.1, 4), "ebitda_margin_co": (5, 60),
    "gross_and_operating_margin": (0, 60), "quick_ratio": (0.2, 3), "interest_coverage": (1, 15),
    "receivable_days": (5, 200), "cash_conversion_cycle": (-120, 300), "eps_and_payout": (5, 100),
    "pe_and_dividend_yield": (0.3, 25), "revenue_growth_pp": (-15, 15), "cit_then_roe": (0, 60),
    "real_rate": (-10, 15), "deposit_required_rate": (2, 25), "inflation_required_nominal": (3, 22),
    "bond_current_yield": (3, 25), "loan_months_to_repay": (2, 120), "deposit_years_to_goal": (1, 30),
    "break_even_units": (1, 1e6), "target_profit_units": (1, 1e6),
}
# Templates whose answer may be negative by design (the question says so)
MAY_BE_NEGATIVE = {"npv_flows_3y", "npv_flows_4y", "npv_flows_5y", "npv_from_revenue_costs", "revenue_growth_pp",
                   "asset_disposal_result", "deposit_offer_compare", "real_rate", "fx_round_trip_loss"}


def realism(t: dict, r: dict) -> list[str]:
    p, a, tid = r["params"], r["answer"], r["template_id"]
    out = []
    hidden = {n for n, s in (t.get("vars") or {}).items() if s.get("hidden")}
    for name, v in p.items():
        if name in hidden or isinstance(v, str):
            continue
        if v < 0:
            out.append(f"negative shown value {name}={v}")
    if a < 0 and tid not in MAY_BE_NEGATIVE:
        out.append(f"negative answer {a}")
    if tid in BANDS:
        lo, hi = BANDS[tid]
        if not lo <= a <= hi:
            out.append(f"answer {a} outside sane band [{lo}, {hi}]")
    # loans: payment must exceed the first month's interest
    if tid == "loan_months_to_repay" and not p["A"] > p["P"] * p["rate"] / 1200:
        out.append("payment not above first month's interest")
    if tid in ("loan_prepay_interest_saved",) and p["X"] <= 0:
        out.append("prepayment not positive")
    if tid == "gordon_share_value" and not p["k"] > p["g"]:
        out.append("required return not above growth")
    if tid == "vat_excess_carry_forward" and a <= 0:
        out.append("VAT payable not positive")
    if tid == "net_to_gross_salary" and a <= p["net"]:
        out.append("gross not above net")
    if tid == "asset_disposal_result" and p["sale"] <= 0:
        out.append("sale price not positive")
    if tid in ("eps_and_payout", "pe_and_dividend_yield"):
        eps = p["ni"] * 1e6 / p["shares"]
        if p["dps"] > eps:
            out.append(f"dividend per share {p['dps']} above EPS {eps:.2f}")
    if tid == "property_tax_avg_value" and p["bv0"] - p["annual_dep"] <= 0:
        out.append("book value not positive at year end")
    if tid == "sl_book_value" and not 0 < p["months"] < p["life"] * 12:
        out.append("months outside the useful life")
    if tid in ("sum_of_years_dep",) and not 1 <= p["k"] <= p["life"]:
        out.append("year outside the useful life")
    if tid == "db_dep_year_k" and p["k"] > 6:
        out.append("declining-balance year beyond 6")
    if tid == "units_of_production_dep" and p["units"] > p["total"]:
        out.append("units this year above total output")
    if tid == "fx_round_trip_loss" and not p["bid"] < p["ask"] + 30:
        out.append("bid rate implausibly above ask")
    if tid == "mortgage_down_payment" and a * p["years"] * 12 < p["price"] * (1 - p["share"] / 100):
        out.append("payments below principal")
    return out


def ranges(t: dict, r: dict) -> list[str]:
    out = []
    for name, spec in (t.get("vars") or {}).items():
        v = r["params"].get(name)
        if v is None:
            out.append(f"{name} missing from params")
            continue
        if "choices" in spec:
            if v not in spec["choices"]:
                out.append(f"{name}={v} not in choices")
        elif not spec["min"] - 1e-9 <= v <= spec["max"] + 1e-9:
            out.append(f"{name}={v} outside [{spec['min']}, {spec['max']}]")
    return out


# ------------------------------------------------------------------ question text


def rounding_sentence_ok(r: dict, t: dict) -> list[str]:
    q = r["question"]
    n = q.count("дөңгелектеңіз")
    if not r["round_sentence"]:
        return [] if n == 0 else ["rounding sentence present although the answer is whole by construction"]
    m = re.search(r"Жауапты (?:([^.,?!]+?) беріп, )?(\S+ \S+ дейін) дөңгелектеңіз\.$", q)
    if n != 1 or not m:
        return ["rounding sentence missing or not at the end"]
    out = []
    if m.group(2) != ROUND_WORDS[r["round"]]:
        out.append(f"rounding sentence says «{m.group(2)}», round={r['round']}")
    hint = m.group(1)
    if hint:
        want = {"%": "пайызбен", "теңге": "теңгемен", "млн теңге": "млн теңгемен", "жыл": "жылмен",
                "күн": "күнмен", "ratio": None, "пайыздық тармақ": "пайыздық тармақпен"}.get(r["unit"])
        if want and not q.endswith(f"Жауапты {want} беріп, {m.group(2)} дөңгелектеңіз.") and want not in hint:
            out.append(f"unit hint «{hint}» does not match unit {r['unit']}")
    return out


UNIT_WORDS = {
    "%": [r"пайыз", r"%", r"ROE|ROA|NIM|WACC|IRR|LTD|Cost/Income|коэффициент|маржа|кірістілі|мөлшерлеме"],
    "теңге": [r"теңге"],
    "млн теңге": [r"млн теңге"],
    "ratio": [r"коэффициент|индекс|қатынас|D/E|PI|қанша теңге міндеттеме|неше есе"],
    "ай": [r"неше ай|ай қажет|айда|айлар"],
    "жыл": [r"жыл"],
    "дана": [r"неше|дана"],
    "күн": [r"күн"],
    "пайыздық тармақ": [r"пайыздық тармақ"],
}


def unit_fixed(r: dict) -> list[str]:
    """The sentence that asks (with the rounding sentence) must name the unit, or a quantity whose
    unit is fixed. A loose check: flagged items are read by hand."""
    q = r["question"]
    sents = re.findall(r"[^.?!]+[.?!]", q.replace("\n", " "))
    ask = " ".join(sents[-3:])
    pats = UNIT_WORDS.get(r["unit"])
    if pats is None:
        return [f"unknown unit {r['unit']}"]
    if not any(re.search(pt, ask) for pt in pats):
        return [f"unit {r['unit']} not named in the asking sentences"]
    if r["unit"] == "теңге" and re.search(r"млн теңге|млрд теңге", ask) and "теңгемен" not in ask:
        return ["answer in теңге but the question works in млн/млрд"]
    if r["unit"] == "млн теңге" and not re.search(r"млн теңге", ask):
        return ["answer in млн теңге but the asking sentence does not say so"]
    return []


# ------------------------------------------------------------------ constants


def solver_constants() -> dict[str, float]:
    """Read the module constants from solvers.py as text (no import)."""
    src = SOLVERS_SRC.read_text(encoding="utf-8")
    names = {"vat_rate": "VAT_RATE", "cit_rate": "CIT_RATE", "bank_cit_rate": "BANK_CIT_RATE",
             "iit_rate": "IIT_RATE", "iit_high_rate": "IIT_HIGH_RATE", "iit_threshold_mrp": "IIT_THRESHOLD_MRP",
             "dividend_rate": "DIVIDEND_IIT_RATE", "dividend_high_rate": "DIVIDEND_HIGH_RATE",
             "dividend_cap_mrp": "DIVIDEND_CAP_MRP", "simplified_rate": "SIMPLIFIED_RATE",
             "property_tax_rate": "PROPERTY_TAX_RATE", "pension_rate": "PENSION_RATE",
             "employer_pension_rate": "EMPLOYER_PENSION_RATE"}
    out = {}
    for k, var in names.items():
        m = re.search(rf"^{var}\s*=\s*([\d.]+)\s*$", src, re.M)
        out[k] = float(m.group(1)) if m else None
    return out


RATE_WORDS = re.compile(r"ҚҚС|салық|КТС|ЖТС|МЗЖ|зейнетақы|АЕК")


def hardcoded_rates(templates: list[dict]) -> list[str]:
    """Numbers written into wording, given or step text (not placeholders) next to a tax word."""
    out = []
    for t in templates:
        texts = [("wording", w) for w in t["wordings"]] + [("given", g) for g in t["given"]] + \
                [("step", s) for s in t["steps"]]
        for kind, text in texts:
            bare = re.sub(r"\{[^}]*\}", "", text)
            for m in re.finditer(r"(?<![\w{])(\d+(?:,\d+)?)\s*%", bare):
                ctx = bare[max(0, m.start() - 60): m.end() + 60]
                if RATE_WORDS.search(ctx):
                    out.append(f"{t['id']} {kind}: hard-coded «{m.group(0)}» near a tax word: …{ctx.strip()}…")
            for lit in ("116", "8 500", "8500", "230 000", "230000"):
                if lit in bare:
                    out.append(f"{t['id']} {kind}: literal {lit}: …{bare.strip()[:120]}…")
    return out


# ------------------------------------------------------------------ driver


def run(rows: list[dict], templates: list[dict], leak: bool = True) -> dict:
    by_id = {t["id"]: t for t in templates}
    flags: dict[str, list[tuple[str, str]]] = defaultdict(list)

    def flag(check: str, r: dict, msg: str) -> None:
        flags[check].append((r["id"], f"{r['template_id']} w{r['wording']} f{r['fill']} {r['split']}: {msg}"))

    for r in rows:
        t = by_id[r["template_id"]]
        try:
            given, steps, ans_line = split_solution(r["solution"])
        except ValueError:
            flag("layout", r, "solution layout broken")
            continue
        qnums = numbers_in(r["question"]) + [float(v) for v in LAW.values()]
        for g in given:
            for v in numbers_in(label_free(g, r)):
                if not any(abs(v - q) <= 1e-9 * max(1, v) for q in qnums):
                    flag("given_in_question", r, f"«{g}»: {v:g} not in the question")
        if ans_line != r["answer_text"]:
            flag("answer_line", r, f"«{ans_line}» != answer_text «{r['answer_text']}»")
        if fmt_answer(r["answer"], r["round"], r["unit"]) != r["answer_text"]:
            flag("answer_line", r, f"answer_text «{r['answer_text']}» does not format answer {r['answer']}")
        for msg in list_steps(r, steps):
            flag("step_arithmetic", r, msg)
        if r["template_id"] == "net_to_gross_salary":  # last step is a check that gives back `net`
            gv, cv = last_value(steps[1]), last_value(steps[-1])
            if gv is None or round_half_up(gv, 0) != r["answer"] or cv != r["params"]["net"]:
                flag("last_step", r, f"gross step {gv}, check step {cv}, net {r['params']['net']}")
            lv = None
        else:
            lv = last_value(steps[-1])
        if r["template_id"] == "net_to_gross_salary":
            pass
        elif lv is None or round_half_up(lv, r["round"]) != round_half_up(abs(r["answer"]), r["round"]) and \
                round_half_up(lv, r["round"]) != r["answer"]:
            flag("last_step", r, f"last step value {lv} vs answer {r['answer']}: «{steps[-1][-90:]}»")
        for msg in check_steps(steps):
            flag("step_arithmetic", r, msg)
        for msg in rounding_sentence_ok(r, t):
            flag("rounding_sentence", r, msg)
        for msg in unit_fixed(r):
            flag("unit_fixed", r, msg)
        for msg in ranges(t, r):
            flag("range", r, msg)
        for msg in realism(t, r):
            flag("realism", r, msg)
        if r["tolerance"] != 0.5 * 10 ** -r["round"] and abs(r["tolerance"] - 0.5 * 10 ** -r["round"]) > 1e-12:
            flag("tolerance", r, f"tolerance {r['tolerance']} for round {r['round']}")

    # duplicates and split
    qcount = Counter(r["question"] for r in rows)
    for r in rows:
        if qcount[r["question"]] > 1:
            flag("duplicates", r, "exact duplicate question")
    splits = defaultdict(set)
    for r in rows:
        splits[r["question"]].add(r["split"])
    for r in rows:
        if splits[r["question"]] == {"train", "dev"}:
            flag("duplicates", r, "question in both train and dev")
    dev_per = Counter(r["template_id"] for r in rows if r["split"] == "dev")
    fills_per = Counter(r["template_id"] for r in rows)
    split_notes = [f"{tid}: dev {dev_per.get(tid, 0)}" for tid in by_id if dev_per.get(tid, 0) != 2]
    split_notes += [f"{tid}: {fills_per.get(tid, 0)} fills" for tid in by_id if fills_per.get(tid, 0) != 30]

    # constants
    sc = solver_constants()
    const_notes = [f"solvers.py {k}={sc[k]} but law {LAW[k]}" for k in LAW if sc.get(k) != LAW[k]]
    const_notes += hardcoded_rates(templates)

    leak_out = None
    if leak:
        proc = subprocess.run([sys.executable, str(D2 / "leak_check.py"), "--no-report"], cwd=ROOT,
                              capture_output=True, text=True)
        leak_out = {"exit": proc.returncode, "tail": proc.stdout.strip().splitlines()[-1] if proc.stdout else ""}

    return {"flags": flags, "split_notes": split_notes, "const_notes": const_notes, "leak": leak_out,
            "n": len(rows), "train": sum(r["split"] == "train" for r in rows),
            "dev": sum(r["split"] == "dev" for r in rows)}


CHECKS = ["layout", "given_in_question", "answer_line", "last_step", "step_arithmetic", "rounding_sentence",
          "unit_fixed", "range", "realism", "tolerance", "duplicates"]


def load(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.open(encoding="utf-8")]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--data", type=Path, default=DATA)
    ap.add_argument("--json", type=Path)
    ap.add_argument("--no-leak", action="store_true")
    ap.add_argument("--show", type=int, default=15, help="flagged lines to print per check")
    args = ap.parse_args()
    rows = load(args.data)
    templates = yaml.safe_load(TEMPLATES.read_text(encoding="utf-8"))["templates"]
    res = run(rows, templates, leak=not args.no_leak)
    print(f"{res['n']} records ({res['train']} train, {res['dev']} dev)")
    for c in CHECKS:
        items = res["flags"].get(c, [])
        tpls = Counter(m.split(" ")[0] for _, m in items)
        print(f"{c:18s} {len(items):5d} flagged" + (f" in {len(tpls)} templates" if items else ""))
        for rid, m in items[: args.show]:
            print(f"    {rid} {m}")
    print(f"split/fill notes: {res['split_notes'] or 'none'}")
    print(f"constants: {len(res['const_notes'])} notes")
    for n in res["const_notes"]:
        print(f"    {n}")
    if res["leak"]:
        print(f"leak_check.py exit {res['leak']['exit']}: {res['leak']['tail']}")
    if args.json:
        args.json.write_text(json.dumps({**res, "flags": {k: v for k, v in res["flags"].items()}},
                                        ensure_ascii=False, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
