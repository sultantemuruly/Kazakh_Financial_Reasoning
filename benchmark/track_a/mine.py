"""Stage 1: filter passages -> mine concept candidates -> build the concept queue (DESIGN §2).

Run from benchmark/:
    uv run python track_a/mine.py --run pilot-01 --per-topic 5 --concepts 20
    uv run python track_a/mine.py --run mock-01 --mock          # no network
    uv run python track_a/mine.py --run pilot-01 --dry-run      # planned calls and cost only

Writes runs/<run>/mined_candidates.jsonl and runs/<run>/concept_queue.jsonl.
"""

from __future__ import annotations

import argparse
import json
import random
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from llm import CallMeta, OutputValidationError  # noqa: E402
from prompts import fill  # noqa: E402
from runtime import Runtime, build_runtime, load_config  # noqa: E402
from schemas import Concept, ConceptCandidate, MinerOutput  # noqa: E402
from tools.checks import quote_in_passage, same_concept, term_present  # noqa: E402
from tools.passages import WORD, digit_share, filter_passages  # noqa: E402
from tools.terms import term_stem  # noqa: E402


def sample_passages(passages: list[dict], per_topic: int, seed: int) -> list[dict]:
    """Seeded sample of up to `per_topic` filtered passages per topic, sorted by passage id."""
    by_topic: dict[str, list[dict]] = {}
    for p in sorted(passages, key=lambda p: p["passage_id"]):
        by_topic.setdefault(p["topic"], []).append(p)
    out = []
    for topic in sorted(by_topic):
        rows = by_topic[topic]
        rng = random.Random(f"{seed}:{topic}")
        out.extend(rows if len(rows) <= per_topic else rng.sample(rows, per_topic))
    return sorted(out, key=lambda p: p["passage_id"])


def miner_messages(rt: Runtime, p: dict) -> list[dict]:
    pr = rt.prompt("mine")
    user = fill(pr["user"], passage_id=p["passage_id"], source_id=p["source_id"],
                section_title=p.get("section_title") or "", text=p["text"])
    return [{"role": "system", "content": pr["system"]}, {"role": "user", "content": user}]


def check_candidate(
    c: ConceptCandidate, passage: dict, max_quote_words: int,
    reject_terms: list[str] | None = None, min_confusables: int = 0,
) -> str | None:
    """Reason to drop a candidate, or None to keep it. `reject_terms` are regexes matched
    against the term (config mining.reject_term_patterns)."""
    if not c.term_kk.strip():
        return "empty term"
    if c.is_company_specific:
        return "company specific"
    for pat in reject_terms or []:
        if re.search(pat, c.term_kk, re.I):
            return f"rejected term pattern: {pat}"
    if len([t for t in c.confusable_terms_kk if t.strip()]) < min_confusables:
        return f"fewer than {min_confusables} confusable terms"
    if not quote_in_passage(c.evidence_quote, passage["text"]):
        return "quote not in passage"
    if len(WORD.findall(c.evidence_quote)) > max_quote_words:
        return "quote too long"
    if not term_present(c.term_kk, passage["text"]):
        return "term not in passage"
    if not c.suitable_subtypes:
        return "no subtype"
    return None


def mine_passage(rt: Runtime, p: dict) -> list[dict]:
    meta = CallMeta(node="mine", concept_id=None, prompt_version=rt.prompt_version("mine"),
                    extra={"passage_id": p["passage_id"]})
    try:
        out = rt.client.structured("miner", miner_messages(rt, p), MinerOutput, meta)
    except OutputValidationError as e:
        return [{"passage_id": p["passage_id"], "error": str(e)[:500]}]
    rows, m = [], rt.cfg["mining"]
    for i, c in enumerate(out.candidates, start=1):
        rows.append({
            "passage_id": p["passage_id"], "source_id": p["source_id"], "topic": p["topic"], "index": i,
            "candidate": c.model_dump(),
            "drop_reason": check_candidate(
                c, p, m["max_quote_words"], m.get("reject_term_patterns"), m.get("min_confusable_terms", 0)
            ),
            "passage_digit_share": round(digit_share(p["text"]), 4),
        })
    return rows


def best_per_stem(rows: list[dict]) -> list[dict]:
    """One candidate per term stem: longest quote (<= 60 words), then fewest digits, then passage id."""
    groups: dict[str, list[dict]] = {}
    for r in rows:
        groups.setdefault(term_stem(r["candidate"]["term_kk"]), []).append(r)
    best = []
    for stem in sorted(groups):
        g = sorted(groups[stem], key=lambda r: (-len(WORD.findall(r["candidate"]["evidence_quote"])),
                                                r["passage_digit_share"], r["passage_id"], r["index"]))
        best.append({**g[0], "term_stem": stem})
    return best


def build_concept_queue(
    rows: list[dict], n: int, subtypes: list[str], max_source_share: float, seed: int,
    weights: dict[str, float] | None = None, exclude_terms: list[str] | tuple[str, ...] = (),
) -> list[Concept]:
    """Fill a topic x subtype grid round-robin with a fixed seed, no source above the share cap.
    Each pick tries first the subtypes furthest below their target share of the whole queue
    (`weights`, equal if None; then the topic's rotation order), so even a short queue follows
    the target mix. A candidate whose term names the same concept as a term already queued or
    in `exclude_terms` (earlier runs) is skipped (`same_concept`: shared content roots)."""
    w = {st: float((weights or {}).get(st, 1.0 if weights is None else 0.0)) for st in subtypes}
    if any(v < 0 for v in w.values()) or not any(w.values()):
        raise ValueError(f"subtype weights must be >= 0 and not all zero: {w}")
    subtypes = [st for st in subtypes if w[st] > 0]
    kept = best_per_stem([r for r in rows if not r.get("drop_reason") and not r.get("error")])
    rng = random.Random(seed)
    pools: dict[str, list[dict]] = {}
    for r in sorted(kept, key=lambda r: (r["passage_id"], r["index"])):
        pools.setdefault(r["topic"], []).append(r)
    for t in sorted(pools):
        rng.shuffle(pools[t])
    cap = max(1, int(max_source_share * n))
    per_source: dict[str, int] = {}
    pointer = {t: rng.randrange(len(subtypes)) for t in sorted(pools)}
    queue: list[Concept] = []
    used = {st: 0 for st in subtypes}
    seen_terms = list(exclude_terms)
    active = sorted(pools)
    while len(queue) < n and active:
        for t in list(active):
            if len(queue) >= n:
                break
            chosen = None
            order = sorted(range(len(subtypes)), key=lambda k: (
                (used[subtypes[(pointer[t] + k) % len(subtypes)]] + 1) / w[subtypes[(pointer[t] + k) % len(subtypes)]], k))
            for k in order:
                st = subtypes[(pointer[t] + k) % len(subtypes)]
                for r in pools[t]:
                    if st in r["candidate"]["suitable_subtypes"] and per_source.get(r["source_id"], 0) < cap \
                            and not any(same_concept(r["candidate"]["term_kk"], x) for x in seen_terms):
                        chosen = (r, st, k)
                        break
                if chosen:
                    break
            if not chosen:
                active.remove(t)
                continue
            r, st, k = chosen
            pools[t].remove(r)
            pointer[t] = (pointer[t] + k + 1) % len(subtypes)
            per_source[r["source_id"]] = per_source.get(r["source_id"], 0) + 1
            used[st] += 1
            c = r["candidate"]
            seen_terms.append(c["term_kk"])
            queue.append(Concept(
                concept_id=f'{r["passage_id"]}.c{r["index"]}', term_kk=c["term_kk"], term_stem=r["term_stem"],
                concept_en=c["concept_en"], passage_id=r["passage_id"], source_id=r["source_id"], topic=r["topic"],
                subtype=st, evidence_quote=c["evidence_quote"],
                confusable_terms_kk=c.get("confusable_terms_kk", []),
            ))
    return queue


def earlier_terms(runs_dir: Path, run_ids: list[str]) -> list[str]:
    """Terms in earlier runs' concept queues, for deduplication. A missing run is an error."""
    terms: list[str] = []
    for rid in run_ids:
        path = runs_dir / rid / "concept_queue.jsonl"
        if not path.exists():
            raise FileNotFoundError(f"--exclude-runs: {path} not found")
        terms += [json.loads(line)["term_kk"] for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    return terms


def estimate_mining(cfg: dict, n_passages: int) -> float:
    e, price = cfg["estimate"], cfg["models"]["miner"]["price"]
    return n_passages * (e["miner_in"] * price["in"] + e["miner_out"] * price["out"]) / 1e6


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--run", required=True)
    ap.add_argument("--per-topic", type=int, default=None, help="passages sampled per topic")
    ap.add_argument("--concepts", type=int, default=300, help="queue size")
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--mock", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--config", default=None)
    ap.add_argument("--passages", default=None, help="override paths.passages")
    ap.add_argument("--exclude-runs", nargs="*", default=None,
                    help="skip concepts that repeat a term in these runs' concept_queue.jsonl (default: mining.exclude_runs)")
    ap.add_argument("--hard-stop", type=float, default=None, help="no paid miner call once run spend reaches this")
    ap.add_argument("--max-key-limit", type=float, default=None,
                    help="refuse to start unless the OpenRouter key's limit_remaining is at most this")
    a = ap.parse_args(argv)

    cfg = load_config(a.config)
    if not a.mock and not a.dry_run and a.max_key_limit is not None:
        from report import check_key_limit
        from runtime import load_env

        load_env()
        why = check_key_limit(a.max_key_limit)
        if why:
            print(f"STOPPED before any paid call: {why}")
            return 2
    per_topic = a.per_topic or cfg["mining"]["per_topic"]
    from mock import MockScript

    rt = build_runtime(cfg, a.run, mock_script=MockScript() if a.mock else None, passages_path=a.passages,
                       hard_stop=a.hard_stop) if not a.dry_run else None
    if rt is None:
        from runtime import bench_path
        from tools.passages import load_passages

        rows = load_passages(a.passages or bench_path(cfg, "passages"), ("kk",))
    else:
        rows = [r for r in rt.index.rows if r["lang"] == "kk"]
    filtered = filter_passages(rows, cfg["source_pool"], cfg["filter"])
    sample = sample_passages(filtered, per_topic, cfg["seed"])
    topics = sorted({p["topic"] for p in sample})
    print(f"filtered kk passages in pool: {len(filtered)}; sampled {len(sample)} across {len(topics)} topics ({', '.join(topics)})")
    if a.dry_run:
        print(f"planned miner calls: {len(sample)}; estimated cost ${estimate_mining(cfg, len(sample)):.3f}")
        return 0

    with ThreadPoolExecutor(max_workers=max(1, a.jobs)) as ex:
        results = list(ex.map(lambda p: mine_passage(rt, p), sample))
    mined = [r for rs in results for r in rs]
    (rt.run_dir / "mined_candidates.jsonl").write_text(
        "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in mined), encoding="utf-8"
    )
    exclude_runs = a.exclude_runs if a.exclude_runs is not None else cfg["mining"].get("exclude_runs", [])
    exclude = earlier_terms(rt.run_dir.parent, exclude_runs)
    queue = build_concept_queue(mined, a.concepts, cfg["subtypes"], cfg["mining"]["max_source_share"], cfg["seed"],
                                cfg.get("subtype_weights"), exclude)
    if exclude:
        print(f"excluding concepts already used in {len(exclude_runs)} run(s): {len(exclude)} terms")
    (rt.run_dir / "concept_queue.jsonl").write_text(
        "".join(json.dumps(c.model_dump(), ensure_ascii=False) + "\n" for c in queue), encoding="utf-8"
    )
    drops: dict[str, int] = {}
    for r in mined:
        k = r.get("drop_reason") or ("error" if r.get("error") else "kept")
        drops[k] = drops.get(k, 0) + 1
    print(f"candidates: {len(mined)} {drops}")
    print(f"queue: {len(queue)} concepts -> {rt.run_dir / 'concept_queue.jsonl'}")
    print(f"mining cost so far: ${rt.client.log.spend():.4f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
