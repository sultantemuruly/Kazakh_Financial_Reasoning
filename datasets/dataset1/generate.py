"""Write, check and judge dataset1 tasks for a run's term queue.

    uv run python dataset1/generate.py --run pilot-01 --terms 50 --dry-run
    uv run python dataset1/generate.py --run pilot-01 --terms 50 --max-spend 2
    uv run python dataset1/generate.py --run mock-01 --terms 10 --mock        # no network

For each term of runs/<run>/queue.jsonl (built by term_queue.py), in queue order:
  1. writer (prompt `prompts.writer` in config.yaml, structured JSON): the term's assigned tasks,
     each in its assigned question form;
  2. code checks (checks.py): failed tasks go to rejected.jsonl, no critic call is paid for them;
  3. lenient critic (`prompts.critic`), one call for the term's remaining tasks: accept or reject with
     NOT_SUPPORTED / WRONG_ANSWER / WRONG_TERM / BROKEN.
Accepted tasks are deduplicated (char 6-gram Jaccard >= dedup_jaccard against an earlier
accepted example of the run).

Spend: every paid call is logged in runs/<run>/llm_calls.jsonl, which is also a replay cache (a
rerun pays only for new calls; finished terms are skipped). A new term starts only if spent +
(terms in flight + 1) x `generate.term_reserve_usd` stays within --max-spend, and llm.py's spend
stop refuses any paid call once the logged spend reaches --max-spend.

Writes runs/<run>/examples.jsonl (DESIGN.md record format, `split` null), rejected.jsonl,
term_results.jsonl, llm_calls.jsonl and summary.md.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import threading
from collections import Counter
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from pathlib import Path

if str(Path(__file__).resolve().parent) not in sys.path:  # as a script it is sys.path[0] already
    sys.path.insert(0, str(Path(__file__).resolve().parent))

from checks import check_task  # noqa: E402
from common import (  # noqa: E402
    EXCERPT_LEAD, WITH_PASSAGE, d2_leak, dpath, fill, load_config, load_passages, make_client, prompt_parts, prompt_section, read_jsonl,
    run_dir, terms_block, word_count, write_jsonl,
)
from d1_schemas import CriticOutput, WriterOutput  # noqa: E402
from llm import CallMeta, FlexTierError, OutputValidationError, SpendStop  # noqa: E402



# ---------------------------------------------------------------- prompts


def style_rules(cfg: dict) -> str:
    sg = dpath(cfg, "style_guide")
    return "\n\n".join(prompt_section(sg, s) for s in ("3.1", "3.4", "3.5"))


def task_list(q: dict) -> str:
    forms = q.get("task_forms") or [None] * len(q["task_types"])
    return ", ".join(f"{t} (form: {f})" if f else t for t, f in zip(q["task_types"], forms))


def form_of(q: dict, task_type: str) -> str | None:
    forms = q.get("task_forms") or []
    return dict(zip(q["task_types"], forms)).get(task_type)


def writer_messages(cfg: dict, q: dict, rules: str) -> list[dict]:
    pr = prompt_parts(cfg, "writer")
    ex = q["excerpts"]
    more = ""
    for i, e in enumerate(ex[1:], start=2):
        more += f"\nExcerpt {i} ({e['source_id']}):\n<excerpt>\n{e['text']}\n</excerpt>\n"
    user = fill(
        pr["user"], term_kk=q["term_kk"], field=q["field"], definition_kk=q.get("definition_kk") or "",
        source_1=ex[0]["source_id"], excerpt_1=ex[0]["text"], more_excerpts=more,
        task_list=task_list(q), term2_kk=q.get("term2_kk") or "(none: choose one)",
        field_terms=terms_block(dpath(cfg, "style_guide"), cfg["field_terms"][q["field"]]),
    )
    return [{"role": "system", "content": fill(pr["system"], style_rules=rules)}, {"role": "user", "content": user}]


def critic_messages(cfg: dict, q: dict, tasks: list[dict]) -> list[dict]:
    pr = prompt_parts(cfg, "critic")
    exc = "\n\n".join(f"Excerpt {i} ({e['source_id']}):\n<excerpt>\n{e['text']}\n</excerpt>"
                      for i, e in enumerate(q["excerpts"], start=1))
    parts = []
    for t in tasks:
        tag = " [excerpt shown]" if t["task_type"] in WITH_PASSAGE else ""
        t2 = f"\nsecond term: {t['term2_kk']}" if t.get("term2_kk") else ""
        form = f", form: {t['task_form']}" if t.get("task_form") else ""
        parts.append(f"Task {t['task_index']} ({t['task_type']}{form}){tag}{t2}\nuser: {t['question']}\nassistant: {t['assistant']}")
    user = fill(pr["user"], term_kk=q["term_kk"], definition_kk=q.get("definition_kk") or "", excerpts=exc,
                tasks="\n\n".join(parts))
    return [{"role": "system", "content": pr["system"]}, {"role": "user", "content": user}]


def compose_user(task_type: str, question: str, excerpt_text: str) -> str:
    if task_type in WITH_PASSAGE:
        return f"{EXCERPT_LEAD}\n«{excerpt_text}»\n\n{question.strip()}"
    return question.strip()


# ---------------------------------------------------------------- one term


def example_id(q: dict, k: int, task_type: str) -> str:
    return f"d1.{q['term_id']}.t{k}.{task_type}"


def process_term(client, cfg: dict, q: dict, passages: dict[str, dict], rules: str) -> dict:
    """Writer -> code checks -> critic for one term. Returns the term result (examples, rejected,
    status). Raises SpendStop / FlexTierError to stop the run."""
    pv = {"writer": cfg["prompts"]["writer"], "critic": cfg["prompts"]["critic"]}
    base = {"term_id": q["term_id"], "term_kk": q["term_kk"], "field": q["field"], "position": q["position"]}
    meta = CallMeta(node="writer", concept_id=q["term_id"], prompt_version=pv["writer"], extra={"queue": q})
    try:
        out: WriterOutput = client.structured("writer", writer_messages(cfg, q, rules), WriterOutput, meta)
    except OutputValidationError as e:
        return {**base, "status": "writer_invalid", "error": str(e)[:300], "examples": [], "rejected": []}

    full_passages = [passages[pid]["text"] for pid in q["support_passage_ids"] if pid in passages]
    seen: list[str] = []
    candidates, rejected = [], []
    for k, t in enumerate(out.tasks, start=1):
        task = {"task_index": k, "task_type": t.task_type, "task_form": form_of(q, t.task_type), "term2_kk": t.term2_kk if t.task_type == "distinguish" else None,
                "question": t.user.strip(), "assistant": t.assistant.strip(),
                "user": compose_user(t.task_type, t.user, q["excerpts"][0]["text"])}
        errors, warnings = check_task(task, q["term_kk"], q["task_types"], seen, full_passages, cfg["limits"])
        seen.append(t.task_type)
        if errors:
            rejected.append({**task, "stage": "code", "reasons": errors, "warnings": warnings})
        else:
            candidates.append({**task, "warnings": warnings})
    missing = [tt for tt in q["task_types"] if tt not in seen]

    verdicts = {}
    if candidates:
        cmeta = CallMeta(node="critic", concept_id=q["term_id"], prompt_version=pv["critic"],
                         extra={"queue": q, "tasks": candidates})
        try:
            cout: CriticOutput = client.structured("critic", critic_messages(cfg, q, candidates), CriticOutput, cmeta)
            verdicts = {v.task_index: v for v in cout.verdicts}
        except OutputValidationError as e:
            for c in candidates:
                rejected.append({**c, "stage": "critic", "reasons": [f"critic output invalid: {str(e)[:200]}"]})
            candidates = []

    examples = []
    for c in candidates:
        v = verdicts.get(c["task_index"])
        if v is None:
            rejected.append({**c, "stage": "critic", "reasons": ["no critic verdict"]})
            continue
        if v.verdict == "reject":
            rejected.append({**c, "stage": "critic", "code": v.code or "UNSPECIFIED", "reasons": [v.reason]})
            continue
        examples.append(make_record(cfg, q, c, v.reason))
    for r in rejected:
        r.update({"id": example_id(q, r["task_index"], r["task_type"]), "term_id": q["term_id"],
                  "term_kk": q["term_kk"], "field": q["field"], "run": q["run"]})
    return {**base, "status": "done", "examples": examples, "rejected": rejected, "missing_types": missing,
            "n_written": len(out.tasks)}


def make_record(cfg: dict, q: dict, c: dict, critic_reason: str) -> dict:
    return {
        "id": example_id(q, c["task_index"], c["task_type"]), "term_id": q["term_id"],
        "messages": [{"role": "user", "content": c["user"]}, {"role": "assistant", "content": c["assistant"]}],
        "task_type": c["task_type"], "task_form": c.get("task_form"), "with_passage": c["task_type"] in WITH_PASSAGE,
        "term_kk": q["term_kk"], "term2_kk": c.get("term2_kk"), "term_origin": q["term_origin"],
        "field": q["field"], "source_id": q["source_id"], "passage_id": q["passage_id"],
        "support_passage_ids": q["support_passage_ids"],
        "excerpt_passage_id": q["excerpts"][0]["passage_id"] if c["task_type"] in WITH_PASSAGE else None,
        "run": q["run"], "split": None,
        "writer_model": cfg["models"]["writer"]["id"],
        "writer_reasoning": cfg["models"]["writer"].get("extra_body", {}).get("reasoning"), "critic_model": cfg["models"]["critic"]["id"],
        "critic_verdict": "accept", "critic_reason": critic_reason, "warnings": c.get("warnings", []),
        "prompt_versions": {"writer": cfg["prompts"]["writer"], "critic": cfg["prompts"]["critic"]},
    }


# ---------------------------------------------------------------- run


def estimate_per_term(cfg: dict) -> float:
    e, w, c = cfg["estimate"], cfg["models"]["writer"]["price"], cfg["models"]["critic"]["price"]
    writer = ((e["writer_in"] - e["writer_cached_in"]) * w["in"] + e["writer_cached_in"] * w["cached_in"]
              + e["writer_out"] * w["out"]) / 1e6
    critic = (e["critic_in"] * c["in"] + e["critic_out"] * c["out"]) / 1e6
    return writer + critic


def dedup(examples: list[dict], threshold: float) -> tuple[list[dict], list[dict]]:
    """Drop an example whose char 6-gram Jaccard with an earlier kept one is >= threshold. Compares
    the question and the answer only: two tasks on the same term share the shown excerpt by design."""
    lk = d2_leak()
    kept, dropped, grams = [], [], []
    for ex in examples:
        question = ex["messages"][0]["content"]
        if question.startswith(EXCERPT_LEAD) and "\n\n" in question:
            question = question.rsplit("\n\n", 1)[1]
        text = lk.normalize(question + " " + ex["messages"][1]["content"])
        g = lk.char_ngrams(text)
        hit = next((kept[i]["id"] for i, h in enumerate(grams) if lk.jaccard(g, h) >= threshold), None)
        if hit:
            dropped.append({"id": ex["id"], "term_id": ex["term_id"], "term_kk": ex["term_kk"],
                            "field": ex["field"], "run": ex["run"], "task_type": ex["task_type"], "stage": "dedup",
                            "reasons": [f"near-duplicate of {hit}"], "question": ex["messages"][0]["content"],
                            "assistant": ex["messages"][1]["content"]})
        else:
            kept.append(ex)
            grams.append(g)
    return kept, dropped


def finalize(cfg: dict, rd: Path, queue: list[dict]) -> tuple[list[dict], list[dict]]:
    """Rebuild examples.jsonl and rejected.jsonl from term_results.jsonl in queue order."""
    order = {q["term_id"]: q["position"] for q in queue}
    results = {r["term_id"]: r for r in read_jsonl(rd / "term_results.jsonl")}
    res = sorted(results.values(), key=lambda r: order.get(r["term_id"], 10**9))
    examples = [e for r in res for e in r["examples"]]
    rejected = [x for r in res for x in r["rejected"]]
    examples, dups = dedup(examples, cfg["dedup_jaccard"])
    rejected += dups
    write_jsonl(rd / "examples.jsonl", examples)
    write_jsonl(rd / "rejected.jsonl", rejected)
    return examples, rejected


def reason_key(reason: str) -> str:
    """Group code-check reasons: numbers and quoted text removed."""
    r = re.sub(r"«[^»]*»", "«…»", reason)
    return re.sub(r"\d+", "N", r)


def write_summary(cfg: dict, rd: Path, queue: list[dict], examples: list[dict], rejected: list[dict],
                  client_log, stop_reason: str | None) -> str:
    results = read_jsonl(rd / "term_results.jsonl")
    calls = [c for c in client_log.records() if "tokens" in c]
    paid = [c for c in calls if not c.get("replayed")]
    by_role = Counter()
    tok = {}
    for c in paid:
        by_role[c["role"]] += c.get("cost") or 0.0
        t = tok.setdefault(c["role"], Counter())
        t["calls"] += 1
        for k in ("prompt_tokens", "completion_tokens", "cached_tokens", "reasoning_tokens"):
            t[k] += (c["tokens"] or {}).get(k) or 0
    spent = client_log.spend()
    done = [r for r in results if r["status"] == "done"]
    n_terms = len(results)
    written = sum(r.get("n_written", 0) for r in results)
    code_rej = Counter(reason_key(reason) for x in rejected if x["stage"] == "code" for reason in x["reasons"])
    crit_rej = Counter(x.get("code", "other") for x in rejected if x["stage"] == "critic")
    by_type = Counter(e["task_type"] for e in examples)
    by_field = Counter(e["field"] for e in examples)
    words = [word_count(e["messages"][0]["content"]) + word_count(e["messages"][1]["content"]) for e in examples]
    out_tokens = sum(len(e["messages"][0]["content"]) + len(e["messages"][1]["content"]) for e in examples) / 3.0
    lines = [
        f"# dataset1 run {rd.name}: summary",
        "",
        "Written by `generate.py`. Spend is OpenRouter's usage.cost summed over paid calls (replays cost nothing).",
        "",
        f"- Terms in queue: {len(queue)}; processed: {n_terms} ({len(done)} done, "
        f"{sum(1 for r in results if r['status'] == 'writer_invalid')} writer output invalid)",
        f"- Stop: {stop_reason or 'queue finished'}",
        f"- Tasks written: {written}; rejected by code checks: {sum(1 for x in rejected if x['stage'] == 'code')}; "
        f"rejected by the critic: {sum(1 for x in rejected if x['stage'] == 'critic')}; "
        f"near-duplicates: {sum(1 for x in rejected if x['stage'] == 'dedup')}; **accepted: {len(examples)}**",
        f"- Spend: ${spent:.4f} total; " + ", ".join(f"{k} ${v:.4f}" for k, v in sorted(by_role.items()))
        + (f"; ${spent / n_terms:.4f} per term" if n_terms else ""),
        f"- Calls: " + "; ".join(f"{k} {v['calls']} (in {v['prompt_tokens']}, cached {v['cached_tokens']}, "
                                 f"out {v['completion_tokens']}, reasoning {v['reasoning_tokens']})" for k, v in sorted(tok.items())),
        f"- Mean words per accepted example (user + assistant): {sum(words) / len(words):.1f}" if words else "- No accepted examples",
        f"- Estimated training tokens of accepted examples (chars / 3): {out_tokens:,.0f}",
        "",
        "## Accepted per task type",
        "",
        "| task_type | accepted | share |",
        "|---|---:|---:|",
    ]
    for t in cfg["task_shares"]:
        lines.append(f"| {t} | {by_type[t]} | {by_type[t] / max(1, len(examples)):.0%} |")
    lines += ["", "## Accepted per field", "", "| field | accepted | share |", "|---|---:|---:|"]
    for f in cfg["fields"]:
        lines.append(f"| {f} | {by_field[f]} | {by_field[f] / max(1, len(examples)):.0%} |")
    lines += ["", "## Rejections", "", "| stage | reason / code | count |", "|---|---|---:|"]
    for k, v in code_rej.most_common():
        lines.append(f"| code | {k} | {v} |")
    for k, v in crit_rej.most_common():
        lines.append(f"| critic | {k} | {v} |")
    text = "\n".join(lines) + "\n"
    (rd / "summary.md").write_text(text, encoding="utf-8")
    return text


def main(argv=None, mock_script=None, client=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--run", required=True)
    ap.add_argument("--terms", type=int, default=None, help="process at most this many queue terms")
    ap.add_argument("--max-spend", type=float, default=None, help="required for a paid run")
    ap.add_argument("--jobs", type=int, default=None)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--mock", action="store_true")
    ap.add_argument("--config", default=None)
    ap.add_argument("--pool", default=None, help="override paths.passages")
    ap.add_argument("--writer-effort", choices=["low", "medium", "high"], default=None,
                    help="override the writer's reasoning effort (config: models.writer.extra_body.reasoning)")
    a = ap.parse_args(argv)
    cfg = load_config(a.config)
    if a.writer_effort:
        cfg["models"]["writer"].setdefault("extra_body", {})["reasoning"] = {"effort": a.writer_effort}
    rd = run_dir(cfg, a.run)
    queue = read_jsonl(rd / "queue.jsonl")
    if not queue:
        print(f"{rd / 'queue.jsonl'} not found or empty: run dataset1/term_queue.py --run {a.run} first")
        return 2
    queue = queue[: a.terms] if a.terms else queue
    done_ids = {r["term_id"] for r in read_jsonl(rd / "term_results.jsonl")}
    todo = [q for q in queue if q["term_id"] not in done_ids]
    per = estimate_per_term(cfg)
    print(f"terms: {len(queue)} ({len(todo)} to do); planned calls: {len(todo)} writer "
          f"({cfg['models']['writer']['id']}) + up to {len(todo)} critic ({cfg['models']['critic']['id']})")
    print(f"estimated cost: ${per:.4f} per term, ${per * len(todo):.2f} for this run "
          f"(tokens per call from config `estimate`; the pilot measures the real figure)")
    if a.dry_run:
        return 0
    if not a.mock and client is None and a.max_spend is None:
        print("STOPPED: a paid run needs --max-spend")
        return 2
    cap = a.max_spend if a.max_spend is not None else float("inf")
    if client is None:
        if a.mock and mock_script is None:
            from d1_mock import MockScript
            mock_script = MockScript()
        client = make_client(cfg, a.run, mock_script=mock_script, hard_stop=a.max_spend,
                             timeout_s=cfg["generate"]["request_timeout_s"])
    passages = {p["passage_id"]: p for p in load_passages(cfg, a.pool)}
    rules = style_rules(cfg)
    reserve = cfg["generate"]["term_reserve_usd"]
    jobs = a.jobs or cfg["generate"]["jobs"]
    lock = threading.Lock()
    stop_reason = None
    results_path = rd / "term_results.jsonl"

    def save(res: dict) -> None:
        with lock, open(results_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(res, ensure_ascii=False) + "\n")

    pending = list(todo)
    inflight: dict = {}
    with ThreadPoolExecutor(max_workers=max(1, jobs)) as ex:
        while pending or inflight:
            while pending and len(inflight) < jobs and stop_reason is None:
                spent = client.log.spend()
                if spent + (len(inflight) + 1) * reserve > cap:
                    if not inflight:
                        stop_reason = (f"spend cap: spent ${spent:.4f} + reserve ${reserve:.2f} per term "
                                       f"would pass ${cap:.2f}")
                    break
                q = pending.pop(0)
                inflight[ex.submit(process_term, client, cfg, q, passages, rules)] = q
            if not inflight:
                break
            finished, _ = wait(list(inflight), return_when=FIRST_COMPLETED)
            for fut in finished:
                q = inflight.pop(fut)
                try:
                    res = fut.result()
                except (SpendStop, FlexTierError) as e:
                    stop_reason = stop_reason or f"{type(e).__name__}: {e}"
                    pending.clear()
                    continue
                except Exception as e:  # one term failing (network) does not stop the run
                    print(f"  {q['term_id']}: error {type(e).__name__}: {str(e)[:200]}")
                    continue
                save(res)
                print(f"  [{q['position']:3d}] {q['term_kk'][:40]:40s} {res['status']:14s} "
                      f"accepted {len(res['examples'])}, rejected {len(res['rejected'])}; spent ${client.log.spend():.4f}")
            if stop_reason and not inflight:
                break
    examples, rejected = finalize(cfg, rd, queue)
    print()
    print(write_summary(cfg, rd, queue, examples, rejected, client.log, stop_reason))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
