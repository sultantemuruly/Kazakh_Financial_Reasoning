"""DESIGN §7 critic checks, run after Sultan has reviewed the pilot sheet.

Run from benchmark/:
    uv run python track_a/pilot_checks.py --run pilot-01 --sheet track_a/runs/pilot-01/review_sheet.csv \
        --flawed track_a/runs/pilot-01/flawed_copies.jsonl

Inputs
- the review sheet with `decision_accept_edit_reject` filled in (accept / edit / reject);
- a JSONL file of hand-made flawed copies, one per line:
  {"id": "<item id>", "flaw": "second_correct" | "grammar" | "term_misused" | ...,
   "question_kk": ..., "options_kk": {"A": ...}, "answer": ..., "context_kk": ...}
  Only the fields given replace the good item's fields.

Code adds a key-swap copy of each good item (the key moved to a wrong option, seeded). Both
critics then review the good items and every flawed copy. Reported per critic:
1. flawed copies flagged (verdict != pass or blind answer != key), target >= 80%
2. good items passed (pass, no ERROR, blind answer == key), target >= 80%
3. blind-solve accuracy on reviewer-accepted items, target >= 90%
4. agreement with the reviewer on pass/revise over the pilot items, target >= 75%
   (reviewer accept = pass; edit or reject = revise; the critic's verdict is from the run).
"""

from __future__ import annotations

import argparse
import csv
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from nodes.critic import critique_item  # noqa: E402
from runtime import Runtime, build_runtime, load_config, run_dir  # noqa: E402
from schemas import LETTERS, RenderedItem  # noqa: E402

CRITICS = ("critic_a", "critic_b")
TARGETS = {"flawed_flagged": 0.8, "good_passed": 0.8, "blind_accuracy": 0.9, "agreement": 0.75}


def read_sheet(path: Path) -> dict[str, str]:
    with open(path, encoding="utf-8-sig", newline="") as f:
        return {r["id"]: (r.get("decision_accept_edit_reject") or "").strip().lower() for r in csv.DictReader(f)}


def read_jsonl(path: Path) -> list[dict]:
    if not path or not path.exists():
        return []
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def notes_for(item: dict, attempt: dict) -> tuple[dict[str, str], str]:
    """Writer's distractor notes re-keyed to the item's (possibly re-balanced) letters, by text."""
    old = attempt["item"]
    by_text = {old["options_kk"][L]: old["distractor_notes"][L] for L in LETTERS}
    notes = {L: by_text.get(item["options_kk"][L], "(no note)") for L in LETTERS}
    return notes, attempt["draft"]["rationale"]


def to_rendered(item: dict, notes: dict[str, str]) -> RenderedItem:
    return RenderedItem(question_kk=item["question_kk"], context_kk=item.get("context_kk"),
                        options_kk=item["options_kk"], answer=item["answer"], distractor_notes=notes)


def key_swap(item: dict, notes: dict[str, str], seed: int) -> tuple[dict, dict[str, str]]:
    """Copy with the key moved to a wrong option; notes swapped to stay consistent with the key."""
    rng = random.Random(f"{seed}:{item['id']}:swap")
    wrong = rng.choice([L for L in LETTERS if L != item["answer"]])
    new = {**item, "answer": wrong}
    n = dict(notes)
    n[wrong], n[item["answer"]] = notes[item["answer"]], notes[wrong]
    return new, n


def evaluate(rt: Runtime, sheet: dict[str, str], flawed: list[dict], seed: int, n_swap: int = 10) -> dict:
    items = {x["id"]: x for x in rt.read_jsonl("final_candidates.jsonl") or rt.read_jsonl("candidates.jsonl")}
    attempts = {}
    for a in rt.read_jsonl("attempts.jsonl"):
        if a["concept_id"] not in attempts or a["attempt"] > attempts[a["concept_id"]]["attempt"]:
            attempts[a["concept_id"]] = a
    good_ids = sorted(i for i, d in sheet.items() if d in ("accept", "edit") and i in items)
    swap_ids = sorted(random.Random(f"{seed}:swapsample").sample(good_ids, min(n_swap, len(good_ids))))

    cases = []  # (case_id, kind, flaw, item, notes, rationale)
    for iid in good_ids:
        it = items[iid]
        notes, rat = notes_for(it, attempts[it["provenance"]["concept_id"]])
        cases.append((f"{iid}#good", "good", None, it, notes, rat))
        if iid in swap_ids:
            s_it, s_notes = key_swap(it, notes, seed)
            cases.append((f"{iid}#key_swap", "flawed", "key_swap", s_it, s_notes, "(not provided)"))
    for k, f in enumerate(flawed):
        base = items.get(f["id"])
        if base is None:
            continue
        notes, _ = notes_for(base, attempts[base["provenance"]["concept_id"]])
        it = {**base, **{key: f[key] for key in ("question_kk", "options_kk", "answer", "context_kk") if key in f}}
        cases.append((f"{f['id']}#{f.get('flaw', 'flaw')}{k}", "flawed", f.get("flaw", "flaw"), it, notes, "(not provided)"))

    results = []
    for case_id, kind, flaw, it, notes, rat in cases:
        rendered = to_rendered(it, notes)
        passage = rt.index.get_passage(it["source"]["passage_id"])
        for role in CRITICS:
            v = critique_item(rt, role, rendered, passage, it["subtype"], rat, f"pilot:{case_id}", 1, node_prefix=f"pilot_{role}")
            errors = [i for i in v.issues if i.severity == "ERROR"]
            results.append({
                "case": case_id, "kind": kind, "flaw": flaw, "critic": role, "verdict": v.verdict,
                "blind": v.blind.answer, "key": rendered.answer, "errors": [i.code for i in errors],
                "flagged": v.verdict != "pass" or v.blind.answer != rendered.answer or bool(errors),
            })
    rt.run_dir.joinpath("pilot_checks.jsonl").write_text(
        "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in results), encoding="utf-8")

    # agreement: the run's final-attempt verdicts on every reviewed pilot item
    agree = {c: [0, 0] for c in CRITICS}
    for iid, d in sheet.items():
        if d not in ("accept", "edit", "reject") or iid not in items:
            continue
        att = attempts[items[iid]["provenance"]["concept_id"]]
        human_pass = d == "accept"
        for cr in att["critiques"]:
            if cr["critic"] in agree:
                agree[cr["critic"]][0] += (cr["verdict"] == "pass") == human_pass
                agree[cr["critic"]][1] += 1

    metrics = {}
    for role in CRITICS:
        rs = [r for r in results if r["critic"] == role]
        fl = [r for r in rs if r["kind"] == "flawed"]
        gd = [r for r in rs if r["kind"] == "good"]
        metrics[role] = {
            "flawed_flagged": (sum(r["flagged"] for r in fl), len(fl)),
            "good_passed": (sum(not r["flagged"] for r in gd), len(gd)),
            "blind_accuracy": (sum(r["blind"] == r["key"] for r in gd), len(gd)),
            "agreement": tuple(agree[role]),
            "by_flaw": {f: (sum(r["flagged"] for r in fl if r["flaw"] == f), sum(1 for r in fl if r["flaw"] == f))
                        for f in sorted({r["flaw"] for r in fl})},
        }
    return metrics


def write_md(rd: Path, metrics: dict) -> Path:
    L = ["# Pilot critic checks (DESIGN §7)", "",
         "| critic | flawed flagged (≥80%) | good passed (≥80%) | blind accuracy (≥90%) | agreement with reviewer (≥75%) |",
         "|---|---|---|---|---|"]

    def cell(k, v):
        n, d = v
        if not d:
            return "n/a"
        ok = "✅" if n / d >= TARGETS[k] else "❌"
        return f"{ok} {n}/{d} ({n / d:.0%})"

    for role, m in metrics.items():
        L.append(f"| {role} | " + " | ".join(cell(k, m[k]) for k in TARGETS) + " |")
    L += ["", "Flawed copies flagged, by flaw type:", ""]
    for role, m in metrics.items():
        L.append(f"- {role}: " + ", ".join(f"{f} {n}/{d}" for f, (n, d) in m["by_flaw"].items()))
    L += ["", "Note: the run only saves items both critics passed, so agreement is measured on those items "
          "(it equals the share the reviewer accepted). A critic that fails a target is swapped per DESIGN §7."]
    p = rd / "pilot_checks.md"
    p.write_text("\n".join(L) + "\n", encoding="utf-8")
    return p


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--run", required=True)
    ap.add_argument("--sheet", default=None)
    ap.add_argument("--flawed", default=None)
    ap.add_argument("--n-swap", type=int, default=10)
    ap.add_argument("--mock", action="store_true")
    ap.add_argument("--config", default=None)
    a = ap.parse_args(argv)
    cfg = load_config(a.config)
    rd = run_dir(cfg, a.run)
    script = None
    if a.mock:
        from mock import MockScript

        script = MockScript()
    rt = build_runtime(cfg, a.run, mock_script=script)
    sheet = read_sheet(Path(a.sheet) if a.sheet else rd / "review_sheet.csv")
    metrics = evaluate(rt, sheet, read_jsonl(Path(a.flawed)) if a.flawed else [], cfg["seed"], a.n_swap)
    print(f"report: {write_md(rd, metrics)}")
    print(json.dumps(metrics, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
