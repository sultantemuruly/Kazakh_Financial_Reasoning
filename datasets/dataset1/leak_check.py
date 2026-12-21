"""Leak check of a dataset1 run against the frozen benchmark (DESIGN.md §4). No LLM, no network.

    uv run python dataset1/leak_check.py --run pilot-01              # writes runs/<run>/leak.md
    uv run python dataset1/leak_check.py --run pilot-01 --calibrate  # also score the calibration set

Benchmark files are read only to avoid them. Three checks per accepted example:

  1. verbatim  normalised as in overlap/overlap.py (NFC, lower case, numbers as 0, Latin look-alikes
               fixed): any word 8-gram shared with a Track A item (question, context, options) or a
               Track B item or wording template; or 10% or more of its 13-grams in a blocklisted
               benchmark document.
  2. reworded  char 6-gram Jaccard, normalised as in dataset2/leak_check.py, between the example's
               question + answer and each Track A item's question + options; and, when the example
               shows an excerpt, between the excerpt and each Track A item's context. A score at or
               above `leak.jaccard_threshold` flags the example.
  3. terms     dataset1 terms that name a Track A key_terms_kk entry (same stem or the same content
               roots), and Track A items with such a term. Reported only, never used to drop.

An example whose excerpt names an excluded organisation (config `excluded_names`), or whose excerpt
does not contain the whole term (a mis-cut excerpt, docs/archive/dataset1_reviews/batch-02.md §9 P1), is flagged as well.

Flagged examples are marked in examples.jsonl (`leak_flagged`, `leak`); generate.py's later steps
and the final build drop them. A score under the threshold is not proof of zero leakage.

--calibrate scores dataset1/calibration/track_a_rewordings.jsonl (hand rewordings of Track A items:
same meaning, new sentences) against their own items and prints both score ranges, so a threshold
can be proposed between them. The threshold in config.yaml changes only with the user's approval.
"""

from __future__ import annotations

import argparse
import json
import statistics
import sys
from collections import Counter
from pathlib import Path

import yaml

if str(Path(__file__).resolve().parent) not in sys.path:  # as a script it is sys.path[0] already
    sys.path.insert(0, str(Path(__file__).resolve().parent))

from common import (  # noqa: E402
    BENCH, EXCERPT_LEAD, d2_leak, dpath, load_config, names_excluded, overlap_mod, read_jsonl, run_dir, same_term,
    source_of, term_phrase_in, write_jsonl,
)

TRACK_A_ITEMS = BENCH / "track_a" / "final" / "items.jsonl"
TRACK_B_ITEMS = BENCH / "track_b" / "items.jsonl"
TRACK_B_TEMPLATES = BENCH / "track_b" / "templates_kk.yaml"


# ---------------------------------------------------------------- example parts


def split_user(user: str) -> tuple[str | None, str]:
    """(excerpt or None, question) of a composed user turn."""
    if user.startswith(EXCERPT_LEAD):
        body = user[len(EXCERPT_LEAD):].strip()
        if "\n\n" in body:
            exc, q = body.rsplit("\n\n", 1)
            return exc.strip().strip("«»"), q.strip()
    return None, user


def example_parts(ex: dict) -> tuple[str | None, str, str]:
    exc, q = split_user(ex["messages"][0]["content"])
    return exc, q, ex["messages"][1]["content"]


# ---------------------------------------------------------------- benchmark side


class Benchmark:
    def __init__(self, cfg: dict, items_a: list[dict] | None = None, texts_b: list[tuple[str, str]] | None = None,
                 doc_texts: list[tuple[str, str]] | None = None):
        ov, lk, lc = overlap_mod(), d2_leak(), cfg["leak"]
        self.cfg = lc
        self.full_cfg = cfg
        self.items_a = items_a if items_a is not None else read_jsonl(TRACK_A_ITEMS)
        if texts_b is None:
            texts_b = [(it["id"], it["question"]) for it in read_jsonl(TRACK_B_ITEMS)]
            texts_b += ov.template_texts(yaml.safe_load(TRACK_B_TEMPLATES.read_text(encoding="utf-8")))
        item_texts = []
        for it in self.items_a:
            for part in [it.get("question_kk"), it.get("context_kk"), *(it.get("options_kk") or {}).values()]:
                if part:
                    item_texts.append((it["id"], part))
        item_texts += texts_b
        self.item_idx = ov.build_index(item_texts, lc["word_n"])
        self.doc_idx = ov.build_index(doc_texts if doc_texts is not None else ov.benchmark_doc_texts(), lc["doc_n"])
        self.qo = []   # (id, char grams of question + options)
        self.ctx = []  # (id, char grams of context)
        for it in self.items_a:
            qo = " ".join([it["question_kk"], *(it.get("options_kk") or {}).values()])
            self.qo.append((it["id"], lk.char_ngrams(lk.normalize(qo), lc["char_n"])))
            if it.get("context_kk"):
                self.ctx.append((it["id"], lk.char_ngrams(lk.normalize(it["context_kk"]), lc["char_n"])))
        self.by_id = {it["id"]: it for it in self.items_a}

    def best(self, text: str, table: list) -> tuple[float, str | None]:
        lk = d2_leak()
        g = lk.char_ngrams(lk.normalize(text), self.cfg["char_n"])
        best, ref = 0.0, None
        for iid, h in table:
            j = lk.jaccard(g, h)
            if j > best:
                best, ref = j, iid
        return best, ref

    def score_item(self, text: str, item_id: str) -> float:
        lk = d2_leak()
        g = lk.char_ngrams(lk.normalize(text), self.cfg["char_n"])
        return lk.jaccard(g, dict(self.qo)[item_id])

    def check(self, ex: dict) -> dict:
        ov, lc = overlap_mod(), self.cfg
        exc, q, a = example_parts(ex)
        full = ex["messages"][0]["content"] + " " + a
        toks = ov.tokens(full)
        shared = [" ".join(g) for g in ov.ngrams(toks, lc["word_n"]) if g in self.item_idx]
        grams = ov.ngrams(toks, lc["doc_n"])
        doc_share = (sum(1 for g in grams if g in self.doc_idx) / len(grams)) if grams else 0.0
        j_qa, ref_qa = self.best(q + " " + a, self.qo)
        j_ctx, ref_ctx = self.best(exc, self.ctx) if exc else (0.0, None)
        thr = lc["jaccard_threshold"]
        reasons = []
        if shared:
            reasons.append(f"shares a word {lc['word_n']}-gram with {self.item_idx[tuple(shared[0].split())]}")
        if doc_share >= lc["doc_share"]:
            reasons.append(f"{doc_share:.0%} of {lc['doc_n']}-grams in blocklisted documents")
        if j_qa >= thr:
            reasons.append(f"Jaccard {j_qa:.3f} with {ref_qa}")
        if j_ctx >= thr:
            reasons.append(f"excerpt Jaccard {j_ctx:.3f} with the context of {ref_ctx}")
        name = names_excluded(exc, source_of(ex.get("excerpt_passage_id") or ""), self.full_cfg) if exc else None
        if name:
            reasons.append(f"excerpt names an excluded organisation «{name}»")
        if exc and ex.get("term_kk") and not term_phrase_in(ex["term_kk"], exc):
            # a mis-cut excerpt (docs/archive/dataset1_reviews/batch-02.md §9 P1); the whole term as a phrase since the
            # dataset1 audit (AUDIT.md), not each word anywhere in the excerpt
            reasons.append("excerpt lacks the term")
        return {"shared_8grams": shared[:3], "doc_share": round(doc_share, 4), "jaccard": round(j_qa, 4),
                "jaccard_ref": ref_qa, "context_jaccard": round(j_ctx, 4), "context_ref": ref_ctx,
                "reasons": reasons, "flagged": bool(reasons)}


def term_overlap(terms: list[str], items_a: list[dict]) -> tuple[list[tuple[str, str]], set[str]]:
    """(dataset1 term, matching Track A key term) pairs, and the ids of Track A items with a match."""
    keys = [(it["id"], k) for it in items_a for k in it.get("key_terms_kk") or []]
    pairs, items = [], set()
    for t in sorted(set(terms)):
        hits = [(iid, k) for iid, k in keys if same_term(t, k)]
        if hits:
            pairs.append((t, hits[0][1]))
            items |= {iid for iid, _ in hits}
    return pairs, items


# ---------------------------------------------------------------- report


def pct(xs: list[float], p: float) -> float:
    if not xs:
        return 0.0
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(round(p * (len(xs) - 1))))]


def calibration(cfg: dict, bench: Benchmark, examples: list[dict]) -> dict:
    """Scores of the hand rewordings against their own items, and the pilot examples' best scores."""
    rows = read_jsonl(dpath(cfg, "calibration"))
    rew = []
    for r in rows:
        own = bench.score_item(r["user"] + " " + r["assistant"], r["track_a_id"])
        best, ref = bench.best(r["user"] + " " + r["assistant"], bench.qo)
        rew.append({"id": r["id"], "track_a_id": r["track_a_id"], "field": r["field"], "own": own, "best": best,
                    "best_ref": ref})
    pilot = [e["leak"]["jaccard"] for e in examples]
    lo_rew = min((r["own"] for r in rew), default=0.0)
    hi_pilot = max(pilot, default=0.0)
    proposal = round((lo_rew + hi_pilot) / 2, 2) if rew and pilot and lo_rew > hi_pilot else None
    return {"rewordings": rew, "pilot": pilot, "lo_rew": lo_rew, "hi_pilot": hi_pilot, "proposal": proposal}


def write_report(rd: Path, cfg: dict, examples: list[dict], pairs, items_hit: set, n_items: int, cal: dict | None) -> str:
    lc = cfg["leak"]
    flagged = [e for e in examples if e["leak"]["flagged"]]
    js = [e["leak"]["jaccard"] for e in examples]
    jc = [e["leak"]["context_jaccard"] for e in examples if e["with_passage"]]
    terms = sorted({e["term_kk"] for e in examples})
    lines = [
        f"# dataset1 run {rd.name}: leak check",
        "",
        "Written by `leak_check.py`. Checks of DESIGN.md §4 on every accepted example. A score under the "
        "threshold is not proof of zero leakage.",
        "",
        f"- Examples checked: {len(examples)}; **flagged: {len(flagged)}**",
        f"- Word {lc['word_n']}-grams shared with a Track A item (question, context, options) or a Track B item "
        f"or template: {sum(1 for e in examples if e['leak']['shared_8grams'])} examples",
        f"- {lc['doc_share']:.0%} or more of {lc['doc_n']}-grams in a blocklisted document: "
        f"{sum(1 for e in examples if e['leak']['doc_share'] >= lc['doc_share'])} examples "
        f"(max share {max((e['leak']['doc_share'] for e in examples), default=0):.3f})",
        f"- Char {lc['char_n']}-gram Jaccard, question + answer vs Track A question + options (threshold "
        f"{lc['jaccard_threshold']:.2f}): median {statistics.median(js) if js else 0:.3f}, "
        f"95th percentile {pct(js, 0.95):.3f}, max {max(js, default=0):.3f}",
        f"- Excerpt vs Track A context (examples with an excerpt, {len(jc)}): median "
        f"{statistics.median(jc) if jc else 0:.3f}, max {max(jc, default=0):.3f}",
        f"- Excerpt names an excluded organisation: "
        f"{sum(1 for e in examples if any('excluded organisation' in r for r in e['leak']['reasons']))} examples",
        f"- Excerpt lacks the term (the term's words never together in the excerpt shown): "
        f"{sum(1 for e in examples if 'excerpt lacks the term' in e['leak']['reasons'])} examples",
        "",
        "## Flagged examples",
        "",
    ]
    if flagged:
        lines += ["| id | reasons |", "|---|---|"]
        for e in flagged:
            lines.append(f"| `{e['id']}` | {'; '.join(e['leak']['reasons'])} |")
    else:
        lines.append("None.")
    top = sorted(examples, key=lambda e: -e["leak"]["jaccard"])[:10]
    lines += ["", "## Highest Jaccard scores", "", "| id | Jaccard | closest Track A item |", "|---|---:|---|"]
    for e in top:
        lines.append(f"| `{e['id']}` | {e['leak']['jaccard']:.3f} | `{e['leak']['jaccard_ref']}` |")
    lines += [
        "",
        "## Term overlap with Track A (reported only)",
        "",
        f"{len(pairs)} of {len(terms)} dataset1 terms name a Track A `key_terms_kk` entry (same stem or the same "
        f"content roots); {len(items_hit)} of {n_items} Track A items have a matching term.",
        "",
    ]
    if pairs:
        lines += ["| dataset1 term | Track A key term |", "|---|---|"]
        lines += [f"| {t} | {k} |" for t, k in pairs]
    if cal:
        lines += ["", "## Threshold calibration", "",
                  f"Hand rewordings of {len(cal['rewordings'])} Track A items "
                  "(`calibration/track_a_rewordings.jsonl`), scored against their own item, and this run's "
                  "examples, scored against their closest item.", "",
                  "| rewording | Track A item | field | Jaccard with own item | best over all items |",
                  "|---|---|---|---:|---:|"]
        for r in cal["rewordings"]:
            lines.append(f"| {r['id']} | `{r['track_a_id']}` | {r['field']} | {r['own']:.3f} | {r['best']:.3f} |")
        lines += ["", f"- Rewordings: min {cal['lo_rew']:.3f}, median "
                      f"{statistics.median([r['own'] for r in cal['rewordings']]):.3f}, "
                      f"max {max(r['own'] for r in cal['rewordings']):.3f}",
                  f"- Run examples: median {statistics.median(cal['pilot']) if cal['pilot'] else 0:.3f}, "
                  f"95th percentile {pct(cal['pilot'], 0.95):.3f}, max {cal['hi_pilot']:.3f}",
                  f"- Proposed threshold (midpoint of the gap): "
                  f"{cal['proposal'] if cal['proposal'] is not None else 'none: the ranges overlap'}",
                  f"- Threshold in use: {lc['jaccard_threshold']:.2f} (changed only with approval)"]
    text = "\n".join(lines) + "\n"
    (rd / "leak.md").write_text(text, encoding="utf-8")
    return text


def run(cfg: dict, rd: Path, calibrate: bool = False, bench: Benchmark | None = None) -> dict:
    examples = read_jsonl(rd / "examples.jsonl")
    bench = bench or Benchmark(cfg)
    for e in examples:
        e["leak"] = bench.check(e)
        e["leak_flagged"] = e["leak"]["flagged"]
    write_jsonl(rd / "examples.jsonl", examples)
    pairs, items_hit = term_overlap([e["term_kk"] for e in examples], bench.items_a)
    cal = calibration(cfg, bench, examples) if calibrate else None
    text = write_report(rd, cfg, examples, pairs, items_hit, len(bench.items_a), cal)
    return {"examples": examples, "pairs": pairs, "items_hit": items_hit, "calibration": cal, "report": text}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--run", required=True)
    ap.add_argument("--calibrate", action="store_true")
    ap.add_argument("--config", default=None)
    a = ap.parse_args(argv)
    cfg = load_config(a.config)
    rd = run_dir(cfg, a.run, create=False)
    if not (rd / "examples.jsonl").exists():
        print(f"{rd / 'examples.jsonl'} not found: run dataset1/generate.py --run {a.run} first")
        return 2
    res = run(cfg, rd, a.calibrate)
    flagged = sum(1 for e in res["examples"] if e["leak_flagged"])
    print(f"{len(res['examples'])} examples checked, {flagged} flagged -> {rd / 'leak.md'}")
    print(f"term overlap: {len(res['pairs'])} dataset1 terms match Track A key terms; "
          f"{len(res['items_hit'])} Track A items have a matching term")
    cal = res["calibration"]
    if cal:
        print("\ncalibration (char 6-gram Jaccard):")
        for r in cal["rewordings"]:
            print(f"  {r['id']} {r['track_a_id'][:60]:60s} own {r['own']:.3f} best {r['best']:.3f}")
        print(f"  rewordings: min {cal['lo_rew']:.3f} max {max(r['own'] for r in cal['rewordings']):.3f}")
        print(f"  run examples: median {statistics.median(cal['pilot']) if cal['pilot'] else 0:.3f} "
              f"p95 {pct(cal['pilot'], 0.95):.3f} max {cal['hi_pilot']:.3f}")
        print(f"  proposed threshold: {cal['proposal'] if cal['proposal'] is not None else 'none (ranges overlap)'}; "
              f"in use {cfg['leak']['jaccard_threshold']:.2f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
