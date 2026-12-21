"""Independent LLM screen of the final dataset1 file (audit, step 2). Paid: one call per term.

    uv run python dataset1/audit/screen.py --dry-run               # planned calls and estimate, no network
    uv run python dataset1/audit/screen.py --max-spend 1.00        # paid run
    uv run python dataset1/audit/screen.py --mock                  # no network (tests)

One call per term of out/dataset1.jsonl to config.yaml's `models.miner` (DeepSeek V4.1 Flash, a
different family than the writer and the critic), with docs/prompts/dataset1/audit_v1.md: the term,
the definition and the excerpts exactly as runs/<run>/queue.jsonl gave them to the writer, and the
term's final examples (bare question and answer; excerpt tasks marked). The model flags only
critical or major problems (AUDIT.md's definitions) or says ok. Its flags are leads for reading,
not verdicts: nothing is dropped on its word.

Writes runs/audit-screen-01/ (gitignored): llm_calls.jsonl (llm.py's call log, also the replay
cache) and verdicts.jsonl (one row per example: id, term_id, verdict, severity, reason). A term
whose output is invalid twice gets verdict `error`. Spend: a term starts only if spent + reserve
stays within --max-spend, and llm.py refuses any paid call once the logged spend reaches it.
"""

from __future__ import annotations

import argparse
import importlib.util
import sys
import threading
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

HERE = Path(__file__).resolve().parent
D1 = HERE.parent
if str(D1) not in sys.path:
    sys.path.insert(0, str(D1))


def _audit_module():
    """dataset1's audit.py under the name d1_audit: dataset2/audit has an audit.py too, and a plain
    `import audit` here would put this one in sys.modules["audit"] in its place."""
    if "d1_audit" not in sys.modules:
        spec = importlib.util.spec_from_file_location("d1_audit", HERE / "audit.py")
        mod = importlib.util.module_from_spec(spec)
        sys.modules["d1_audit"] = mod
        spec.loader.exec_module(mod)
    return sys.modules["d1_audit"]


_audit = _audit_module()
bare_question, load_final, load_queues = _audit.bare_question, _audit.load_final, _audit.load_queues
from common import WITH_PASSAGE, dpath, fill, load_config, load_prompt, make_client, run_dir, write_jsonl  # noqa: E402
from llm import CallMeta, OutputValidationError, SpendStop  # noqa: E402

RUN = "audit-screen-01"
PROMPT = "audit_v1"
ROLE = "screen"


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ScreenVerdict(Strict):
    example_index: int = Field(description="The example's number as given, from 1.")
    verdict: Literal["ok", "flag"]
    severity: Literal["critical", "major"] | None = Field(description="Required for flag; null for ok.")
    reason: str = Field(description="One short English sentence for a flag; empty for ok.")


class ScreenOutput(Strict):
    verdicts: list[ScreenVerdict]


def screen_messages(cfg: dict, q: dict, rows: list[dict]) -> list[dict]:
    pr = load_prompt(str(dpath(cfg, "prompts")), PROMPT)
    exc = "\n\n".join(f"Excerpt {i} ({e['source_id']}):\n<excerpt>\n{e['text']}\n</excerpt>"
                      for i, e in enumerate(q["excerpts"], start=1))
    parts = []
    for k, r in enumerate(rows, start=1):
        _, question = bare_question(r["messages"][0]["content"])
        tag = " [excerpt 1 shown]" if r["task_type"] in WITH_PASSAGE else ""
        t2 = f"\nsecond term: {r['term2_kk']}" if r.get("term2_kk") else ""
        parts.append(f"Example {k} ({r['task_type']}){tag}{t2}\nuser: {question}\nassistant: {r['messages'][1]['content']}")
    user = fill(pr["user"], term_kk=q["term_kk"], definition_kk=q.get("definition_kk") or "", excerpts=exc,
                examples="\n\n".join(parts))
    return [{"role": "system", "content": pr["system"]}, {"role": "user", "content": user}]


def screen_term(client, cfg: dict, q: dict, rows: list[dict]) -> list[dict]:
    meta = CallMeta(node="audit_screen", concept_id=q["term_id"], prompt_version=PROMPT)
    base = [{"id": r["id"], "term_id": q["term_id"], "task_type": r["task_type"]} for r in rows]
    try:
        out: ScreenOutput = client.structured(ROLE, screen_messages(cfg, q, rows), ScreenOutput, meta)
    except OutputValidationError as e:
        return [{**b, "verdict": "error", "severity": None, "reason": f"output invalid: {str(e)[:200]}"} for b in base]
    got = {v.example_index: v for v in out.verdicts}
    res = []
    for k, b in enumerate(base, start=1):
        v = got.get(k)
        if v is None:
            res.append({**b, "verdict": "error", "severity": None, "reason": "no verdict"})
        else:
            res.append({**b, "verdict": v.verdict, "severity": v.severity if v.verdict == "flag" else None,
                        "reason": v.reason})
    return res


def call_cost(cfg: dict) -> float:
    p = cfg["models"]["miner"]["price"]
    return (3000 * p["in"] + 400 * p["out"]) / 1e6  # measured on the first calls: about 2,500 in, 250 out


def main(argv=None, mock_script=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--max-spend", type=float, default=None, help="required for a paid run")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--mock", action="store_true")
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--limit", type=int, default=None, help="first N terms only (a trial)")
    ap.add_argument("--config", default=None)
    a = ap.parse_args(argv)
    cfg = load_config(a.config)
    cfg["models"][ROLE] = cfg["models"]["miner"]
    rows = load_final(cfg)
    queues = load_queues(cfg, cfg["build"]["runs"])
    by_term = defaultdict(list)
    for r in rows:
        by_term[r["term_id"]].append(r)
    order = sorted(by_term)[: a.limit] if a.limit else sorted(by_term)
    per = call_cost(cfg)
    print(f"{len(rows)} examples, {len(by_term)} terms; planned calls: {len(order)} ({cfg['models'][ROLE]['id']}, {PROMPT}); "
          f"estimated ${per:.5f} per call, ${per * len(order):.2f} in all")
    if a.dry_run:
        return 0
    if not a.mock and a.max_spend is None:
        print("STOPPED: a paid run needs --max-spend")
        return 2
    cap = a.max_spend if a.max_spend is not None else float("inf")
    run = RUN + ("-mock" if a.mock else "")
    if a.mock and mock_script is None:
        from d1_mock import MockScript
        mock_script = MockScript()
    client = make_client(cfg, run, mock_script=mock_script if a.mock else None, hard_stop=a.max_spend,
                         timeout_s=cfg["generate"]["request_timeout_s"])
    lock = threading.Lock()
    results: dict[str, list[dict]] = {}
    stop: list[str] = []
    reserve = 3 * per * max(1, a.jobs)

    def work(tid: str) -> None:
        if stop:
            return
        with lock:
            spent = client.log.spend()
            if spent + reserve > cap:
                stop.append(f"spend cap: spent ${spent:.4f} + reserve ${reserve:.4f} would pass ${cap:.2f}")
                return
        try:
            got = screen_term(client, cfg, queues[tid], sorted(by_term[tid], key=lambda r: r["id"]))
        except SpendStop as e:
            stop.append(f"SpendStop: {e}")
            return
        except Exception as e:  # a failed call: record and go on
            got = [{"id": r["id"], "term_id": tid, "task_type": r["task_type"], "verdict": "error", "severity": None,
                    "reason": f"{type(e).__name__}: {str(e)[:200]}"} for r in by_term[tid]]
        with lock:
            results[tid] = got
            if len(results) % 50 == 0:
                print(f"  {len(results)} terms, spent ${client.log.spend():.4f}", flush=True)

    with ThreadPoolExecutor(max_workers=max(1, a.jobs)) as ex:
        list(ex.map(work, order))
    out = [v for tid in sorted(results) for v in results[tid]]
    rd = run_dir(cfg, run)
    write_jsonl(rd / "verdicts.jsonl", out)
    c = Counter((v["verdict"], v["severity"]) for v in out)
    print(f"screened {len(out)} examples ({len(results)} of {len(order)} terms): "
          + ", ".join(f"{k[0]}{'/' + k[1] if k[1] else ''} {n}" for k, n in sorted(c.items(), key=str))
          + f"; spent ${client.log.spend():.4f}; stop: {stop[0] if stop else 'all terms screened'}")
    print(f"-> {rd / 'verdicts.jsonl'}")
    return 0 if not stop else 1


if __name__ == "__main__":
    raise SystemExit(main())
