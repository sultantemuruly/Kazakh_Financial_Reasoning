"""Deterministic validation of candidate `steps` for a template.

Runs before any LLM critic call. Checks that all 30 v1 fills render through generate_v2.convert and
satisfy check_solution, style.py with zero errors AND zero warnings (as tests/test_dataset2_v2.py
requires), number provenance inside <calc>, condition AST safety and branch coverage, forbidden-type
markers (all held_out and new_test markers in v2_types.yaml, same logic as test_v2_types.forbidden_in),
and optional Track B leak checks. Verified 10-digit rounding ties (train split, <=3 per template) are
excluded and reported in left_out_fills. Error messages never include benchmark text or marker terms.
"""

from __future__ import annotations

import ast
import math
import re
from functools import lru_cache

import yaml
from numfmt import rounded_float

from .common import CONSTANTS, d2_style, v1, v2gen

NUMBER = re.compile(r"\d+(?:\.\d+)?")
FORMULA_NUMBERS = {"1", "12", "100"}
AVERAGE = re.compile(r"(\([0-9.]+\+[0-9.]+\))/2")
DATE = re.compile(r"\b(\d\d)\.(\d\d)\.\d{4}\b")

# Unavoidable 10-significant-digit display ties (never excluded on dev rows, capped per template).
TIE_REL_TOL = 1e-7
MAX_TIE_CANDIDATES = 3

ALLOWED_COND_FUNCS = {"abs", "min", "max", "ceil", "floor", "int"}
ALLOWED_AST_NODES = (
    ast.Expression, ast.BoolOp, ast.BinOp, ast.UnaryOp, ast.Compare,
    ast.Name, ast.Constant, ast.Load, ast.Call,
    ast.And, ast.Or, ast.Not, ast.USub, ast.UAdd,
    ast.Add, ast.Sub, ast.Mult, ast.Div, ast.Pow, ast.Mod,
    ast.Lt, ast.LtE, ast.Gt, ast.GtE, ast.Eq, ast.NotEq,
)

MAX_ERRORS = 10


def _cond_names(tpl: dict, rows: list[dict]) -> set[str]:
    solver_keys = set(rows[0]["steps"].keys()) if rows else set()
    params = set(rows[0]["params"].keys()) if rows else set()
    return params | {f"s_{k}" for k in solver_keys} | {"ans", "True", "False"}


def validate_when_syntax(when: str, allowed_names: set[str]) -> str | None:
    try:
        tree = ast.parse(when, mode="eval")
    except SyntaxError as e:
        return f"condition {when!r} is not valid Python expression syntax: {e.msg}"
    for node in ast.walk(tree):
        if not isinstance(node, ALLOWED_AST_NODES):
            return f"condition {when!r} uses disallowed syntax {type(node).__name__}"
        if isinstance(node, ast.Call):
            if not isinstance(node.func, ast.Name) or node.func.id not in ALLOWED_COND_FUNCS or node.keywords:
                return f"condition {when!r}: only plain calls to {sorted(ALLOWED_COND_FUNCS)} are allowed"
        if isinstance(node, ast.Name) and node.id not in allowed_names and node.id not in ALLOWED_COND_FUNCS:
            return f"condition {when!r}: unknown name {node.id!r} (use params, s_<solver step> or ans)"
    return None


def _dedupe_errors(errors: list[str]) -> list[str]:
    seen, out = set(), []
    for e in errors:
        key = e[:220]
        if key not in seen:
            seen.add(key)
            out.append(e[:350])
        if len(out) >= MAX_ERRORS:
            out.append("... (further distinct errors omitted)")
            break
    return out


@lru_cache(maxsize=1)
def forbidden_markers() -> dict[str, re.Pattern]:
    """Exact marker regexes from v2_types.yaml (all held_out and new_test types), case-insensitive."""
    types = yaml.safe_load(v2gen.TYPES.read_text(encoding="utf-8"))
    return {
        t["id"]: re.compile("|".join(t["markers"]), re.I)
        for t in types["held_out"] + types["new_test"]
    }


def forbidden_type_hits(row: dict) -> set[str]:
    """Same logic as tests/test_v2_types.py::forbidden_in (template, solver, question + solution)."""
    markers = forbidden_markers()
    named = {row["template_id"], row["solver"]} & set(markers)
    text = row["question"] + "\n" + row["solution"]
    return named | {tid for tid, marker in markers.items() if marker.search(text)}


def _unchecked_solution(row: dict, tpl: dict, steps_yaml: list) -> str:
    """Render a row's v2 solution exactly as v2gen.convert does, without check_solution."""
    given = row["solution"].split(v2gen.STEPS_HEADER)[0]
    lines = "\n".join(v2gen.render_steps(tpl, v2gen.choose_steps(steps_yaml, row), row["params"]))
    answer_text = re.sub(r"(?<=\d) (?=\d)", "", row["answer_text"])
    return f"{given}{v2gen.STEPS_HEADER}{lines}\n\n**Жауабы:** {answer_text}."


def classify_rounding_tie(row: dict, tpl: dict, steps_yaml: list, exc: Exception) -> dict | None:
    """Verify a `does not round to` failure is an unavoidable 10-digit display tie on a train row.

    Returns a tie-candidate record only if: split == 'train', the last <calc> result is within
    relative error 1e-7 of the unrounded solver answer, and its rounded value differs from the
    v1 answer by at most one unit of the last required digit. Otherwise returns None.
    """
    if row.get("split") != "train" or "does not round to" not in str(exc):
        return None
    try:
        sol = _unchecked_solution(row, tpl, steps_yaml)
        calcs = v2gen.CALC.findall(sol)
        if not calcs:
            return None
        last = float(calcs[-1][1])
        raw = float(v1.solve(tpl, row["params"])[0])
    except Exception:
        return None
    if abs(last - raw) > TIE_REL_TOL * max(1.0, abs(raw)):
        return None
    rounded = math.ceil(last) if row["template_id"] in v2gen.ROUNDED_UP else rounded_float(last, row["round"])
    unit = 10 ** (-row["round"])
    if abs(rounded - row["answer"]) > unit + 1e-9:
        return None
    return {
        "template_id": row["template_id"], "fill": row["fill"], "split": row["split"],
        "last": last, "rounded": rounded, "answer": row["answer"], "raw": raw,
    }


def _allowed_fill_numbers(tid: str, allow_left_out) -> set[int]:
    out: set[int] = set()
    for item in allow_left_out or ():
        if isinstance(item, int) and not isinstance(item, bool):
            out.add(item)
        elif isinstance(item, (tuple, list)) and len(item) == 2 and item[0] == tid and isinstance(item[1], int):
            out.add(item[1])
    return out


def _result(
    errors: list[str],
    rows: list[dict],
    max_jaccard: float = 0.0,
    shared_8gram_flagged: int = 0,
    tie_candidates: list[dict] | None = None,
    left_out_fills: list[int] | None = None,
) -> dict:
    return {
        "errors": _dedupe_errors(errors) if errors else [],
        "warnings": [],
        "rows": rows,
        "max_jaccard": max_jaccard,
        "shared_8gram_flagged": shared_8gram_flagged,
        "tie_candidates": tie_candidates or [],
        "left_out_fills": sorted(left_out_fills or []),
    }


def validate_steps(
    tpl: dict,
    steps_yaml: list,
    *,
    leak_index=None,
    check_leak: bool = True,
    allow_left_out=None,
) -> dict:
    """Validate steps against all 30 v1 fills. Returns errors, rows, tie_candidates and left_out_fills.

    `allow_left_out` carries fill numbers (or (template_id, fill) pairs) confirmed as rounding ties
    on an earlier attempt; such rows are skipped only while they are train rows that still genuinely
    fail check_solution with 'does not round'. Rows already in v2gen.LEFT_OUT are verified likewise.
    """
    from .specs import forbidden_type_ids

    tid = tpl["id"]
    if tid in forbidden_type_ids():
        return _result([f"{tid} is a held-out or new-test type and must never be trained on"], [])
    if not isinstance(steps_yaml, list) or not steps_yaml:
        return _result(["steps must be a non-empty list"], [])

    from .specs import prose_param_names

    errors: list[str] = []
    rows_in = v1.generate_template(tpl)
    allowed_prose = set(prose_param_names(tpl, rows_in[0])) | set(CONSTANTS)
    allowed_cond = _cond_names(tpl, rows_in)
    slot_names: list[str] = []
    seen_slot_names: set[str] = set()
    all_slot_names = {
        m.group(1)
        for s in steps_yaml
        for m in v2gen.CALC_SLOT.finditer(s if isinstance(s, str) else str(s.get("text", "")))
    }
    solver_step_keys = set(rows_in[0]["steps"].keys())
    base_expr_names = set(rows_in[0]["params"].keys()) | set(CONSTANTS)

    for idx, s in enumerate(steps_yaml, start=1):
        when = None
        if isinstance(s, str):
            text = s
        elif isinstance(s, dict):
            if set(s) - {"when", "text"}:
                errors.append(f"step {idx}: extra keys in step dict: {sorted(set(s) - {'when', 'text'})}")
            text = str(s.get("text", ""))
            when = s.get("when")
            if "when" in s and when is None:
                errors.append(
                    f"step {idx}: 'when' cannot be null in a dict step; use a plain string for unconditional steps"
                )
        else:
            errors.append(f"step {idx}: must be a string or a dict with 'when' and 'text'")
            continue

        if not text.strip() or "\n" in text:
            errors.append(f"step {idx}: step text must be non-empty and single-line")
        m_suf = d2_style().NUMBER_SUFFIX.search(text)
        if m_suf and not re.search(
            r"\d+-(?:жыл|ай|қадам|нұсқа|күн|тоқсан)", text[max(0, m_suf.start() - 3):m_suf.end() + 6]
        ):
            errors.append(
                f"step {idx}: hyphenated case suffix on a bare number ({m_suf.group(0)!r} in text; note 100-ге also "
                f"triggers the checker as 0-ге). Write Kazakh words or put the suffix on a word instead: "
                f"write «жүзге» instead of «100-ге», or «бөлімеге» / «пайызға» after the value."
            )
        if "<calc>" in text or "</calc>" in text or re.search(r"</?(?:em|b|strong|i|u|br|div|span)\b", text, re.I):
            errors.append(
                f"step {idx}: literal <calc> or HTML tags are forbidden in step text — code generates <calc> "
                f"from [[name|expression]] slots; write only plain Kazakh prose and [[name|math]] slots"
            )
        slots = list(v2gen.CALC_SLOT.finditer(text))
        if len(slots) > 1:
            errors.append(f"step {idx}: {len(slots)} [[...]] slots; maximum one calculation per step")
        for m in slots:
            name = m.group(1)
            slot_names.append(name)
            expr_raw = m.group(2)
            if "<" in expr_raw or ">" in expr_raw or "<calc" in expr_raw.lower():
                errors.append(
                    f"step {idx}: never put <calc> tags inside [[...]]; write only the plain math expression "
                    f"after the vertical bar (e.g. qa|expr -> [[name|math]])"
                )
            expr_without_irr = re.sub(r"irr\([^)]*\)", "IRRCALL", expr_raw)
            if re.search(r"\s", expr_without_irr):
                errors.append(
                    f"step {idx}: spaces are NOT allowed inside arithmetic expressions — remove every space "
                    f"around + - * / ^ and parentheses (write {{ca}}-{{inv}} and {{inv}}/{{cogs}}*365 with NO spaces; "
                    f"only irr(a, b, c) allows a single space after each comma)"
                )
            # Plain-expression syntax on a placeholder-substituted sample catches bad chars early.
            expr_sample = re.sub(r"\{\w+\}", "2", expr_raw)
            if not v2gen.PLAIN_EXPRESSION.fullmatch(expr_sample):
                errors.append(
                    f"step {idx}: expression {expr_raw[:90]!r} is not a plain calculator expression "
                    f"(allowed: numbers after substitution, . + - * / ^ parentheses, ln, sqrt, and irr(a, b, c))"
                )
            if "," in expr_raw and "irr(" not in expr_raw:
                errors.append(f"step {idx}: comma outside irr(...) in expression {expr_raw!r}")
            if re.search(r",\S", expr_raw) or v2gen.DIGIT_COMMA.search(expr_raw):
                errors.append(
                    f"step {idx}: comma without a following space in {expr_raw!r} (comma spacing rule); "
                    f"decimal point inside <calc>, and put exactly one space after every argument comma inside irr(a, b, c)"
                )
            for ref in re.findall(r"\{(\w+)\}", expr_raw):
                if ref not in base_expr_names and ref not in seen_slot_names:
                    if ref in solver_step_keys or ref.startswith("s_"):
                        errors.append(
                            f"step {idx}: {{{ref}}} is a solver step value — s_<name> names work ONLY in 'when' "
                            f"conditions, never inside [[...]] slot expressions; recompute from numeric params "
                            f"or earlier slot results inside the slot"
                        )
                    elif ref in all_slot_names:
                        errors.append(
                            f"step {idx}: slot references {{{ref}}} before it is computed (or inside its own "
                            f"definition); a slot may only use earlier slot results and params"
                        )
                    else:
                        errors.append(
                            f"step {idx}: unknown reference {{{ref}}} in slot expression; use numeric parameter "
                            f"names from numeric_param_names, constants, or earlier slot results"
                        )
            if len(expr_raw) > 380:
                errors.append(f"step {idx}: raw expression length {len(expr_raw)} is close to/over the 400-char calculator limit")
        seen_slot_names.update(m.group(1) for m in slots)

        # Prose outside [[...]] is rendered by v1.render with row['params'] and CONSTANTS only.
        prose = v2gen.CALC_SLOT.sub("", text)
        prose_without_placeholders = v1.PLACEHOLDER.sub("", prose)
        if "{" in prose_without_placeholders or "}" in prose_without_placeholders:
            errors.append(f"step {idx}: malformed braces outside [[...]] in {prose[:120]!r}")
        bad_prose = [m.group(2) for m in v1.PLACEHOLDER.finditer(prose) if m.group(2) not in allowed_prose]
        if bad_prose:
            errors.append(
                f"step {idx}: prose placeholder {{{bad_prose[0]}}} is not a variable/constant; calculator result names "
                f"can only be used inside a later [[...]] slot as {{name}}"
            )
        if when is not None:
            if not isinstance(when, str) or not when.strip() or "\n" in when:
                errors.append(f"step {idx}: 'when' must be a non-empty single-line string")
            else:
                syn_err = validate_when_syntax(when, allowed_cond)
                if syn_err:
                    errors.append(f"step {idx}: {syn_err}")

    duplicates = sorted({n for n in slot_names if slot_names.count(n) > 1})
    if duplicates:
        errors.append(f"calculation slot names repeated (keep every slot name unique): {duplicates}")

    if errors:
        return _result(errors, [])

    # Branch coverage: each condition must be true on some fills and false on others.
    conds = [s["when"] for s in steps_yaml if isinstance(s, dict) and s.get("when")]
    for cond in dict.fromkeys(conds):
        truth = []
        try:
            for row in rows_in:
                env = {**row["params"], **{f"s_{k}": v for k, v in row["steps"].items()}, "ans": row["answer"]}
                truth.append(bool(v1._eval(cond, env)))
        except Exception as e:
            errors.append(f"condition {cond!r} failed during evaluation: {type(e).__name__}: {e}")
            continue
        if not any(truth):
            errors.append(f"condition {cond!r} is never true on any of the 30 fills (dead branch)")
        elif all(truth):
            errors.append(f"condition {cond!r} is true on all 30 fills (write it as a plain step without 'when')")
    if errors:
        return _result(errors, [])

    # Easy templates must have exactly one active step on every fill.
    if tpl.get("difficulty") == "easy":
        try:
            active_counts = [len(v2gen.choose_steps(steps_yaml, r)) for r in rows_in]
        except Exception as e:
            errors.append(f"step selection failed on easy template: {type(e).__name__}: {e}")
            return _result(errors, [])
        if min(active_counts) != 1 or max(active_counts) != 1:
            errors.append(
                f"easy template must have EXACTLY ONE active step on every fill (one slot with the complete "
                f"formula), but active step count is between {min(active_counts)} and {max(active_counts)}"
            )
            return _result(errors, [])

    allowed_fills = _allowed_fill_numbers(tid, allow_left_out) | {
        fill for (left_tid, fill) in v2gen.LEFT_OUT if left_tid == tid
    }
    converted: list[dict] = []
    skipped_rows: list[dict] = []
    skipped_fills: list[int] = []
    tie_candidates: list[dict] = []
    render_errors: list[str] = []
    for row in rows_in:
        try:
            converted.append(v2gen.convert(row, tpl, steps_yaml))
            continue
        except Exception as e:
            if row["fill"] in allowed_fills:
                # Pre-approved / already listed LEFT_OUT row: must be train split and genuinely
                # fail with 'does not round' (if the writer fixed it, it converts above and is kept).
                if row["split"] == "train" and "does not round" in str(e):
                    skipped_rows.append(row)
                    skipped_fills.append(row["fill"])
                    continue
                render_errors.append(
                    f"{type(e).__name__}: LEFT_OUT-allowed row failed check for a non-rounding reason "
                    f"or is not train split: {str(e)[:180]}"
                )
                continue
            tie = classify_rounding_tie(row, tpl, steps_yaml, e)
            if tie is not None:
                tie_candidates.append(tie)
            else:
                render_errors.append(f"{type(e).__name__}: {str(e)[:220]}")

    excluded_count = len(skipped_fills) + len(tie_candidates)
    if excluded_count > MAX_TIE_CANDIDATES:
        errors.append(
            f"{excluded_count} fills fail final rounding ('does not round to'), exceeding the cap of "
            f"{MAX_TIE_CANDIDATES} rounding-tie exclusions per template. This indicates a formula/scale "
            "error: fix the calculation expressions rather than excluding rows."
        )
    if render_errors:
        # Deduplicate by message text, report how many fills failed.
        from collections import Counter

        counts = Counter(render_errors)
        for msg, n in list(counts.items())[:MAX_ERRORS]:
            errors.append(f"render/check_solution failed on {n} of 30 fills: {msg}")

    # Forbidden held_out / new_test type markers (exact test_v2_types.forbidden_in logic).
    # Feedback names ONLY the forbidden type ID, never the marker words or benchmark text.
    marker_hits: dict[str, int] = {}
    solver_name = tpl.get("solver", tid)
    check_items = list(converted) + [
        {"template_id": r["template_id"], "solver": solver_name, "question": r["question"], "solution": ""}
        for r in skipped_rows
    ]
    for r in check_items:
        for ftid in forbidden_type_hits(r):
            marker_hits[ftid] = marker_hits.get(ftid, 0) + 1
    for ftid, n in sorted(marker_hits.items()):
        errors.append(
            f"forbidden type marker for type ID '{ftid}' fired on {n} fill(s); step wording must "
            f"avoid the concept of {ftid} and never mention its terms"
        )

    all_left_out = sorted(set(skipped_fills) | {t["fill"] for t in tie_candidates})
    if errors:
        return _result(errors, [])

    new_tie_fills = {t["fill"] for t in tie_candidates}

    # Style: test_dataset2_v2.py::test_style requires zero errors AND zero warnings.
    style_msgs: list[str] = []
    for r in converted:
        checked = {**r, "solution": re.sub(r"= -0\.(?=\d*[1-9])", "= -0,", r["solution"])}
        errs, warns = d2_style().check_example(checked)
        for msg in errs + warns:
            style_msgs.append(msg)
    if style_msgs:
        from collections import Counter

        for msg, n in Counter(style_msgs).most_common(MAX_ERRORS):
            errors.append(f"style.py error/warning (both must be zero): {msg} (on {n} fills)")

    # Number provenance inside <calc>, matching tests/test_dataset2_v2.py.
    prov_errors = []
    for r in converted:
        given = r["question"] + "\n" + r["solution"].split(v2gen.STEPS_HEADER)[0]
        given = re.sub(r"(?<=\d) (?=\d{3}(?!\d))", "", given).replace(",", ".")
        known = set(NUMBER.findall(given)) | FORMULA_NUMBERS
        known |= {"4"} if "тоқсан" in r["question"] else set()
        known |= {str(int(part)) for date in DATE.findall(given) for part in date}
        for expr, result in v2gen.CALC.findall(r["solution"]):
            if len(expr) > 400:
                prov_errors.append(f"{expr[:60]}... exceeds 400-char calculator limit")
            found_nums = set(NUMBER.findall(AVERAGE.sub(r"\1", expr)))
            missing = sorted(found_nums - known)
            if missing:
                prov_errors.append(f"unsourced number(s) {missing[:4]} in expression {expr[:120]}")
            known.add(result.lstrip("-"))
    if prov_errors:
        for msg in list(dict.fromkeys(prov_errors))[:MAX_ERRORS]:
            errors.append(f"number provenance: {msg}")

    max_jaccard = 0.0
    shared_flagged = 0
    if check_leak and leak_index is not None:
        leak_rows = 0
        for r in converted:
            res = leak_index.check(r["solution"])
            max_jaccard = max(max_jaccard, res["jaccard"])
            if res["flagged"]:
                leak_rows += 1
            if res["shared_8grams"]:
                shared_flagged += 1
        if leak_rows:
            # Never quote benchmark phrases back to the writer (would cause verbatim copying).
            errors.append(
                f"Track B leak check flagged {leak_rows} of {len(converted)} solutions "
                f"(max char 6-gram Jaccard {max_jaccard:.4f}, limit 0.30; or shared 8-word sequence). "
                "Rewrite the step phrasing from scratch with different sentence structures and verbs."
            )

    # Only report as new tie candidates those not already in the caller's allow_left_out set.
    prior_fills = _allowed_fill_numbers(tid, allow_left_out)
    new_ties = [t for t in tie_candidates if t["fill"] not in prior_fills]
    return _result(
        errors, converted, max_jaccard, shared_flagged,
        tie_candidates=new_ties, left_out_fills=all_left_out,
    )


def select_review_rows(rows: list[dict], steps_yaml: list, k: int = 5) -> list[dict]:
    """Pick a small deterministic set of fills covering parameter extremes and every when branch."""
    if not rows:
        return []
    branch_idx: list[int] = []
    extra_idx: list[int] = []

    def add_to(lst, i):
        if 0 <= i < len(rows) and i not in lst:
            lst.append(i)

    # Cover True and False sides of every conditional branch first.
    for s in steps_yaml:
        if isinstance(s, dict) and s.get("when"):
            cond = s["when"]
            envs = [
                {**r["params"], **{f"s_{key}": val for key, val in r["steps"].items()}, "ans": r["answer"]}
                for r in rows
            ]
            truth = [bool(v1._eval(cond, env)) for env in envs]
            t_idx = next((i for i, b in enumerate(truth) if b), None)
            f_idx = next((i for i, b in enumerate(truth) if not b), None)
            if t_idx is not None:
                add_to(branch_idx, t_idx)
            if f_idx is not None:
                add_to(branch_idx, f_idx)

    # One representative per wording (wording index = fill % 3) and parameter extremes.
    for w in range(3):
        add_to(extra_idx, w)
    param_keys = sorted(key for key, v in rows[0]["params"].items() if isinstance(v, (int, float)))
    if param_keys:
        pk = param_keys[0]
        ordered = sorted(range(len(rows)), key=lambda i: rows[i]["params"][pk])
        add_to(extra_idx, ordered[0])
        add_to(extra_idx, ordered[-1])
    for i in range(len(rows)):
        add_to(extra_idx, i)

    chosen = list(branch_idx)
    for i in extra_idx:
        if len(chosen) >= max(k, min(8, len(branch_idx))):
            break
        if i not in chosen:
            chosen.append(i)
    return [rows[i] for i in sorted(chosen)]
