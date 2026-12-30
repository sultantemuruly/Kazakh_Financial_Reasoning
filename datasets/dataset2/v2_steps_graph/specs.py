"""Queue and clean math specs for the remaining 29 dataset2 v2 templates.

The writer receives ONLY non-prose template facts: variable specs, derived expressions, numeric
constraints, solver Python source and constant names. It never receives v1 `wordings`, `given` or
`steps` strings from the prompt.
"""

from __future__ import annotations

import inspect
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


def non_prose_spec(tid: str) -> dict:
    tpl, rows = _template_context(tid)
    sample = rows[0]
    numeric_params = sorted(k for k, v in sample["params"].items() if isinstance(v, (int, float)))
    all_params = sorted(sample["params"].keys())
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
