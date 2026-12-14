"""After a run: dedup, letter balance, review sheet CSV, blocklist update, report (DESIGN §8, §9).

Run from benchmark/:
    uv run python track_a/postprocess.py --run pilot-01

Writes runs/<run>/final_candidates.jsonl (deduplicated, gold letters balanced) and
runs/<run>/review_sheet.csv (UTF-8 with BOM, opens in Excel), adds every source used to
sources/benchmark_blocklist.yaml, and refreshes runs/<run>/report.md.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import random
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import yaml  # noqa: E402

from report import credits_left, write_report  # noqa: E402
from runtime import bench_path, load_config, load_env, run_dir  # noqa: E402
from schemas import LETTERS  # noqa: E402
from tools.terms import term_stem  # noqa: E402

SIMILARITY = 0.8
REVIEW_COLUMNS = ["correctness_1_3", "single_answer_1_3", "naturalness_1_3", "term_dependence_1_3",
                  "decision_accept_edit_reject", "edited_question_kk", "edited_options_kk", "reviewer_notes"]


def _read(path: Path) -> list[dict]:
    if not path.exists():
        return []
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def mean_score(item: dict) -> float:
    vals = [v for s in item["critic_scores"].values() for v in s.values()]
    return sum(vals) / len(vals) if vals else 0.0


def item_text(item: dict) -> str:
    return " ".join([item["question_kk"], *item["options_kk"].values()])


def char_ngrams(text: str, n: int = 5) -> Counter:
    t = " ".join(text.lower().split())
    return Counter(t[i : i + n] for i in range(max(0, len(t) - n + 1)))


def tfidf_cosine_pairs(texts: list[str], n: int = 5) -> dict[tuple[int, int], float]:
    """Character n-gram TF-IDF cosine for every pair (small inputs only)."""
    grams = [char_ngrams(t, n) for t in texts]
    df = Counter(g for gs in grams for g in gs)
    N = len(texts)
    vecs = []
    for gs in grams:
        v = {g: c * (math.log((1 + N) / (1 + df[g])) + 1) for g, c in gs.items()}
        norm = math.sqrt(sum(x * x for x in v.values())) or 1.0
        vecs.append({g: x / norm for g, x in v.items()})
    out = {}
    for i in range(N):
        for j in range(i + 1, N):
            a, b = vecs[i], vecs[j]
            if len(a) > len(b):
                a, b = b, a
            out[(i, j)] = sum(x * b.get(g, 0.0) for g, x in a.items())
    return out


def dedup(items: list[dict], stems: dict[str, str]) -> tuple[list[dict], list[dict]]:
    """Same term stem and subtype -> keep the higher mean critic score (then the lower id).
    Returns (kept, dropped). Near-duplicates (cosine > 0.8) are flagged, not dropped: the
    reviewer picks one."""
    groups: dict[tuple, list[dict]] = {}
    for it in sorted(items, key=lambda x: x["id"]):
        key = (stems.get(it["provenance"]["concept_id"]) or term_stem(it["key_terms_kk"][0] if it["key_terms_kk"] else it["id"]), it["subtype"])
        groups.setdefault(key, []).append(it)
    kept, dropped = [], []
    for g in groups.values():
        g = sorted(g, key=lambda x: (-mean_score(x), x["id"]))
        kept.append(g[0])
        dropped.extend({**d, "dropped_for": g[0]["id"]} for d in g[1:])
    kept.sort(key=lambda x: x["id"])
    sims = tfidf_cosine_pairs([item_text(x) for x in kept])
    for (i, j), s in sims.items():
        if s > SIMILARITY:
            kept[i].setdefault("near_duplicates", []).append(kept[j]["id"])
            kept[j].setdefault("near_duplicates", []).append(kept[i]["id"])
    return kept, dropped


def balance_letters(items: list[dict], seed: int) -> list[dict]:
    """Move each gold option to a target letter so letters are as equal as possible (seeded).
    Only the gold option and the option at the target letter swap places."""
    targets = [LETTERS[i % 4] for i in range(len(items))]
    random.Random(f"{seed}:letters").shuffle(targets)
    out = []
    for it, t in zip(sorted(items, key=lambda x: x["id"]), targets):
        it = json.loads(json.dumps(it))
        g = it["answer"]
        if g != t:
            o = it["options_kk"]
            o[g], o[t] = o[t], o[g]
            it["answer"] = t
        out.append(it)
    return out


def write_sheet(items: list[dict], path: Path) -> None:
    cols = ["id", "topic", "subtype", "question_kk", "context_kk", "A", "B", "C", "D", "answer", "key_terms_kk",
            "evidence_quote", "source_id", "passage_id", "pages", "url", "critic_warnings", "validation_warnings",
            "critic_scores", "near_duplicates", *REVIEW_COLUMNS]
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        for it in items:
            w.writerow({
                "id": it["id"], "topic": it["topic"], "subtype": it["subtype"], "question_kk": it["question_kk"],
                "context_kk": it.get("context_kk") or "", **it["options_kk"], "answer": it["answer"],
                "key_terms_kk": "; ".join(it["key_terms_kk"]), "evidence_quote": it["source"]["evidence_quote"],
                "source_id": it["source"]["source_id"], "passage_id": it["source"]["passage_id"],
                "pages": "-".join(str(p) for p in it["source"]["pages"]), "url": it["source"]["url"] or "",
                "critic_warnings": " | ".join(f'{i["code"]}@{i["location"]}: {i["explanation"]}' for i in it["critic_warnings"]),
                "validation_warnings": " | ".join(it.get("validation_warnings", [])),
                "critic_scores": json.dumps(it["critic_scores"], ensure_ascii=False),
                "near_duplicates": "; ".join(it.get("near_duplicates", [])),
                **{c: "" for c in REVIEW_COLUMNS},
            })


def update_blocklist(path: Path, source_ids: set[str], used_by: str = "track_a/candidates.jsonl") -> list[str]:
    """Add each source to the training blocklist (append-only; comments kept)."""
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    docs = {d["source_id"]: d for d in data.get("documents", [])}
    added, changed = [], False
    text = path.read_text(encoding="utf-8")
    for sid in sorted(source_ids):
        if sid not in docs:
            text = text.rstrip("\n") + f"\n  - source_id: {sid}\n    used_by: [{used_by}]\n"
            added.append(sid)
        elif used_by not in docs[sid].get("used_by", []):
            old = f"  - source_id: {sid}\n    used_by: [{', '.join(docs[sid]['used_by'])}]"
            if old in text:
                text = text.replace(old, f"  - source_id: {sid}\n    used_by: [{', '.join(docs[sid]['used_by'] + [used_by])}]")
                changed = True
    if added or changed:
        path.write_text(text, encoding="utf-8")
    return added


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--run", required=True)
    ap.add_argument("--config", default=None)
    ap.add_argument("--no-blocklist", action="store_true", help="don't touch sources/benchmark_blocklist.yaml")
    ap.add_argument("--offline", action="store_true", help="don't ask OpenRouter for the credit balance")
    a = ap.parse_args(argv)
    cfg = load_config(a.config)
    rd = run_dir(cfg, a.run)
    items = _read(rd / "candidates.jsonl")
    stems = {c["concept_id"]: c["term_stem"] for c in _read(rd / "concept_queue.jsonl")}
    kept, dropped = dedup(items, stems)
    final = balance_letters(kept, cfg["seed"])
    (rd / "final_candidates.jsonl").write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in final), encoding="utf-8")
    write_sheet(final, rd / "review_sheet.csv")
    print(f"items: {len(items)} -> {len(final)} after dedup ({len(dropped)} dropped); letters {dict(Counter(x['answer'] for x in final))}")
    print(f"review sheet: {rd / 'review_sheet.csv'}")
    if not a.no_blocklist and final:
        added = update_blocklist(bench_path(cfg, "blocklist"), {x["source"]["source_id"] for x in final})
        print(f"blocklist: added {added or 'nothing new'}")
    if not a.offline:
        load_env()
    print(f"report: {write_report(rd, cfg, None if a.offline else credits_left())}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
