"""Re-judge a finished run's clean examples with a later critic prompt. Paid (critic calls only).

    uv run python dataset1/rejudge.py --run pilot-01 --prompt critic_v2 --dry-run
    uv run python dataset1/rejudge.py --run pilot-01 --prompt critic_v2 --max-spend 0.25
    uv run python dataset1/rejudge.py --run pilot-01 --prompt critic_v2 --mock      # no network

Why: pilot-01 is the only run judged by critic_v1, which passed every task; critic_v2 (excerpt fact
check) rejected 3-5% of later runs' tasks. This gives pilot-01's examples the same check. Decision of
2026-12-21. Nothing is rewritten: build.py drops the examples the critic rejects (`build.rejudge`).

For every term of the run with clean examples (those leak_check.py does not flag), one critic call
with generate.critic_messages(), the same layout later runs' critic saw:
  - the term, definition and excerpts exactly as runs/<run>/queue.jsonl gave them to the writer;
  - each clean task's bare question (no composed excerpt) and answer. The bare question is taken
    from the writer's logged response in runs/<run>/llm_calls.jsonl and checked against the user
    turn with the composed excerpt stripped; the run stops if the two disagree.
The critic model is config.yaml's `models.critic`; only the prompt changes (`--prompt`).

Writes runs/<run>/rejudge-<prompt>/ (`-mock` added for --mock): llm_calls.jsonl (llm.py's call log,
also the replay cache: a rerun pays only for new calls) and verdicts.jsonl (one row per clean
example: id, term_id, task_type, verdict, code, reason). Nothing else in runs/<run>/ changes. A term
the critic leaves a task out of, or whose output is invalid twice, gets `reject` for those tasks, as
in generate.py. Spend: a term starts only if spent + reserve stays within --max-spend, and llm.py
refuses any paid call once the logged spend reaches it.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:  # as a script it is sys.path[0] already
    sys.path.insert(0, str(HERE))

from common import EXCERPT_LEAD, WITH_PASSAGE, dpath, load_config, load_module, make_client, read_jsonl, run_dir, write_jsonl  # noqa: E402
from d1_schemas import CriticOutput, WriterOutput  # noqa: E402
from llm import CallMeta, OutputValidationError, SpendStop  # noqa: E402


def gen_mod():
    return load_module("d1_generate", HERE / "generate.py")


def leak_mod():
    return load_module("d1_leak_check", HERE / "leak_check.py")


def task_index(example_id: str) -> int:
    """d1.<term_id>.t<k>.<task_type> -> k"""
    return int(example_id.rsplit(".", 2)[1][1:])


def rejudge_dir(cfg: dict, run: str, prompt: str, mock: bool = False) -> Path:
    return run_dir(cfg, run, create=False) / f"rejudge-{prompt}{'-mock' if mock else ''}"


def verdicts_path(cfg: dict, run: str, prompt: str) -> Path:
    return rejudge_dir(cfg, run, prompt) / "verdicts.jsonl"


def writer_tasks(rd: Path) -> dict[str, list[dict]]:
    """term_id -> the writer's tasks from its logged response (the last valid writer call per term)."""
    out: dict[str, list[dict]] = {}
    for c in read_jsonl(rd / "llm_calls.jsonl"):
        if c.get("role") != "writer" or c.get("error") or not c.get("response"):
            continue
        content = (c["response"].get("choices") or [{}])[0].get("message", {}).get("content") or ""
        try:
            w = WriterOutput.model_validate_json(content)
        except ValueError:
            continue
        out[c["concept_id"]] = [t.model_dump() for t in w.tasks]
    return out


def bare_question(e: dict, q: dict) -> str:
    """The user turn without the composed excerpt (generate.compose_user in reverse)."""
    u = e["messages"][0]["content"]
    if e["task_type"] in WITH_PASSAGE:
        prefix = f"{EXCERPT_LEAD}\n«{q['excerpts'][0]['text']}»\n\n"
        if not u.startswith(prefix):
            raise SystemExit(f"{e['id']}: user turn does not start with the queue's excerpt 1")
        u = u[len(prefix):]
    return u.strip()


def term_tasks(rd: Path, clean: list[dict], queue: dict[str, dict]) -> dict[str, list[dict]]:
    """term_id -> critic tasks for the term's clean examples, in task order. Checks that the writer
    log and the composed user turn give the same bare question and answer."""
    logged = writer_tasks(rd)
    out: dict[str, list[dict]] = {}
    for e in clean:
        q = queue.get(e["term_id"])
        if q is None:
            raise SystemExit(f"{e['id']}: term not in queue.jsonl")
        k = task_index(e["id"])
        wt = logged.get(e["term_id"])
        if not wt or k > len(wt) or wt[k - 1]["task_type"] != e["task_type"]:
            raise SystemExit(f"{e['id']}: no matching writer task in llm_calls.jsonl")
        question = bare_question(e, q)
        if question != wt[k - 1]["user"].strip() or e["messages"][1]["content"] != wt[k - 1]["assistant"].strip():
            raise SystemExit(f"{e['id']}: writer log and examples.jsonl disagree on the question or answer")
        out.setdefault(e["term_id"], []).append({
            "id": e["id"], "task_index": k, "task_type": e["task_type"], "task_form": e.get("task_form"),
            "term2_kk": e.get("term2_kk"), "question": question, "assistant": e["messages"][1]["content"]})
    for ts in out.values():
        ts.sort(key=lambda t: t["task_index"])
    return out


def judge_term(client, cfg: dict, q: dict, tasks: list[dict], prompt: str) -> list[dict]:
    gen = gen_mod()
    meta = CallMeta(node="rejudge", concept_id=q["term_id"], prompt_version=prompt, extra={"queue": q, "tasks": tasks})
    try:
        out: CriticOutput = client.structured("critic", gen.critic_messages(cfg, q, tasks), CriticOutput, meta)
        verdicts = {v.task_index: v for v in out.verdicts}
    except OutputValidationError as e:
        return [{"id": t["id"], "term_id": q["term_id"], "task_type": t["task_type"], "verdict": "reject",
                 "code": "CRITIC_INVALID", "reason": f"critic output invalid: {str(e)[:200]}"} for t in tasks]
    rows = []
    for t in tasks:
        v = verdicts.get(t["task_index"])
        if v is None:
            rows.append({"id": t["id"], "term_id": q["term_id"], "task_type": t["task_type"], "verdict": "reject",
                         "code": "NO_VERDICT", "reason": "no critic verdict"})
        else:
            rows.append({"id": t["id"], "term_id": q["term_id"], "task_type": t["task_type"], "verdict": v.verdict,
                         "code": (v.code or "UNSPECIFIED") if v.verdict == "reject" else None, "reason": v.reason})
    return rows


def critic_cost(cfg: dict) -> float:
    e, p = cfg["estimate"], cfg["models"]["critic"]["price"]
    return (e["critic_in"] * p["in"] + e["critic_out"] * p["out"]) / 1e6


def main(argv=None, bench=None, mock_script=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--run", required=True)
    ap.add_argument("--prompt", required=True, help="critic prompt version under docs/prompts/dataset1/, e.g. critic_v2")
    ap.add_argument("--max-spend", type=float, default=None, help="required for a paid run")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--mock", action="store_true")
    ap.add_argument("--config", default=None)
    a = ap.parse_args(argv)
    cfg = load_config(a.config)
    if not (dpath(cfg, "prompts") / f"{a.prompt}.md").exists():
        print(f"no prompt {a.prompt}.md in {dpath(cfg, 'prompts')}")
        return 2
    cfg["prompts"]["critic"] = a.prompt
    rd = run_dir(cfg, a.run, create=False)
    queue = {q["term_id"]: q for q in read_jsonl(rd / "queue.jsonl")}
    examples = read_jsonl(rd / "examples.jsonl")
    if not queue or not examples:
        print(f"{rd} has no queue.jsonl or examples.jsonl")
        return 2
    bench = bench if bench is not None else leak_mod().Benchmark(cfg)
    clean = [e for e in examples if not bench.check(e)["flagged"]]
    tasks = term_tasks(rd, clean, queue)
    order = sorted(tasks, key=lambda t: queue[t]["position"])
    per = critic_cost(cfg)
    print(f"{a.run}: {len(examples)} examples, {len(clean)} clean, {len(order)} terms; planned calls: {len(order)} critic "
          f"({cfg['models']['critic']['id']}, {a.prompt}); estimated ${per:.4f} per call, ${per * len(order):.2f} in all")
    if a.dry_run:
        return 0
    if not a.mock and a.max_spend is None:
        print("STOPPED: a paid run needs --max-spend")
        return 2
    cap = a.max_spend if a.max_spend is not None else float("inf")
    out_dir = rejudge_dir(cfg, a.run, a.prompt, a.mock)
    out_dir.mkdir(parents=True, exist_ok=True)
    if a.mock and mock_script is None:
        from d1_mock import MockScript
        mock_script = MockScript()
    client = make_client(cfg, str(out_dir.relative_to(dpath(cfg, "runs"))), mock_script=mock_script if a.mock else None,
                         hard_stop=a.max_spend, timeout_s=cfg["generate"]["request_timeout_s"])
    reserve = 3 * per
    rows, stop = [], None
    for tid in order:
        spent = client.log.spend()
        if spent + reserve > cap:
            stop = f"spend cap: spent ${spent:.4f} + reserve ${reserve:.4f} would pass ${cap:.2f}"
            break
        try:
            got = judge_term(client, cfg, queue[tid], tasks[tid], a.prompt)
        except SpendStop as e:
            stop = f"SpendStop: {e}"
            break
        rows += got
        rej = [r for r in got if r["verdict"] == "reject"]
        print(f"  [{queue[tid]['position']:3d}] {queue[tid]['term_kk'][:40]:40s} tasks {len(got)}, rejected {len(rej)}; "
              f"spent ${client.log.spend():.4f}")
    write_jsonl(out_dir / "verdicts.jsonl", rows)
    codes = Counter(r["code"] for r in rows if r["verdict"] == "reject")
    print(f"\njudged {len(rows)} of {len(clean)} clean examples ({len({r['term_id'] for r in rows})} terms); "
          f"rejected {sum(codes.values())}" + (f" ({', '.join(f'{k} {v}' for k, v in codes.most_common())})" if codes else "")
          + f"; spent ${client.log.spend():.4f}; stop: {stop or 'all terms judged'}")
    print(f"-> {out_dir / 'verdicts.jsonl'}")
    return 0 if stop is None else 1


if __name__ == "__main__":
    raise SystemExit(main())
