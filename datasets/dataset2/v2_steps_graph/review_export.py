"""Independent item-review packet export and review.jsonl compiler (offline, code only).

Exports EVERY non-LEFT_OUT rendered row of candidate accepted steps (re-rendered deterministically
through v2gen.convert / validate_steps, never read from out/v2/ production paths) into gitignored
review batch files under v2_steps_runs/review_packets/.

After the agent reads every batch and writes review_items.jsonl with one {"id", "decision", ...}
per row, compile_review() verifies 100% row coverage (no missing, duplicate or unknown row IDs) and
writes per-template review.jsonl for merge.py. A template gets "accept" ONLY when every included
row is "accept"; templates with any rejected row get "reject" and cannot be merged by merge.py.

CLI:
    uv run python dataset2/v2_steps_graph/review_export.py export \
        --input run1/accepted_steps.jsonl,run2/accepted_steps.jsonl \
        --out-dir dataset2/v2_steps_runs/review_packets/run_x --batch-size 40
    uv run python dataset2/v2_steps_graph/review_export.py compile \
        --dir dataset2/v2_steps_runs/review_packets/run_x
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

if str(Path(__file__).resolve().parents[1]) not in sys.path:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from v2_steps_graph.common import read_jsonl, v1, write_jsonl  # noqa: E402
from v2_steps_graph.schemas import AcceptedSteps  # noqa: E402
from v2_steps_graph.specs import TEMPLATES_V2, load_v1_templates  # noqa: E402
from v2_steps_graph.validation import validate_steps  # noqa: E402


def export_batches(
    approved: list[dict],
    out_dir: Path,
    *,
    batch_size: int = 40,
    existing_v2_ids: set[str] | None = None,
    left_out_tuples: set[tuple[str, int]] | None = None,
) -> dict:
    """Render and write compact review batches plus a manifest. Refuses existing/duplicate/mock IDs."""
    from v2_steps_graph.common import v2gen

    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    existing = set(existing_v2_ids or [])
    v2_left_out = set(left_out_tuples if left_out_tuples is not None else v2gen.LEFT_OUT)
    tpls = {t["id"]: t for t in load_v1_templates()}
    seen_ids: set[str] = set()

    all_packets: list[dict] = []
    per_template_expected: dict[str, int] = {}
    template_meta: dict[str, dict] = {}

    for raw in approved:
        rec = AcceptedSteps.model_validate(raw)
        tid = rec.template_id
        if tid in seen_ids:
            raise ValueError(f"duplicate candidate template_id in review export: {tid}")
        seen_ids.add(tid)
        if tid in existing:
            raise ValueError(f"refusing review export for already-converted template {tid}")
        if rec.provenance.mock:
            raise ValueError(f"refusing review export for mock-generated candidate {tid}")
        tpl = tpls[tid]
        res = validate_steps(
            tpl, rec.steps, check_leak=False, allow_left_out=set(rec.left_out_fills)
        )
        if res["errors"]:
            raise ValueError(f"{tid}: candidate fails deterministic validation: {res['errors'][:3]}")
        rows = res["rows"]
        excluded_fills = sorted(rec.left_out_fills)
        # Verify recorded left_out_fills match validation's verified skips.
        if set(res["left_out_fills"]) != set(excluded_fills):
            raise ValueError(f"{tid}: left_out_fills mismatch {excluded_fills} vs {res['left_out_fills']}")
        # Verify skipped LEFT_OUT rows are excluded only via declared v2gen.LEFT_OUT tuples.
        undeclared = [
            f for f in excluded_fills
            if (tid, f) not in v2_left_out
        ]
        per_template_expected[tid] = len(rows)
        template_meta[tid] = {
            "left_out_fills": excluded_fills,
            "left_out_in_generate_v2_left_out": all((tid, f) in v2_left_out for f in excluded_fills),
            "undeclared_left_out_fills": undeclared,
            "blind_mismatches": rec.blind_mismatches,
            "run_id": rec.provenance.run_id,
            "models": rec.provenance.models,
            "prompt_versions": rec.provenance.prompt_versions,
            "attempts": rec.provenance.attempts,
        }
        for r in rows:
            all_packets.append({
                "id": r["id"],
                "template_id": tid,
                "fill": r["fill"],
                "difficulty": r["difficulty"],
                "split": r["split"],
                "question": r["question"],
                "solution": r["solution"],
                "answer": r["answer"],
                "answer_text": r["answer_text"],
                "unit": tpl["unit"],
                "blind_mismatches_for_template": rec.blind_mismatches,
            })

    batch_files: list[str] = []
    for i in range(0, len(all_packets), batch_size):
        chunk = all_packets[i:i + batch_size]
        name = f"batch_{i // batch_size + 1:02d}.jsonl"
        write_jsonl(out_dir / name, chunk)
        batch_files.append(name)

    manifest = {
        "out_dir": str(out_dir),
        "total_templates": len(per_template_expected),
        "total_rows": len(all_packets),
        "batch_size": batch_size,
        "batch_files": batch_files,
        "expected_template_ids": sorted(per_template_expected),
        "per_template_row_counts": per_template_expected,
        "all_row_ids": [p["id"] for p in all_packets],
        "template_meta": template_meta,
        "templates_with_undeclared_left_out": sorted(
            tid for tid, m in template_meta.items() if m["undeclared_left_out_fills"]
        ),
        "templates_with_left_out_not_yet_in_generate_v2": sorted(
            tid for tid, m in template_meta.items()
            if m["left_out_fills"] and not m["left_out_in_generate_v2_left_out"]
        ),
    }
    (out_dir / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    return manifest


def compile_review(out_dir: Path) -> dict:
    """Validate per-row review coverage and write per-template review.jsonl for merge.py."""
    out_dir = Path(out_dir)
    manifest = json.loads((out_dir / "manifest.json").read_text(encoding="utf-8"))
    items = read_jsonl(out_dir / "review_items.jsonl")

    by_id: dict[str, dict] = {}
    duplicates: list[str] = []
    for it in items:
        rid = it["id"]
        if rid in by_id:
            duplicates.append(rid)
        by_id[rid] = it
    expected_ids = set(manifest["all_row_ids"])
    missing = sorted(expected_ids - set(by_id))
    unknown = sorted(set(by_id) - expected_ids)
    if duplicates or missing or unknown:
        raise ValueError(
            f"review coverage incomplete: duplicates={duplicates[:5]} ({len(duplicates)}), "
            f"missing={missing[:5]} ({len(missing)}), unknown={unknown[:5]} ({len(unknown)})"
        )
    bad_decisions = [i["id"] for i in items if i.get("decision") not in ("accept", "reject")]
    if bad_decisions:
        raise ValueError(f"review rows with invalid decision: {bad_decisions[:5]}")

    row_to_tpl: dict[str, str] = {}
    for fn in manifest["batch_files"]:
        for r in read_jsonl(out_dir / fn):
            row_to_tpl[r["id"]] = r["template_id"]
    if set(row_to_tpl) != expected_ids:
        raise ValueError("batch files on disk do not match manifest row IDs (re-export before reviewing)")

    decisions_by_tpl: dict[str, list[str]] = {tid: [] for tid in manifest["expected_template_ids"]}
    rejected_examples: dict[str, list[str]] = {}
    for rid in manifest["all_row_ids"]:
        it = by_id[rid]
        tid = row_to_tpl[rid]
        decisions_by_tpl[tid].append(it["decision"])
        if it["decision"] == "reject":
            rejected_examples.setdefault(tid, []).append(rid)

    review_records = []
    for tid in manifest["expected_template_ids"]:
        ds = decisions_by_tpl[tid]
        assert len(ds) == manifest["per_template_row_counts"][tid], tid
        ok = bool(ds) and all(d == "accept" for d in ds)
        rec = {"template_id": tid, "decision": "accept" if ok else "reject"}
        if not ok:
            rec["rejected_rows"] = rejected_examples.get(tid, [])[:20]
            rec["reason"] = "at least one rendered row rejected in independent item review"
        review_records.append(rec)

    write_jsonl(out_dir / "review.jsonl", review_records)
    n_acc_rows = sum(1 for it in items if it["decision"] == "accept")
    summary = {
        "templates_total": len(review_records),
        "templates_accepted": sum(1 for r in review_records if r["decision"] == "accept"),
        "templates_rejected": sum(1 for r in review_records if r["decision"] == "reject"),
        "rows_total_reviewed": len(items),
        "rows_accept": n_acc_rows,
        "rows_reject": len(items) - n_acc_rows,
        "accepted_template_ids": [r["template_id"] for r in review_records if r["decision"] == "accept"],
        "rejected_template_ids": [r["template_id"] for r in review_records if r["decision"] == "reject"],
    }
    (out_dir / "review_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return summary


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    ex = sub.add_parser("export")
    ex.add_argument("--input", required=True, help="comma-separated accepted_steps.jsonl paths")
    ex.add_argument("--out-dir", required=True)
    ex.add_argument("--batch-size", type=int, default=40)
    cp = sub.add_parser("compile")
    cp.add_argument("--dir", required=True)
    a = ap.parse_args(argv)

    if a.cmd == "export":
        approved = []
        for p in a.input.split(","):
            approved.extend(read_jsonl(p.strip()))
        import yaml

        existing_ids = {t["id"] for t in yaml.safe_load(TEMPLATES_V2.read_text(encoding="utf-8"))["templates"]}
        manifest = export_batches(approved, Path(a.out_dir), batch_size=a.batch_size, existing_v2_ids=existing_ids)
        print(json.dumps({k: v for k, v in manifest.items() if k not in ("all_row_ids", "template_meta")}, indent=2))
        return 0
    summary = compile_review(Path(a.dir))
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0 if summary["templates_rejected"] == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
