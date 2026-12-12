"""runs/<run>/report.md: cost, tokens, acceptance, critic behaviour and the full-run size."""

from __future__ import annotations

import json
import math
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean

STAGE2_ROLES = ("writer", "critic_a", "critic_b")


def _read(path: Path) -> list[dict]:
    if not path.exists():
        return []
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def _avg(xs) -> float:
    xs = [x for x in xs if x is not None]
    return mean(xs) if xs else 0.0


def key_info() -> dict | None:
    """OpenRouter /api/v1/key data for the current key (limit, limit_remaining, usage), or None."""
    import os

    import httpx

    key = os.environ.get("OPENROUTER_API_KEY")
    if not key:
        return None
    r = httpx.get("https://openrouter.ai/api/v1/key", headers={"Authorization": f"Bearer {key}"}, timeout=20)
    r.raise_for_status()
    return r.json()["data"]


def check_key_limit(max_remaining: float, info_fn=key_info) -> str | None:
    """Backstop before paid work: the key must carry a limit with at most `max_remaining` left.
    Prints the key's limit; returns None if it is fine, else the reason to stop."""
    try:
        d = info_fn()
    except Exception as e:
        return f"could not read the key limit from /api/v1/key: {type(e).__name__}"
    if not d:
        return "could not read the key limit (no OPENROUTER_API_KEY?)"
    rem = d.get("limit_remaining")
    print(f"OpenRouter key: limit {d.get('limit')}, limit_remaining {rem}, usage {d.get('usage')}")
    if rem is None:
        return f"the key has no spend limit; set one of at most ${max_remaining:.2f} first"
    if float(rem) > max_remaining:
        return f"key limit_remaining ${float(rem):.2f} > ${max_remaining:.2f}; lower the key limit first"
    return None


def credits_left() -> float | None:
    """OpenRouter key's remaining limit (or account credits), or None offline."""
    import os

    import httpx

    key = os.environ.get("OPENROUTER_API_KEY")
    if not key:
        return None
    try:
        h = {"Authorization": f"Bearer {key}"}
        d = httpx.get("https://openrouter.ai/api/v1/key", headers=h, timeout=20).json()["data"]
        if d.get("limit_remaining") is not None:
            return float(d["limit_remaining"])
        c = httpx.get("https://openrouter.ai/api/v1/credits", headers=h, timeout=20).json()["data"]
        return float(c["total_credits"]) - float(c["total_usage"])
    except Exception:
        return None


def summarize(run_dir: Path) -> dict:
    calls = [c for c in _read(run_dir / "llm_calls.jsonl") if "tokens" in c]
    paid = [c for c in calls if not c.get("replayed")]
    attempts = _read(run_dir / "attempts.jsonl")
    cands = _read(run_dir / "candidates.jsonl")
    gave = _read(run_dir / "gave_up.jsonl")
    refs = _read(run_dir / "reference_critiques.jsonl")
    parse_failures = [c for c in _read(run_dir / "llm_calls.jsonl") if c.get("parse_error")]

    done = {c["provenance"]["concept_id"] for c in cands} | {g["concept_id"] for g in gave}
    cost_by_concept_role: dict[str, dict[str, float]] = defaultdict(lambda: defaultdict(float))
    for c in paid:
        if c.get("concept_id") in done and c["role"] in STAGE2_ROLES:
            cost_by_concept_role[c["concept_id"]][c["role"]] += c.get("cost") or 0.0
    per_concept = [sum(v.values()) for v in cost_by_concept_role.values()]
    mining = sum(c.get("cost") or 0 for c in paid if c["role"] == "miner")
    reference = sum(c.get("cost") or 0 for c in paid if c["role"] == "reference")

    tokens = {}
    for role in sorted({c["role"] for c in calls}):
        rc = [c for c in paid if c["role"] == role] or [c for c in calls if c["role"] == role]
        tokens[role] = {
            "calls": len(rc),
            "prompt": _avg(c["tokens"]["prompt_tokens"] for c in rc),
            "cached": _avg((c["tokens"]["cached_tokens"] or 0) for c in rc),
            "completion": _avg(c["tokens"]["completion_tokens"] for c in rc),
            "reasoning": _avg((c["tokens"]["reasoning_tokens"] or 0) for c in rc),
            "cost": _avg(c.get("cost") for c in rc),
            "served": dict(Counter(f'{c.get("provider")}/{c.get("service_tier")}' for c in rc)),
            "latency": _avg(c.get("latency_s") for c in rc),
        }

    final_attempts = {}
    for a in attempts:
        final_attempts[a["concept_id"]] = max(final_attempts.get(a["concept_id"], 0), a["attempt"])
    issue_codes: dict[str, Counter] = defaultdict(Counter)
    blind = defaultdict(lambda: [0, 0])
    verdicts: dict[str, Counter] = defaultdict(Counter)
    val_errors = Counter()
    for a in attempts:
        for e in a.get("validation_errors", []):
            val_errors[e.split(" near ")[0].split(":")[0][:80]] += 1
        item = a.get("item")
        for cr in a.get("critiques", []):
            verdicts[cr["critic"]][cr["verdict"]] += 1
            for i in cr["issues"]:
                issue_codes[cr["critic"]][f'{i["severity"]}:{i["code"]}'] += 1
            if item:
                blind[cr["critic"]][0] += cr["blind"]["answer"] == item["answer"]
                blind[cr["critic"]][1] += 1

    return {
        "n_done": len(done), "n_accepted": len(cands), "n_gave_up": len(gave),
        "give_up_reasons": dict(Counter(g["reason"] for g in gave)),
        "mean_attempts": _avg(final_attempts.get(cid) for cid in done),
        "cost_total": sum(c.get("cost") or 0 for c in paid), "cost_mining": mining, "cost_reference": reference,
        "cost_per_concept": _avg(per_concept),
        "cost_per_concept_by_role": {r: _avg(v.get(r, 0.0) for v in cost_by_concept_role.values()) for r in STAGE2_ROLES},
        "max_concept_cost": max(per_concept) if per_concept else 0.0,
        "tokens": tokens, "issue_codes": {k: dict(v) for k, v in issue_codes.items()},
        "verdicts": {k: dict(v) for k, v in verdicts.items()},
        "blind_accuracy": {k: (v[0] / v[1] if v[1] else None, v[0], v[1]) for k, v in blind.items()},
        "validation_errors": dict(val_errors), "parse_failures": len(parse_failures),
        "letters": dict(Counter(c["answer"] for c in cands)),
        "reference": refs,
    }


def full_run_concepts(credits: float | None, per_concept: float, cfg: dict) -> int | None:
    e = cfg["estimate"]
    if credits is None or per_concept <= 0:
        return None
    return max(0, min(e["max_concepts"], math.floor((credits - e["reserve_usd"]) / per_concept)))


def write_report(run_dir: Path, cfg: dict, credits: float | None = None) -> Path:
    s = summarize(run_dir)
    n = s["n_done"]
    L = [f"# Track A run report: {run_dir.name}", ""]
    L.append(f"Concepts finished: **{n}** (accepted {s['n_accepted']}, gave up {s['n_gave_up']})  ")
    L.append(f"Acceptance rate: **{(s['n_accepted'] / n if n else 0):.0%}**; mean attempts: **{s['mean_attempts']:.2f}**  ")
    L.append(f"Give-up reasons: {s['give_up_reasons'] or '-'}  ")
    L.append(f"Gold letters of accepted items: {s['letters'] or '-'}")
    L += ["", "## Cost (usage.cost, USD, paid calls only)", ""]
    L.append(f"- Total: **${s['cost_total']:.4f}** (mining ${s['cost_mining']:.4f}, reference critic ${s['cost_reference']:.4f})")
    L.append(f"- Per concept (Stage 2): **${s['cost_per_concept']:.4f}** mean, ${s['max_concept_cost']:.4f} max")
    for r, v in s["cost_per_concept_by_role"].items():
        L.append(f"  - {r}: ${v:.4f}")
    nfull = full_run_concepts(credits, s["cost_per_concept"], cfg)
    if credits is not None:
        L.append(f"- Credits left now: ${credits:.2f}")
    L.append(
        f"- Full-run concept count, DESIGN §6: floor((credits left − ${cfg['estimate']['reserve_usd']:.2f}) / cost per concept), "
        f"max {cfg['estimate']['max_concepts']}: **{nfull if nfull is not None else 'n/a'}**"
    )
    L += ["", "## Tokens per call (means over paid calls)", "",
          "| role | calls | prompt | cached | completion | reasoning | $/call | latency s | served (provider/tier) |",
          "|---|---|---|---|---|---|---|---|---|"]
    for role, t in s["tokens"].items():
        L.append(f"| {role} | {t['calls']} | {t['prompt']:.0f} | {t['cached']:.0f} | {t['completion']:.0f} | "
                 f"{t['reasoning']:.0f} | {t['cost']:.5f} | {t['latency']:.1f} | {t['served']} |")
    L += ["", "## Critics", ""]
    for critic in sorted(set(s["verdicts"]) | set(s["issue_codes"])):
        acc = s["blind_accuracy"].get(critic, (None, 0, 0))
        acc_s = f"{acc[0]:.0%} ({acc[1]}/{acc[2]})" if acc[0] is not None else "-"
        L.append(f"- **{critic}**: verdicts {s['verdicts'].get(critic, {})}; blind accuracy {acc_s}")
        L.append(f"  - issues: {s['issue_codes'].get(critic, {}) or '-'}")
    L.append(f"- Structured-output parse failures (retried once): {s['parse_failures']}")
    L += ["", "## Validation errors (code checks)", ""]
    for k, v in sorted(s["validation_errors"].items(), key=lambda kv: -kv[1]):
        L.append(f"- {v} × {k}")
    if not s["validation_errors"]:
        L.append("- none")
    if s["reference"]:
        refs = s["reference"]
        agree = sum(r["verdict"] == "pass" for r in refs)
        bl = sum(r["blind"]["answer"] == r["gold"] for r in refs)
        L += ["", "## Reference critic (pilot)", "",
              f"- Items reviewed: {len(refs)}; verdict pass on {agree}; blind answer = key on {bl}",
              f"- Issues: {dict(Counter(f'{i['severity']}:{i['code']}' for r in refs for i in r['issues']))}"]
    path = run_dir / "report.md"
    path.write_text("\n".join(L) + "\n", encoding="utf-8")
    return path
