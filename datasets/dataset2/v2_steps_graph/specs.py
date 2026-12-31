"""Queue and clean math specs for the remaining 29 dataset2 v2 templates.

The writer receives ONLY non-prose template facts: variable specs, derived expressions, numeric
constraints, solver Python source and constant names. It never receives v1 `wordings`, `given` or
`steps` strings from the prompt.
"""

from __future__ import annotations

import inspect
import re
from functools import lru_cache

import yaml

from .common import CONSTANTS, DATASET2, SOLVERS, v1, v2gen
from .schemas import TemplateTask

TEMPLATES_V2 = DATASET2 / "templates_v2_kk.yaml"
V2_TYPES = DATASET2.parent / "v2_types.yaml"

HELPER_NAMES = (
    "_avg", "_npv_steps", "npv", "irr", "annuity", "annuity_factor", "balance_after", "days_30_360",
)

# Pilot subset (6 of the 29): ratio-not-percent, easy percent, IRR, 5-flow NPV, two-ratio chain, hard chain.
PILOT_IDS = (
    "quick_ratio",
    "bank_capital_adequacy",
    "irr_flows",
    "npv_flows_5y",
    "npl_and_coverage",
    "cash_conversion_cycle",
)


@lru_cache(maxsize=4)
def forbidden_type_ids() -> frozenset[str]:
    types = yaml.safe_load(V2_TYPES.read_text(encoding="utf-8"))
    return frozenset(t["id"] for t in types["held_out"] + types["new_test"])


def load_v1_templates() -> list[dict]:
    return v1.load_templates()


def existing_v2_ids(path=None) -> list[str]:
    data = yaml.safe_load(path.read_text(encoding="utf-8") if path else TEMPLATES_V2.read_text(encoding="utf-8"))
    return [t["id"] for t in data["templates"]]


def remaining_template_ids(v2_path=None) -> list[str]:
    """v1 templates neither converted in templates_v2_kk.yaml nor forbidden (held out / new test)."""
    done = set(existing_v2_ids(v2_path))
    forbidden = forbidden_type_ids()
    return [t["id"] for t in load_v1_templates() if t["id"] not in done and t["id"] not in forbidden]


def build_queue(v2_path=None, only: list[str] | None = None, limit: int | None = None) -> list[TemplateTask]:
    by_id = {t["id"]: t for t in load_v1_templates()}
    rem = remaining_template_ids(v2_path)
    if only is not None:
        unknown = [tid for tid in only if tid not in rem]
        if unknown:
            raise ValueError(
                f"--only IDs are already converted, held out, or unknown (refusing to touch existing data): {unknown}"
            )
        ordered = [tid for tid in rem if tid in set(only)]
    else:
        ordered = rem
    if limit is not None:
        ordered = ordered[:limit]
    return [
        TemplateTask(
            template_id=tid, area=by_id[tid]["area"], difficulty=by_id[tid]["difficulty"],
            unit=by_id[tid]["unit"], round=by_id[tid]["round"], position=i,
        )
        for i, tid in enumerate(ordered)
    ]


@lru_cache(maxsize=128)
def _template_context(tid: str):
    tpl = next(t for t in load_v1_templates() if t["id"] == tid)
    rows = v1.generate_template(tpl)
    return tpl, rows


def solver_source(tpl: dict) -> str:
    name = tpl.get("solver", tpl["id"])
    fn = SOLVERS[name]
    src = inspect.getsource(fn).strip()
    helpers = []
    for h in HELPER_NAMES:
        if h != name and h in src:
            import solvers as solvers_mod
            hf = getattr(solvers_mod, h, None)
            if hf is not None:
                helpers.append(inspect.getsource(hf).strip())
    return src + ("\n\n# Helpers used:\n" + "\n\n".join(helpers) if helpers else "")


UNIT_TOKENS = (
    "млрд теңге", "млн теңге", "мың теңге", "теңге/дана", "теңге", "%", "жыл", "күн", "ай", "дана",
)


def given_placeholder_names(tpl: dict) -> set[str]:
    return {m.group(1) for g in (tpl.get("given") or []) for m in re.finditer(r"\{(\w+)\}", g)}


def hidden_var_names(tpl: dict) -> set[str]:
    return {k for k, v in (tpl.get("vars") or {}).items() if isinstance(v, dict) and v.get("hidden")}


def prose_param_names(tpl: dict, sample_row: dict) -> list[str]:
    """Question-visible parameter names safe for prose outside slots.

    Excludes hidden sampling/target helpers (marked hidden: true in vars, e.g. roe_t, cr_t)
    and internal date components (m1, d1, ...), keeping only names shown in `given` labels.
    """
    visible = given_placeholder_names(tpl) - hidden_var_names(tpl)
    return sorted(set(sample_row["params"].keys()) & visible)


def param_units(tpl: dict) -> dict[str, str]:
    """Structured unit tokens per question parameter (млн теңге, %, ...), extracted from `given`.

    Only unit tokens are returned — never v1 label sentences. Parameters in a grouped given line
    with an empty local suffix inherit the line's single unit (e.g. cf1; cf2; cf3 млн теңге).
    """
    out: dict[str, str] = {}
    for g in tpl.get("given") or []:
        parts = re.split(r"(\{\w+\})", g)
        found: list[tuple[str, str | None]] = []
        for i in range(1, len(parts), 2):
            name = parts[i].strip("{}")
            after = parts[i + 1] if i + 1 < len(parts) else ""
            seg = re.split(r"[;,–—]|\{", after, maxsplit=1)[0]
            seg = seg.split("(")[0].strip(" .,")
            unit = seg if seg in UNIT_TOKENS else None
            found.append((name, unit))
        units = {u for _, u in found if u}
        for name, u in found:
            if u:
                out.setdefault(name, u)
            elif len(units) == 1:
                out.setdefault(name, next(iter(units)))
    return out


def param_labels(tpl: dict) -> dict[str, str]:
    """Short noun-phrase labels (2-8 words) for question parameters, parsed from `given` structure.

    Returns ONLY label fragments (never {placeholders}, full `given` lines, or v1 `wordings`/`steps`),
    so the writer knows what quantity a parameter like `ar` or `npl_share` names in the question.
    """
    out: dict[str, str] = {}
    for g in tpl.get("given") or []:
        parts = re.split(r"(\{\w+\})", g)
        group_label: str | None = None
        for i in range(1, len(parts), 2):
            name = parts[i].strip("{}")
            b = parts[i - 1].strip()
            cand = b
            for sep in (";", ","):
                if sep in cand:
                    tail = cand.split(sep)[-1].strip(" ()")
                    if len(tail) >= 3 and re.search(r"[а-яәғқңөұүһі]", tail) and "теңге" not in tail:
                        cand = tail
                        break
            cand = re.sub(r"[–—:]\s*$", "", cand).strip(" –—-:;,.()")
            if cand.count("(") > cand.count(")"):
                cand = cand.split("(")[0].strip(" –—-:;,.")
            if cand in ("жыл соңында", "жыл басында") and group_label:
                base = group_label.split(":")[0].strip()
                cand = f"{base}: {cand}"
            ok = (
                cand and 2 <= len(cand) <= 60 and "{" not in cand and "}" not in cand
                and "теңге" not in cand and len(cand.split()) <= 8
            )
            lbl = cand if ok else group_label
            if lbl:
                out.setdefault(name, lbl)
            if i == 1 and lbl and lbl not in ("жыл соңында", "жыл басында"):
                group_label = lbl
    return out


def writer_hints_for(tid: str) -> str:
    """Targeted math/structural notes for tricky templates (math and names only, no v1 prose).

    Derived from solver code and offline v1 fill checks; passed only to the writer so it generates
    its own Kazakh steps (never hand-written steps into accepted_steps.jsonl or YAML).
    """
    if tid == "simple_payback":
        return (
            "STRUCTURE VERIFIED AGAINST SOLVER AND 30 FILLS: (1) In `when` conditions use ONLY plain Python names "
            "with NO curly braces: solver step names are s_cum1, s_cum2, s_cum3, s_cum4, s_cum5 and s_y (the integer "
            "payback year). Slot names like cum1 or pb are NOT allowed in `when` (use s_ names or params like inv). "
            "(2) Across the 30 fills `s_y` is ONLY ever 3, 4 or 5 — branches for year 1 or year 2 are dead branches "
            "and will fail validation. (3) First compute unconditional cumulative flow slots before any branch: "
            "c1 from {cf1}, c2 from {c1}+{cf2}, c3 from {c2}+{cf3}, c4 from {c3}+{cf4} (unique slot names). "
            "(4) Then write EXACTLY THREE mutually exclusive final branch steps at the very end with `when` equal to "
            "'s_y == 3', 's_y == 4', 's_y == 5' and UNIQUE slot names pb3, pb4, pb5. Their slot expressions MUST be: "
            "for pb3: 1+1+({inv}-{c2})/{cf3}; for pb4: 1+1+1+({inv}-{c3})/{cf4}; for pb5: 1+1+1+1+({inv}-{c4})/{cf5}. "
            "(The 1+1 sums avoid unsourced bare constants 2/3/4 while 1 is always an allowed formula number.) "
            "Do not add any slot steps after these three branches. Refer to years in prose with Kazakh words "
            "(үшінші жыл, төртінші жыл, бесінші жыл). Formula for year t is (t-1) + (inv - prior cumulative flow)/cf_t."
        )
    if tid == "discounted_payback":
        return (
            "STRUCTURE VERIFIED AGAINST SOLVER AND 30 FILLS: (1) `when` conditions use plain Python names WITHOUT "
            "curly braces (s_cum1, s_cum2, s_y, inv — never braces in `when`). (2) Solver's `s_y` across the 30 fills "
            "is ONLY ever 3, 4 or 5 — branches for year 1 or 2 (like s_cum1 >= 0) are never true on any fill and fail. "
            "(3) Compute PV slots pv1..pv5 and cumulative discounted flow slots cum1..cum5 unconditionally first "
            "(cum1 = pv1-inv or -inv+pv1, cum2 = cum1+pv2, etc. — all using params and earlier slot results). "
            "(4) Then write EXACTLY THREE mutually exclusive branch steps at the END with `when` equal to "
            "'s_y == 3', 's_y == 4', 's_y == 5' and UNIQUE slot names (yr3, yr4, yr5 — NEVER repeat the same slot name "
            "like ans across branches). Each branch's single [[...]] slot computes the exact integer year using ONLY "
            "allowed unit constant 1 sums: yr3 uses 1+1+1, yr4 uses 1+1+1+1, yr5 uses 1+1+1+1+1 (bare 3, 4, 5 are NOT "
            "in the question so they fail number provenance). Answer unit is жыл with round=0, so the last <calc> result "
            "on every row is exactly 3, 4 or 5 matching Python. Put these 3 branches LAST with NO later slot steps. "
            "Write the year in Kazakh words in branch prose (үшінші жыл, төртінші жыл, бесінші жыл) — never type raw 3, 4, 5."
        )
    if tid == "bond_accrued_coupon":
        return (
            "STRUCTURE VERIFIED: Use exactly 3 clean steps with these slots: step 1 yearly coupon "
            "[[c|{face}*{cr}/100]] теңге; step 2 days under 30/360 using month/day params m1, m2, d1, d2 directly: "
            "[[days|({m2}-{m1})*30+({d2}-{d1})]] күн (m1, m2, d1, d2 are numeric params; mdiff/ddiff are solver step "
            "names and cannot be used in slots). Step 3 accrued coupon [[acc|{c}/360*{days}]] теңге. "
            "NEVER write '30-ға' in prose (suffix on bare digits is banned — write «отызға» or «30 күнге көбейтіп» with "
            "suffix on the word). Do not write hyphen suffixes on any bare number. Units for inputs face/coupon match param_units."
        )
    return "(no extra per-template structural hints)"


def non_prose_spec(tid: str) -> dict:
    tpl, rows = _template_context(tid)
    sample = rows[0]
    hidden = hidden_var_names(tpl)
    numeric_params = sorted(
        k for k, v in sample["params"].items()
        if isinstance(v, (int, float)) and not isinstance(v, bool) and k not in hidden
    )
    all_params = prose_param_names(tpl, sample)
    solver_name = tpl.get("solver", tpl["id"])
    return {
        "template_id": tid,
        "area": tpl["area"],
        "difficulty": tpl["difficulty"],
        "answer_unit": tpl["unit"],
        "answer_unit_hint": tpl.get("unit_hint"),
        "round_decimals": tpl["round"],
        "has_rounding_sentence": bool(tpl.get("round_sentence", True)),
        "rounding_sentence": (
            v1.rounding_sentence(tpl["round"], tpl.get("unit_hint")) if tpl.get("round_sentence", True) else None
        ),
        "whole_periods_rounded_up": tid in v2gen.ROUNDED_UP,
        "numeric_param_names": numeric_params,
        "all_param_names_for_prose": all_params,
        "param_units": param_units(tpl),
        "param_labels": param_labels(tpl),
        "writer_hints": writer_hints_for(tid),
        "solver_step_names": sorted(sample["steps"].keys()),
        "vars_spec": tpl.get("vars") or {},
        "derived_spec": tpl.get("derived") or {},
        "sample_constraints": tpl.get("checks") or [],
        "solver_python_source": solver_source(tpl),
        "solver_name": solver_name,
        "constants_for_expressions": CONSTANTS,
    }


def yaml_steps_lines(draft_steps) -> list:
    """Kept as a small helper alias for tests/readers."""
    from .schemas import to_yaml_steps

    return to_yaml_steps(draft_steps)
