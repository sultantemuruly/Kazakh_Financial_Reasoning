"""Write a blind-labelling pack for an external reviewer (a person or another model).

Run from benchmark/:
    uv run python track_a/label_pack.py --run pilot-04

Reads runs/<run>/final_candidates.jsonl (or candidates.jsonl) and the passages, and writes
runs/<run>/gpt_label_pack.md (gitignored): for each item its id, subtype, topic, key term,
source passage, the excerpt if shown, question, options and key, then the style guide §8
Track A critic block (the rules) and §2 (preferred terms). No critic verdicts, scores or
writer notes go in, so they cannot bias the reviewer. No network calls.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from runtime import bench_path, load_config  # noqa: E402
from tools import terms  # noqa: E402
from tools.passages import load_passages  # noqa: E402

INSTRUCTIONS = (
    "For each item, apply the rules at the end (style guide §8, Track A critic block) and give: verdict "
    "(pass / revise / concept_unusable) and each problem as code, severity (ERROR or WARNING), location and a "
    "one-line reason. Check terms against the preferred-terms list (§2) after the rules. The source passage is "
    "what the item is grounded in; the test taker sees only the excerpt (if any), the question and the options."
)


def build_pack(items: list[dict], passages: dict[str, str], style_guide: str | Path, run_id: str) -> str:
    out = [f"# {run_id}: {len(items)} Track A items for blind labelling", "", INSTRUCTIONS, ""]
    for n, it in enumerate(items, 1):
        out += ["---", "", f"## {n}. {it['id']}", "",
                f"- Subtype: {it['subtype']}", f"- Topic: {it['topic']}",
                f"- Key term(s): {', '.join(it.get('key_terms_kk') or [])}", "",
                "**Source passage**", "", passages.get(it["source"]["passage_id"], "(passage not found)").strip(), ""]
        if it.get("context_kk"):
            out += ["**Excerpt shown with the question**", "", it["context_kk"].strip(), ""]
        out += ["**Question**", "", it["question_kk"], ""]
        out += [f"{k}) {v}" for k, v in sorted(it["options_kk"].items())]
        out += ["", f"**Key:** {it['answer']}", ""]
    out += ["---", "", terms.named_section(style_guide, "Track A critic prompt block"), "",
            "---", "", terms.prompt_section(style_guide, "2"), ""]
    return "\n".join(out)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--run", required=True)
    ap.add_argument("--config", default=None)
    a = ap.parse_args(argv)
    cfg = load_config(a.config)
    run_dir = bench_path(cfg, "runs") / a.run
    src = run_dir / "final_candidates.jsonl"
    if not src.exists():
        src = run_dir / "candidates.jsonl"
    items = [json.loads(line) for line in src.read_text(encoding="utf-8").splitlines() if line.strip()]
    passages = {p["passage_id"]: p["text"] for p in load_passages(bench_path(cfg, "passages"), ("kk",))}
    out = run_dir / "gpt_label_pack.md"
    out.write_text(build_pack(items, passages, bench_path(cfg, "style_guide"), a.run), encoding="utf-8")
    print(f"{len(items)} items from {src.name} -> {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
