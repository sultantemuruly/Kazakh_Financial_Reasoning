"""Guarded merge of reviewed, pipeline-accepted steps into a copy or into templates_v2_kk.yaml.

Default is a dry check (--write required to touch a file). Merging NEVER rewrites or reorders
existing YAML text: new entries are appended to the end of the `templates:` list, so the original
file content remains a byte-for-byte prefix. Existing entries are also proven to render identical
rows before and after the merge.

CLI (not run during pipeline development):
    uv run python dataset2/v2_steps_graph/merge.py --input <run>/accepted_steps.jsonl \
        --review-file <review.jsonl> --write
"""

from __future__ import annotations

import argparse
import sys
import textwrap
from pathlib import Path

import yaml

if str(Path(__file__).resolve().parents[1]) not in sys.path:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from v2_steps_graph.common import v1, v2gen
from v2_steps_graph.schemas import AcceptedSteps
from v2_steps_graph.specs import TEMPLATES_V2, forbidden_type_ids, load_v1_templates
from v2_steps_graph.validation import validate_steps


def read_review_decisions(path: Path) -> dict[str, str]:
    """review file is JSONL with records {"template_id": ..., "decision": "accept"|"reject"|...}."""
    import json

    out = {}
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if line.strip():
            r = json.loads(line)
            out[r["template_id"]] = r["decision"]
    return out


def _render_for_ids(steps_map: dict[str, list], ids: list[str]) -> list[dict]:
    tpls = [t for t in v1.load_templates() if t["id"] in ids]
    rows = []
    for tpl in tpls:
        steps = steps_map[tpl["id"]]
        rows.extend(
            v2gen.convert(r, tpl, steps)
            for r in v1.generate_template(tpl)
            if (tpl["id"], r["fill"]) not in v2gen.LEFT_OUT
        )
    return rows


def prepare_merged_text(
    base_text: str,
    approved: list[dict],
    review_decisions: dict[str, str] | None = None,
    *,
    require_review: bool = True,
    leak_index=None,
) -> tuple[str, dict]:
    base_yaml = yaml.safe_load(base_text)
    base_entries = base_yaml["templates"]
    existing_ids = [t["id"] for t in base_entries]

    records = [AcceptedSteps.model_validate(a) for a in approved]
    incoming_ids = [r.template_id for r in records]
    if len(set(incoming_ids)) != len(incoming_ids):
        raise ValueError("duplicate template_id in approved input")
    overlap = sorted(set(incoming_ids) & set(existing_ids))
    if overlap:
        raise ValueError(f"refusing to overwrite already-converted templates: {overlap}")
    forbidden = sorted(set(incoming_ids) & forbidden_type_ids())
    if forbidden:
        raise ValueError(f"refusing held-out / new-test types: {forbidden}")

    remaining_ids = [t["id"] for t in load_v1_templates() if t["id"] not in set(existing_ids)]
    unknown = sorted(set(incoming_ids) - set(remaining_ids))
    if unknown:
        raise ValueError(f"unknown or no-longer-remaining template IDs: {unknown}")

    if require_review:
        if review_decisions is None:
            raise ValueError("a review decision record (decision == 'accept') is required for every merged template")
        missing = [tid for tid in incoming_ids if review_decisions.get(tid) != "accept"]
        if missing:
            raise ValueError(f"templates lacking an explicit 'accept' review decision: {missing}")

    v1_by_id = {t["id"]: t for t in load_v1_templates()}
    clean_new: list[dict] = []
    for rec in records:
        if rec.provenance.mock:
            raise ValueError(f"{rec.template_id}: mock-generated steps cannot be merged into real dataset files")
        tpl = v1_by_id[rec.template_id]
        if rec.solver and rec.solver in forbidden_type_ids():
            raise ValueError(f"{rec.template_id}: solver {rec.solver} is a held-out or new-test type")
        res = validate_steps(
            tpl, rec.steps, leak_index=leak_index, check_leak=leak_index is not None,
            allow_left_out=set(rec.left_out_fills),
        )
        if res["errors"]:
            raise ValueError(f"{rec.template_id}: failed deterministic validation at merge time: {res['errors'][:3]}")
        if set(res.get("left_out_fills") or []) != set(rec.left_out_fills):
            raise ValueError(
                f"{rec.template_id}: recorded left_out_fills {rec.left_out_fills} do not match verified "
                f"rounding-tie exclusions {res.get('left_out_fills')}"
            )
        entry = {"id": rec.template_id}
        if rec.solver:
            entry["solver"] = rec.solver
        entry["steps"] = rec.steps
        clean_new.append(entry)

    # Verify existing entries render byte-identical dicts before vs after adding new ones.
    base_steps_map = {t["id"]: t["steps"] for t in base_entries}
    after_map = {**base_steps_map, **{e["id"]: e["steps"] for e in clean_new}}
    before_rows = _render_for_ids(base_steps_map, existing_ids)
    after_rows = [r for r in _render_for_ids(after_map, existing_ids)]
    if before_rows != after_rows:
        raise RuntimeError("internal error: existing template rows changed during merge preparation")

    class IndentedDumper(yaml.SafeDumper):
        def increase_indent(self, flow=False, indentless=False):
            return super().increase_indent(flow, False)

    suffix_blocks = []
    for e in clean_new:
        block = yaml.dump([e], Dumper=IndentedDumper, sort_keys=False, allow_unicode=True, width=120).rstrip("\n")
        suffix_blocks.append(textwrap.indent(block, "  "))
    text = base_text
    if not text.endswith("\n"):
        text += "\n"
    if clean_new:
        text += "\n  # --- added by v2_steps_graph after pipeline checks and independent item review ---\n\n"
        text += "\n\n".join(suffix_blocks) + "\n"

    summary = {
        "existing_count": len(existing_ids), "added_count": len(clean_new),
        "total_count": len(existing_ids) + len(clean_new),
        "added_ids": [e["id"] for e in clean_new],
        "original_bytes_preserved_as_prefix": text.startswith(base_text),
    }
    return text, summary


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--input", required=True, help="accepted_steps.jsonl from one or more run dirs (comma-separated)")
    ap.add_argument("--review-file", required=True, help="JSONL of independent review decisions")
    ap.add_argument("--base", default=str(TEMPLATES_V2))
    ap.add_argument("--out", default=None, help="write merged YAML to this path instead of --base")
    ap.add_argument("--write", action="store_true", help="actually write the output (default: dry check only)")
    args = ap.parse_args(argv)

    import json

    approved = []
    for p in args.input.split(","):
        for line in Path(p.strip()).read_text(encoding="utf-8").splitlines():
            if line.strip():
                approved.append(json.loads(line))
    decisions = read_review_decisions(Path(args.review_file))
    base_text = Path(args.base).read_text(encoding="utf-8")
    text, summary = prepare_merged_text(base_text, approved, decisions, require_review=True)
    target = Path(args.out or args.base)
    print(summary)
    if args.write:
        target.write_text(text, encoding="utf-8")
        print(f"wrote {target}")
    else:
        print("dry check only (pass --write to save)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
