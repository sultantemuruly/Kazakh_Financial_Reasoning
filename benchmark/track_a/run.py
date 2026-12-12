"""Stage 2 driver: run the item graph over the concept queue (DESIGN §2, §4, §6).

Run from benchmark/:
    uv run python track_a/run.py --run pilot-01 --limit 20 --max-spend 3
    uv run python track_a/run.py --run pilot-01 --reference-critic   # Claude reviews accepted items
    uv run python track_a/run.py --run mock-01 --mock                # no network
    uv run python track_a/run.py --run pilot-01 --dry-run            # planned calls and cost only

Concepts already saved are skipped; interrupted ones resume from runs/<run>/checkpoints.sqlite.
Before each concept the run's paid cost is summed from llm_calls.jsonl; if one more concept
would pass the spend cap, the run stops cleanly. It also stops if one concept costs more than
`cost_outlier_factor` x the running average. It never stops mid-concept.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from langgraph.checkpoint.sqlite import SqliteSaver  # noqa: E402

from graph import build_graph  # noqa: E402
from llm import FlexTierError  # noqa: E402
from report import credits_left, write_report  # noqa: E402
from runtime import Runtime, build_runtime, load_config, run_dir  # noqa: E402
from schemas import Concept, RenderedItem  # noqa: E402

RECURSION_LIMIT = 60


def expected_concept_cost(cfg: dict) -> float:
    """DESIGN §6 assumptions x config prices."""
    e, m = cfg["estimate"], cfg["models"]
    w, a, b = m["writer"]["price"], m["critic_a"]["price"], m["critic_b"]["price"]
    writer = ((e["writer_in"] - e["writer_cached_in"]) * w["in"] + e["writer_cached_in"] * w["cached_in"] + e["writer_out"] * w["out"]) / 1e6
    cached = e.get("critic_cached_in", 0)
    critics = sum(((e["critic_in"] - cached) * p["in"] + cached * p.get("cached_in", p["in"]) + e["critic_out"] * p["out"]) / 1e6
                  for p in (a, b))
    return e["attempts_per_concept"] * (writer + critics)


def load_queue(rd: Path) -> list[Concept]:
    path = rd / "concept_queue.jsonl"
    if not path.exists():
        raise SystemExit(f"{path} not found: run track_a/mine.py --run {rd.name} first")
    with open(path, encoding="utf-8") as f:
        return [Concept.model_validate_json(line) for line in f if line.strip()]


def saved_ids(rt: Runtime) -> set[str]:
    return {c["provenance"]["concept_id"] for c in rt.read_jsonl("candidates.jsonl")} | {
        g["concept_id"] for g in rt.read_jsonl("gave_up.jsonl")
    }


class SpendGuard:
    def __init__(self, rt: Runtime, max_spend: float, factor: float, prior: float):
        self.rt, self.max_spend, self.factor, self.prior = rt, max_spend, factor, prior
        self.costs: list[float] = []

    def expected(self) -> float:
        return sum(self.costs) / len(self.costs) if self.costs else self.prior

    def can_start(self) -> tuple[bool, str]:
        spent = self.rt.client.log.spend()
        if spent + self.expected() > self.max_spend:
            return False, f"spend cap: spent ${spent:.4f} + expected ${self.expected():.4f} > ${self.max_spend:.2f}"
        return True, ""

    def record(self, concept_id: str) -> tuple[bool, str]:
        cost = self.rt.client.log.spend(concept_id)
        avg = self.expected() if self.costs else None
        self.costs.append(cost)
        if avg and len(self.costs) > 3 and cost > self.factor * avg:
            return False, f"concept {concept_id} cost ${cost:.4f}, over {self.factor}x the running average ${avg:.4f}"
        return True, ""


def run_concepts(rt: Runtime, queue: list[Concept], max_spend: float, checkpointer) -> dict:
    graph = build_graph(rt, checkpointer)
    guard = SpendGuard(rt, max_spend, rt.cfg["cost_outlier_factor"], expected_concept_cost(rt.cfg))
    done = saved_ids(rt)
    ran, stopped = [], None
    for c in queue:
        if c.concept_id in done:
            continue
        ok, why = guard.can_start()
        if not ok:
            stopped = why
            break
        config = {"configurable": {"thread_id": c.concept_id}, "recursion_limit": RECURSION_LIMIT}
        snap = graph.get_state(config)
        if snap.next:  # interrupted earlier: resume
            print(f"resume {c.concept_id} at {snap.next}")
            graph.invoke(None, config)
        else:
            graph.invoke({"concept": c.model_dump()}, config)
        final = graph.get_state(config).values
        print(f"{c.concept_id}: {final.get('status')} after {final.get('attempt')} attempt(s), "
              f"${rt.client.log.spend(c.concept_id):.4f}")
        ran.append(c.concept_id)
        ok, why = guard.record(c.concept_id)
        if not ok:
            stopped = why
            break
    return {"ran": ran, "stopped": stopped, "spent": rt.client.log.spend()}


def final_attempt_notes(rt: Runtime) -> dict[str, dict]:
    """concept_id -> last attempt record (draft rationale and distractor notes for reviewers)."""
    out = {}
    for a in rt.read_jsonl("attempts.jsonl"):
        if a["concept_id"] not in out or a["attempt"] > out[a["concept_id"]]["attempt"]:
            out[a["concept_id"]] = a
    return out


def reference_critic(rt: Runtime) -> int:
    from nodes.critic import critique_item

    done = {r["id"] for r in rt.read_jsonl("reference_critiques.jsonl")}
    last = final_attempt_notes(rt)
    n = 0
    for item in rt.read_jsonl("candidates.jsonl"):
        if item["id"] in done:
            continue
        cid = item["provenance"]["concept_id"]
        att = last[cid]
        rendered = RenderedItem.model_validate(att["item"])
        passage = rt.index.get_passage(item["source"]["passage_id"])
        v = critique_item(rt, "reference", rendered, passage, item["subtype"], att["draft"]["rationale"], cid,
                          att["attempt"], node_prefix="reference",
                          review_prompt="reference_review" if "reference_review" in rt.cfg["prompts"] else "critic_review")
        rt.write_jsonl("reference_critiques.jsonl", {"id": item["id"], "gold": rendered.answer, **v.model_dump()}, key="id")
        n += 1
    return n


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--run", required=True)
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--max-spend", type=float, default=None)
    ap.add_argument("--mock", action="store_true")
    ap.add_argument("--mock-scenario", default=None, help="mock: one scenario for every concept (default: rotate)")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--reference-critic", action="store_true")
    ap.add_argument("--config", default=None)
    ap.add_argument("--passages", default=None)
    a = ap.parse_args(argv)

    cfg = load_config(a.config)
    rd = run_dir(cfg, a.run)
    queue = load_queue(rd)[: a.limit] if not a.reference_critic else []
    max_spend = a.max_spend if a.max_spend is not None else cfg["max_spend_usd"]
    if a.dry_run:
        per = expected_concept_cost(cfg)
        e = cfg["estimate"]
        calls = e["attempts_per_concept"] * (3 + 4)  # ~3 writer turns + 2x2 critic calls per attempt
        print(f"concepts: {len(queue)}; ~{calls:.0f} calls per concept, ~{calls * len(queue):.0f} in total")
        print(f"estimated cost: ${per:.4f} per concept, ${per * len(queue):.2f} in total "
              f"(${per * len(queue) * (1 + e['fee']):.2f} by card); cap ${max_spend:.2f}")
        return 0

    script = None
    if a.mock:
        from mock import MockScript

        script = MockScript(default=a.mock_scenario or "accept", rotate=a.mock_scenario is None)
    rt = build_runtime(cfg, a.run, mock_script=script, passages_path=a.passages)
    (rd / "config_snapshot.json").write_text(json.dumps(cfg, ensure_ascii=False, indent=1), encoding="utf-8")

    stopped = None
    if a.reference_critic:
        n = reference_critic(rt)
        print(f"reference critic reviewed {n} item(s)")
    else:
        try:
            with SqliteSaver.from_conn_string(str(rd / "checkpoints.sqlite")) as cp:
                res = run_concepts(rt, queue, max_spend, cp)
            stopped = res["stopped"]
            print(f"ran {len(res['ran'])} concept(s); run spend ${res['spent']:.4f}")
        except FlexTierError as e:
            stopped = str(e)
    credits = None if a.mock else credits_left()
    path = write_report(rd, cfg, credits)
    if stopped:
        print(f"STOPPED: {stopped}")
    print(f"report: {path}")
    return 1 if stopped and "service_tier" in stopped else 0


if __name__ == "__main__":
    raise SystemExit(main())
