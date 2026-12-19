"""Mine financial terms from report passages with a cheap LLM (the `miner` model).

    uv run python dataset1/mine_terms.py --run mine-01 --dry-run          # sample, planned calls, estimate
    uv run python dataset1/mine_terms.py --run mine-01 --max-spend 3      # paid run
    uv run python dataset1/mine_terms.py --run mock-mine --mock           # no network
    uv run python dataset1/mine_terms.py --run mine-02 --sources nbk_ar_2025,kdif_ar_2021 --passages 150 --dry-run

Options added for mine-02: `--sources` mines only the listed source ids, and every run skips the
passages an earlier runs/mine-*/ folder already mined (read from its mined_terms.jsonl and its
llm_calls.jsonl, since a passage that gave no term leaves no row), so a rerun with the same seed
draws new passages. A rerun of the same run id keeps its own passages (its calls replay).

Samples `mining.passages` report passages (sources not in `legal_sources`), stratified by source
with a fixed seed, after a light filter (min words, digit and Cyrillic shares). One miner call per
passage (prompt docs/prompts/dataset1/mine_v1.md) returns up to 5 terms with a field. A term that
does not appear in its passage is dropped.

Writes runs/<run>/mined_terms.jsonl (every returned term with its drop reason) and rebuilds
out/terms_mined.jsonl from the kept terms of every runs/mine-*/ folder. Calls are logged to
runs/<run>/llm_calls.jsonl, which is also a replay cache: a rerun pays only for new calls.
"""

from __future__ import annotations

import argparse
import re
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

if str(Path(__file__).resolve().parent) not in sys.path:  # as a script it is sys.path[0] already
    sys.path.insert(0, str(Path(__file__).resolve().parent))

from common import (  # noqa: E402
    clean_term, dpath, fill, load_config, load_passages, make_client, out_dir, prompt_parts, read_jsonl,
    full_term_in_text, run_dir, seeded, word_count, write_jsonl,
)
from d1_schemas import MinerOutput  # noqa: E402
from llm import CallMeta, OutputValidationError, SpendStop  # noqa: E402


def digit_share(text: str) -> float:
    chars = [c for c in text if not c.isspace()]
    return sum(c.isdigit() for c in chars) / len(chars) if chars else 0.0


def cyrillic_share(text: str) -> float:
    letters = [c for c in text if c.isalpha()]
    return sum("\u0400" <= c <= "\u04ff" for c in letters) / len(letters) if letters else 0.0


def eligible(p: dict, m: dict, legal: set[str]) -> bool:
    return (p["source_id"] not in legal and word_count(p["text"]) >= m["min_words"]
            and digit_share(p["text"]) <= m["max_digit_share"] and cyrillic_share(p["text"]) >= m["min_cyrillic_share"])


PASSAGE_LINE = re.compile(r"^Passage (\S+) \(", re.M)  # mine_v1 user prompt: "Passage {passage_id} ({source_id}, ..."


def mined_passage_ids(runs_dir: Path, skip_run: str | None = None) -> set[str]:
    """Passage ids already sent to the miner by any runs/mine-*/ folder except `skip_run`: those
    with a row in mined_terms.jsonl, plus those in the logged miner requests (no terms, no row)."""
    ids: set[str] = set()
    for d in sorted(Path(runs_dir).glob("mine-*")):
        if d.name == skip_run:
            continue
        ids |= {r["passage_id"] for r in read_jsonl(d / "mined_terms.jsonl") if r.get("passage_id")}
        for c in read_jsonl(d / "llm_calls.jsonl"):
            for msg in (c.get("request") or {}).get("messages", []):
                if msg.get("role") == "user":
                    ids |= set(PASSAGE_LINE.findall(msg.get("content") or ""))
    return ids


def sample_passages(passages: list[dict], n: int, seed: int, m: dict, legal: set[str],
                    sources: set[str] | None = None, skip_ids: set[str] | None = None) -> list[dict]:
    """Seeded sample of `n` eligible report passages, spread over sources as evenly as their sizes
    allow (round-robin over sources in a seeded order), sorted by passage id. `sources` limits the
    sample to those source ids; `skip_ids` are passages mined before."""
    by_src: dict[str, list[dict]] = {}
    skip_ids = skip_ids or set()
    for p in sorted(passages, key=lambda p: p["passage_id"]):
        if sources is not None and p["source_id"] not in sources:
            continue
        if p["passage_id"] in skip_ids:
            continue
        if eligible(p, m, legal):
            by_src.setdefault(p["source_id"], []).append(p)
    for sid in sorted(by_src):
        seeded(seed, "mine", sid).shuffle(by_src[sid])
    out: list[dict] = []
    order = sorted(by_src)
    i = 0
    while len(out) < n and any(by_src.values()):
        sid = order[i % len(order)]
        if by_src[sid]:
            out.append(by_src[sid].pop())
        i += 1
    return sorted(out, key=lambda p: p["passage_id"])


def miner_messages(cfg: dict, p: dict) -> list[dict]:
    pr = prompt_parts(cfg, "mine")
    user = fill(pr["user"], passage_id=p["passage_id"], source_id=p["source_id"],
                section_title=p.get("section_title") or "", text=p["text"])
    return [{"role": "system", "content": pr["system"]}, {"role": "user", "content": user}]


def check_term(term: str, passage_text: str, max_words: int) -> str | None:
    if not term:
        return "empty"
    if word_count(term) > max_words:
        return "too long"
    if not full_term_in_text(term, passage_text):  # every word of the term (after batch-02)
        return "not in passage"
    return None


def mine_passage(client, cfg: dict, p: dict) -> list[dict]:
    meta = CallMeta(node="mine", prompt_version=cfg["prompts"]["mine"], extra={"passage": p})
    try:
        out = client.structured("miner", miner_messages(cfg, p), MinerOutput, meta)
    except OutputValidationError as e:
        return [{"passage_id": p["passage_id"], "source_id": p["source_id"], "error": str(e)[:300]}]
    except SpendStop as e:
        return [{"passage_id": p["passage_id"], "source_id": p["source_id"], "error": f"spend stop: {e}"}]
    rows = []
    for i, t in enumerate(out.terms, start=1):
        term = clean_term(t.term_kk)
        rows.append({"passage_id": p["passage_id"], "source_id": p["source_id"], "index": i,
                     "term_kk": term, "field": t.field,
                     "drop_reason": check_term(term, p["text"], cfg["terms"]["max_words"])})
    return rows


def rebuild_terms_mined(cfg: dict) -> list[dict]:
    """Kept terms of every runs/mine-*/mined_terms.jsonl, one row per (passage, term), sorted."""
    rows = {}
    for d in sorted(dpath(cfg, "runs").glob("mine-*")):
        for r in read_jsonl(d / "mined_terms.jsonl"):
            if r.get("error") or r.get("drop_reason"):
                continue
            key = (r["passage_id"], r["term_kk"].lower())
            rows.setdefault(key, {
                "term_kk": r["term_kk"], "definition_kk": "", "passage_id": r["passage_id"],
                "source_id": r["source_id"], "field": r["field"], "term_origin": "mined", "mine_run": d.name,
            })
    out = [rows[k] for k in sorted(rows)]
    write_jsonl(out_dir(cfg) / "terms_mined.jsonl", out)
    return out


def estimate(cfg: dict, n: int) -> float:
    e, price = cfg["estimate"], cfg["models"]["miner"]["price"]
    return n * (e["miner_in"] * price["in"] + e["miner_out"] * price["out"]) / 1e6


def main(argv=None, mock_script=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--run", required=True, help="run id; must start with 'mine-' to count in terms_mined.jsonl")
    ap.add_argument("--passages", type=int, default=None, help="passages to sample (default mining.passages)")
    ap.add_argument("--sources", default=None, help="comma-separated source ids: mine only these")
    ap.add_argument("--max-spend", type=float, default=None, help="required for a paid run: no paid call once spend reaches it")
    ap.add_argument("--jobs", type=int, default=6)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--mock", action="store_true")
    ap.add_argument("--config", default=None)
    ap.add_argument("--pool", default=None, help="override paths.passages")
    a = ap.parse_args(argv)
    cfg = load_config(a.config)
    m = cfg["mining"]
    n = a.passages or m["passages"]
    sources = {x.strip() for x in a.sources.split(",") if x.strip()} if a.sources else None
    pool = load_passages(cfg, a.pool)
    if sources:
        unknown = sorted(sources - {p["source_id"] for p in pool})
        if unknown:
            print(f"unknown source ids: {', '.join(unknown)}")
            return 2
    skip = mined_passage_ids(dpath(cfg, "runs"), skip_run=a.run)
    print(f"passages mined by earlier mine-* runs (skipped): {len(skip)}")
    sample = sample_passages(pool, n, cfg["seed"], m, set(cfg["legal_sources"]), sources, skip)
    per_src = Counter(p["source_id"] for p in sample)
    if not sample:
        print("no eligible report passages in the pool")
        return 2
    print(f"sampled {len(sample)} report passages from {len(per_src)} sources "
          f"(min {min(per_src.values())}, max {max(per_src.values())} per source)")
    est = estimate(cfg, len(sample))
    print(f"planned miner calls: {len(sample)} ({cfg['models']['miner']['id']}); estimated cost ${est:.3f}")
    if a.dry_run:
        return 0
    if not a.mock and a.max_spend is None:
        print("STOPPED: a paid run needs --max-spend")
        return 2
    if mock_script is None and a.mock:
        from d1_mock import MockScript
        mock_script = MockScript()
    client = make_client(cfg, a.run, mock_script=mock_script, hard_stop=a.max_spend)
    with ThreadPoolExecutor(max_workers=max(1, a.jobs)) as ex:
        results = list(ex.map(lambda p: mine_passage(client, cfg, p), sample))
    rows = [r for rs in results for r in rs]
    write_jsonl(run_dir(cfg, a.run) / "mined_terms.jsonl", rows)
    status = Counter(r.get("drop_reason") or ("error" if r.get("error") else "kept") for r in rows)
    print(f"terms returned: {sum(1 for r in rows if 'term_kk' in r)}; {dict(status)}")
    kept = [r for r in rows if not r.get("drop_reason") and not r.get("error")]
    print("kept per field: " + ", ".join(f"{k} {v}" for k, v in sorted(Counter(r['field'] for r in kept).items())))
    allm = rebuild_terms_mined(cfg)
    print(f"out/terms_mined.jsonl: {len(allm)} rows from all mine-* runs")
    print(f"mining spend: ${client.log.spend():.4f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
