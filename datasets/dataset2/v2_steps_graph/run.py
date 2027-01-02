"""Stage runner for v2_steps_graph: spend-guarded, resumable graph execution.

Never run paid calls without the owner's approval. Offline mock:
    uv run python dataset2/v2_steps_graph/run.py --run mock-test --mock --max-spend 0.5
Dry-run cost estimate only (no network, no LLM calls):
    uv run python dataset2/v2_steps_graph/run.py --run est --pilot --dry-run
Paid runs (NOT executed at pipeline build time):
    uv run python dataset2/v2_steps_graph/run.py --run pilot-mistral --pilot --critic-b mistral --max-spend 1.0 --hard-stop 1.05
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

if str(Path(__file__).resolve().parents[1]) not in sys.path:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # dataset2/

from langgraph.checkpoint.sqlite import SqliteSaver  # noqa: E402

from v2_steps_graph.common import dpath, ta_llm, with_critic_b_choice, load_config  # noqa: E402
from v2_steps_graph.graph import build_graph  # noqa: E402
from v2_steps_graph.mock import MockScript  # noqa: E402
from v2_steps_graph.runtime import build_runtime  # noqa: E402
from v2_steps_graph.schemas import TemplateTask  # noqa: E402
from v2_steps_graph.specs import PILOT_IDS, build_queue  # noqa: E402

RECURSION_LIMIT = 60


def expected_template_cost(cfg: dict) -> float:
    e, m = cfg["estimate"], cfg["models"]
    w = m["writer"]["price"]
    cost = (e["writer_in"] * w["in"] + e["writer_out"] * w["out"]) / 1e6
    for role in ("critic_a", "critic_b"):
        mc = m[role]
        p = mc["price"]
        rb = (mc.get("extra_body") or {}).get("reasoning", {}) or {}
        reason_est = min(rb.get("max_tokens", 0), e.get("reasoning_out_per_call", 0)) if rb.get("max_tokens") else 0
        per_blind = (e["blind_in"] * p["in"] + (e["blind_out"] + reason_est) * p["out"]) / 1e6
        per_review = (e["review_in"] * p["in"] + (e["review_out"] + reason_est) * p["out"]) / 1e6
        cost += per_blind + per_review
    return e["attempts_per_template"] * cost


class SpendGuard:
    """Between-template spend cap, reserve and running-average cost outlier stop (Track A logic)."""

    def __init__(self, rt, max_spend: float, factor: float, prior: float, reserve: float = 0.0):
        self.rt, self.max_spend, self.factor, self.prior, self.reserve = rt, max_spend, factor, prior, reserve
        self.costs: list[float] = []

    def average(self) -> float:
        return sum(self.costs) / len(self.costs) if self.costs else self.prior

    def expected(self) -> float:
        return max(self.average(), self.reserve)

    def can_start(self) -> tuple[bool, str]:
        spent = self.rt.client.log.spend()
        if spent + self.expected() > self.max_spend:
            return False, (
                f"spend cap: spent ${spent:.4f} + reserve/avg ${self.expected():.4f} > ${self.max_spend:.2f}"
            )
        return True, ""

    def record(self, template_id: str) -> tuple[bool, str]:
        cost = self.rt.client.log.spend(template_id)
        avg = self.average() if self.costs else None
        self.costs.append(cost)
        if avg and len(self.costs) > 3 and cost > self.factor * avg:
            return False, f"template {template_id} cost ${cost:.4f}, over {self.factor}x average ${avg:.4f}"
        return True, ""


def openrouter_credits_left() -> float | None:
    import httpx

    from v2_steps_graph.common import load_env

    load_env()
    key = os.environ.get("OPENROUTER_API_KEY")
    if not key:
        return None
    r = httpx.get(
        "https://openrouter.ai/api/v1/credits",
        headers={"Authorization": f"Bearer {key}"}, timeout=60,
    )
    r.raise_for_status()
    d = r.json().get("data", {})
    return float(d["total_credits"]) - float(d["total_usage"])


def check_key_limit(max_remaining: float) -> str | None:
    import httpx

    from v2_steps_graph.common import load_env

    load_env()
    key = os.environ.get("OPENROUTER_API_KEY")
    if not key:
        return "OPENROUTER_API_KEY not set"
    r = httpx.get("https://openrouter.ai/api/v1/key", headers={"Authorization": f"Bearer {key}"}, timeout=20)
    r.raise_for_status()
    lim = (r.json().get("data") or {}).get("limit_remaining")
    if lim is not None and float(lim) > max_remaining:
        return f"OpenRouter key limit_remaining ${float(lim):.2f} exceeds --max-key-limit ${max_remaining:.2f}"
    return None


def saved_template_ids(rt) -> set[str]:
    return {r["template_id"] for r in rt.read_jsonl("accepted_steps.jsonl")} | {
        r["template_id"] for r in rt.read_jsonl("gave_up.jsonl")
    }


def run_queue(rt, queue: list[TemplateTask], max_spend: float, checkpointer, progress_every: int = 1) -> dict:
    graph = build_graph(rt, checkpointer)
    guard = SpendGuard(
        rt, max_spend, rt.cfg["cost_outlier_factor"], expected_template_cost(rt.cfg),
        rt.cfg.get("template_reserve_usd", 0.0),
    )
    done = saved_template_ids(rt)
    ran, stopped = [], None
    for task in queue:
        tid = task.template_id
        if tid in done:
            continue
        ok, why = guard.can_start()
        if not ok:
            stopped = why
            break
        config = {"configurable": {"thread_id": tid}, "recursion_limit": RECURSION_LIMIT}
        try:
            snap = graph.get_state(config)
            if snap.next:
                graph.invoke(None, config)
            else:
                graph.invoke({"task": task.model_dump()}, config)
        except ta_llm.SpendStop as e:
            stopped = str(e)
            break
        final = graph.get_state(config).values
        print(f"{tid}: {final.get('status')} after {final.get('attempt')} attempt(s), "
              f"${rt.client.log.spend(tid):.4f}", flush=True)
        ran.append(tid)
        ok, why = guard.record(tid)
        if not ok:
            stopped = why
            break

    accepted = {r["template_id"] for r in rt.read_jsonl("accepted_steps.jsonl")}
    gave_up = {r["template_id"] for r in rt.read_jsonl("gave_up.jsonl")}
    summary = {
        "run_id": rt.run_id, "ran_this_session": ran, "accepted_total": len(accepted),
        "gave_up_total": len(gave_up), "stopped": stopped, "spent_usd": rt.client.log.spend(),
        "mock": rt.is_mock,
    }
    (rt.run_dir / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    return summary


def main(argv=None, *, run_dir_path=None, credits_fn=openrouter_credits_left) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--run", required=True)
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--only", default=None, help="comma-separated template IDs from the remaining 29")
    ap.add_argument("--pilot", action="store_true", help=f"the 6 pilot templates: {', '.join(PILOT_IDS)}")
    ap.add_argument("--critic-b", default=None, help="critic_b option key from config (mistral or r1)")
    ap.add_argument("--max-spend", type=float, default=None)
    ap.add_argument("--hard-stop", type=float, default=None)
    ap.add_argument("--min-balance", type=float, default=None,
                    help="refuse to start a paid run if OpenRouter credits left are below this floor")
    ap.add_argument("--max-key-limit", type=float, default=None,
                    help="refuse to start unless OpenRouter key limit_remaining <= this value")
    ap.add_argument("--mock", action="store_true")
    ap.add_argument("--mock-scenario", default=None)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--config", default=None)
    ap.add_argument("--v2-path", default=None, help="override templates_v2_kk.yaml path (testing fixtures only)")
    a = ap.parse_args(argv)

    base_cfg = load_config(a.config)
    cfg = with_critic_b_choice(base_cfg, a.critic_b or base_cfg.get("critic_b_default"))

    only = None
    if a.pilot:
        only = list(PILOT_IDS)
    elif a.only:
        only = [x.strip() for x in a.only.split(",") if x.strip()]
    queue = build_queue(v2_path=a.v2_path, only=only, limit=a.limit)

    max_spend = a.max_spend if a.max_spend is not None else cfg["max_spend_usd"]
    hard_stop = a.hard_stop if a.hard_stop is not None else max_spend + cfg["hard_stop_margin_usd"]
    per_cost = expected_template_cost(cfg)
    print(f"queue: {len(queue)} template(s); writer={cfg['models']['writer']['id']}, "
          f"critic_a={cfg['models']['critic_a']['id']}, critic_b={cfg['models']['critic_b']['id']}")
    print(f"estimated cost: ${per_cost:.4f} per template, ~${per_cost * len(queue):.2f} total "
          f"(~${per_cost * len(queue) * (1 + cfg['estimate']['fee']):.2f} with card fee); "
          f"spend cap ${max_spend:.2f}, hard stop ${hard_stop:.2f}")
    if a.dry_run:
        return 0  # strictly no network, no client construction

    if not a.mock:
        credits = credits_fn()
        min_balance = a.min_balance if a.min_balance is not None else cfg.get("min_balance_usd", 0.75)
        if credits is None:
            print("STOPPED before any paid call: cannot verify OpenRouter credit balance")
            return 2
        allowed_by_balance = credits - min_balance
        if allowed_by_balance <= 0:
            print(f"STOPPED before any paid call: balance ${credits:.4f} <= reserve floor ${min_balance:.2f}")
            return 2
        if max_spend > allowed_by_balance:
            old = max_spend
            max_spend = round(allowed_by_balance, 4)
            hard_stop = min(hard_stop, max_spend + cfg["hard_stop_margin_usd"])
            print(f"Lowered max_spend from ${old:.2f} to ${max_spend:.4f} to preserve the ${min_balance:.2f} balance floor")
        if a.max_key_limit is not None:
            why = check_key_limit(a.max_key_limit)
            if why:
                print(f"STOPPED before any paid call: {why}")
                return 2

    script = None
    if a.mock:
        script = MockScript(default=a.mock_scenario or "accept", rotate=a.mock_scenario is None)

    rt = build_runtime(
        cfg, a.run, mock_script=script, hard_stop=hard_stop, run_dir_path=run_dir_path,
        v2_path=a.v2_path,
    )
    print(f"run dir: {rt.run_dir}; hard stop ${hard_stop:.4f}; spent in this dir so far ${rt.client.log.spend():.4f}")
    (rt.run_dir / "config_snapshot.json").write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")

    try:
        with SqliteSaver.from_conn_string(str(rt.run_dir / "checkpoints.sqlite")) as cp:
            summary = run_queue(rt, queue, max_spend, cp)
    except ta_llm.FlexTierError as e:
        print(f"STOPPED on service tier mismatch: {e}")
        return 1
    print(json.dumps(summary, ensure_ascii=False))
    return 1 if summary["stopped"] and "spend cap" in summary["stopped"] and a.mock is False else 0


if __name__ == "__main__":
    sys.exit(main())
