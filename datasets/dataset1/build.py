"""Final build of dataset1: merge the reviewed runs, drop leak-flagged and duplicate examples, split
by concept, write the outputs and the committed report. No LLM, no network.

    uv run python dataset1/build.py               # writes out/dataset1.jsonl, train.jsonl, dev.jsonl and report.md
    uv run python dataset1/build.py --no-pytest   # skip the pytest run recorded in the report

Steps (docs/archive/dataset1_reviews/batch-03.md §9 P1, P2):
  1. Read runs/<run>/examples.jsonl for each run in `build.runs` (config.yaml), in that order.
  2. Leak check every example again with leak_check.py (same checks and threshold as each run's own
     check) and keep the examples it does not flag. Any disagreement with the run's stored flag is
     listed in the report.
  3. Re-judge (`build.rejudge`, run -> critic prompt): drop the clean examples of that run that the
     later critic rejected (runs/<run>/rejudge-<prompt>/verdicts.jsonl, written by rejudge.py). The
     build stops if a listed verdicts file is missing or lacks a clean example of the run. Kept
     examples get prompt_versions.critic "<run's critic>+<prompt>" (pilot-01: critic_v1+critic_v2).
  4. Cross-run dedup with generate.py's dedup() rule (char 6-gram Jaccard of question + answer,
     excerpt removed, >= `dedup_jaccard`), in run order: the earlier example is kept.
  5. Drop the hand list `build.drop_ids` (each with its reason). An id that an earlier step already
     left out is listed in the report; an id found in no run stops the build.
  6. Split by concept unit, seeded and stratified by field (after the dataset1 audit, AUDIT.md C8):
     terms with one stem key or in one `terms.same_concept` group form a unit, and a unit lands in
     one split, so no concept is in both train and dev. Each unit belongs to the field with most of
     its examples; within each field the units are shuffled with seeded(seed, "split", field), and a
     unit goes to dev if the dev count of every field it touches stays at or under `dev_share` of
     that field's examples. No field's dev share exceeds its share of the whole set, so no field's
     train share falls below it (pensions_social is above 8%).
  7. Write out/dataset1.jsonl, out/train.jsonl and out/dev.jsonl (gitignored), sorted by id, with the
     record fields of DESIGN.md, and dataset1/report.md (committed).

The same runs and config give byte-identical files, whatever PYTHONHASHSEED is.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import platform
import re
import statistics
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:  # as a script it is sys.path[0] already
    sys.path.insert(0, str(HERE))

from common import (  # noqa: E402
    DATASETS, git_commit, load_config, load_module, read_jsonl, run_dir, seeded, stem_key, word_count,
)

RECORD_KEYS = ["id", "term_id", "messages", "task_type", "task_form", "with_passage", "term_kk", "term2_kk",
               "term_origin", "field", "source_id", "passage_id", "support_passage_ids", "excerpt_passage_id",
               "run", "split", "writer_model", "writer_reasoning", "critic_model", "critic_verdict",
               "prompt_versions"]
FILES = ("dataset1.jsonl", "train.jsonl", "dev.jsonl")
REPORT = HERE / "report.md"
COMMAND = "uv run python dataset1/build.py"


def gen_mod():
    return load_module("d1_generate", HERE / "generate.py")


def leak_mod():
    return load_module("d1_leak_check", HERE / "leak_check.py")


# ---------------------------------------------------------------- steps


def run_writer_reasoning(rd: Path) -> dict | None:
    """The reasoning setting the run's writer calls were sent with (from the logged requests), for
    runs whose records predate the `writer_reasoning` field (pilot-01)."""
    p = rd / "llm_calls.jsonl"
    if not p.exists():
        return None
    for c in read_jsonl(p):
        if c.get("role") == "writer" and isinstance(c.get("request"), dict):
            return (c["request"].get("extra_body") or {}).get("reasoning")
    return None


def load_runs(cfg: dict) -> list[dict]:
    rows = []
    for run in cfg["build"]["runs"]:
        rd = run_dir(cfg, run, create=False)
        fallback = None
        for e in read_jsonl(rd / "examples.jsonl"):
            if "writer_reasoning" not in e:
                fallback = fallback if fallback is not None else run_writer_reasoning(rd)
                e["writer_reasoning"] = fallback
            rows.append(e)
    return rows


def leak_filter(cfg: dict, rows: list[dict], bench) -> tuple[list[dict], list[dict], list[dict]]:
    """(kept, flagged, mismatches). `leak` and `leak_flagged` are set to the fresh check."""
    kept, flagged, mismatch = [], [], []
    for e in rows:
        stored = e.get("leak_flagged")
        e["leak"] = bench.check(e)
        e["leak_flagged"] = e["leak"]["flagged"]
        if stored is not None and stored != e["leak_flagged"]:
            mismatch.append({"id": e["id"], "stored": stored, "now": e["leak_flagged"],
                             "reasons": e["leak"]["reasons"]})
        (flagged if e["leak_flagged"] else kept).append(e)
    return kept, flagged, mismatch


def rejudge_verdicts(cfg: dict, run: str, prompt: str) -> Path:
    return run_dir(cfg, run, create=False) / f"rejudge-{prompt}" / "verdicts.jsonl"


def rejudge_filter(cfg: dict, clean: list[dict]) -> tuple[list[dict], list[dict], dict[str, dict]]:
    """(kept, dropped, info per re-judged run). Dropped rows are the examples with the verdict's code
    and reason; kept examples of a re-judged run are copies with the combined critic version."""
    rj = cfg["build"].get("rejudge") or {}
    verdicts, info = {}, {}
    for run, prompt in rj.items():
        path = rejudge_verdicts(cfg, run, prompt)
        if not path.exists():
            raise SystemExit(f"build.rejudge lists {run}: {prompt}, but {path} is missing "
                             f"(run dataset1/rejudge.py --run {run} --prompt {prompt})")
        vs = {v["id"]: v for v in read_jsonl(path)}
        need = [e["id"] for e in clean if e["run"] == run]
        lacking = [i for i in need if i not in vs]
        if lacking:
            raise SystemExit(f"{path} covers {len(need) - len(lacking)} of {len(need)} clean examples of {run}; "
                             f"missing e.g. {lacking[:3]}")
        verdicts[run] = (prompt, vs)
        info[run] = {"prompt": prompt, "judged": len(need), "path": path}
    kept, dropped = [], []
    for e in clean:
        if e["run"] not in verdicts:
            kept.append(e)
            continue
        prompt, vs = verdicts[e["run"]]
        v = vs[e["id"]]
        if v["verdict"] == "reject":
            dropped.append({**e, "rejudge": {"prompt": prompt, "code": v.get("code"), "reason": v.get("reason")}})
        else:
            pv = dict(e.get("prompt_versions") or {})
            pv["critic"] = f"{pv.get('critic')}+{prompt}"
            kept.append({**e, "prompt_versions": pv})
    for run in info:
        info[run]["rejected"] = sum(1 for d in dropped if d["run"] == run)
    return kept, dropped, info


def drop_list(cfg: dict) -> dict[str, str]:
    out = {}
    for d in cfg["build"].get("drop_ids") or []:
        if isinstance(d, str):
            out[d] = ""
        else:
            out[d["id"]] = d.get("reason", "")
    return out


def concept_units(rows: list[dict], groups: list[list[str]]) -> dict[str, str]:
    """term_id -> unit id: terms that must share a split. Terms whose names have one stem key
    (stem_key, as root dedup) or that one `terms.same_concept` group lists form one unit; a unit
    is named by its smallest term_id. Added after the dataset1 audit (AUDIT.md, C8)."""
    group_of = {stem_key(t): i for i, g in enumerate(groups) for t in g}
    by_key: dict[tuple, set[str]] = defaultdict(set)
    for e in rows:
        k = stem_key(e["term_kk"])
        by_key[("g", group_of[k]) if k in group_of else ("n", k)].add(e["term_id"])
    parent: dict[str, str] = {}

    def find(t: str) -> str:
        while parent.setdefault(t, t) != t:
            parent[t] = parent[parent[t]]
            t = parent[t]
        return t

    for tids in by_key.values():
        first, *rest = sorted(tids)
        for t in rest:
            a, b = sorted((find(first), find(t)))
            parent[b] = a
    return {t: find(t) for t in sorted({e["term_id"] for e in rows})}


def split_by_concept(rows: list[dict], seed: int, dev_share: float,
                     groups: list[list[str]] | None = None) -> dict[str, str]:
    """term_id -> "train" | "dev", one split per concept unit (concept_units). Each unit belongs to
    the field with most of its examples (ties: first by name). Per field, units in a seeded order go
    to dev while the dev count of every field the unit touches stays at or under dev_share of that
    field's examples (a unit that would overshoot is skipped). With no groups and one term per name
    this is the old split by term."""
    unit = concept_units(rows, groups or [])
    counts: dict[str, Counter] = defaultdict(Counter)  # unit -> field -> examples
    for e in rows:
        counts[unit[e["term_id"]]][e["field"]] += 1
    field_n = Counter(e["field"] for e in rows)
    target = {f: dev_share * n for f, n in field_n.items()}
    home: dict[str, list[str]] = defaultdict(list)
    for u, c in counts.items():
        home[min(c, key=lambda f: (-c[f], f))].append(u)
    dev_n: Counter = Counter()
    dev_units = set()
    for field in sorted(home):
        units = sorted(home[field])
        seeded(seed, "split", field).shuffle(units)
        for u in units:
            if all(dev_n[f] + k <= target[f] + 1e-9 for f, k in counts[u].items()):
                dev_units.add(u)
                dev_n.update(counts[u])
    return {t: "dev" if u in dev_units else "train" for t, u in unit.items()}


def record(e: dict, split: str) -> dict:
    r = {k: e.get(k) for k in RECORD_KEYS}
    r["split"] = split
    return r


def dumps(rows: list[dict]) -> bytes:
    return "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows).encode("utf-8")


def build(cfg: dict, bench=None, out: Path | None = None) -> dict:
    """Run steps 1 to 6 except the report. Returns everything the report needs."""
    leak = leak_mod()
    bench = bench if bench is not None else leak.Benchmark(cfg)
    rows = load_runs(cfg)
    ids = [e["id"] for e in rows]
    dup_ids = [i for i, n in Counter(ids).items() if n > 1]
    if dup_ids:
        raise SystemExit(f"example ids repeat across runs: {dup_ids[:5]}")
    clean, flagged, mismatch = leak_filter(cfg, rows, bench)
    judged, rejudged, rj_info = rejudge_filter(cfg, clean)
    kept, xdups = gen_mod().dedup(judged, cfg["dedup_jaccard"])
    drops = drop_list(cfg)
    gone = {e["id"] for e in flagged} | {e["id"] for e in rejudged} | {e["id"] for e in xdups}
    missing = sorted(set(drops) - {e["id"] for e in kept} - gone)
    if missing:
        raise SystemExit(f"build.drop_ids not among the runs' examples: {missing}")
    hand = [e for e in kept if e["id"] in drops]
    hand_gone = sorted(set(drops) & gone)  # listed by hand, already left out by an earlier step
    final = [e for e in kept if e["id"] not in drops]
    split = split_by_concept(final, cfg["seed"], cfg["build"]["dev_share"],
                             (cfg.get("terms") or {}).get("same_concept"))
    recs = sorted((record(e, split[e["term_id"]]) for e in final), key=lambda r: r["id"])
    files = {"dataset1.jsonl": recs,
             "train.jsonl": [r for r in recs if r["split"] == "train"],
             "dev.jsonl": [r for r in recs if r["split"] == "dev"]}
    out = out or (DATASETS / cfg["paths"]["out"])
    out.mkdir(parents=True, exist_ok=True)
    hashes = {}
    for name, subset in files.items():
        data = dumps(subset)
        (out / name).write_bytes(data)
        hashes[name] = hashlib.sha256(data).hexdigest()[:16]
    return {"rows": rows, "flagged": flagged, "mismatch": mismatch, "clean": clean, "rejudged": rejudged,
            "rejudge_info": rj_info, "xdups": xdups,
            "hand": hand, "hand_gone": hand_gone, "drops": drops, "final": final, "files": files, "hashes": hashes, "bench": bench,
            "out": out}


# ---------------------------------------------------------------- report helpers


def pct(x: float) -> str:
    return f"{x:.1%}"


def text_stats(rows: list[dict]) -> tuple[float, float]:
    """(mean words per example, training tokens as chars / 3) over user + assistant turns."""
    if not rows:
        return 0.0, 0.0
    words = [sum(word_count(m["content"]) for m in r["messages"]) for r in rows]
    chars = sum(len(m["content"]) for r in rows for m in r["messages"])
    return sum(words) / len(words), chars / 3.0


def reason_kind(reason: str) -> str:
    if reason.startswith("shares a word"):
        return "word 8-gram shared with a benchmark item"
    if "blocklisted" in reason:
        return "13-gram share in a blocklisted document"
    if reason.startswith("excerpt Jaccard"):
        return "excerpt Jaccard with a Track A context"
    if reason.startswith("Jaccard"):
        return "question + answer Jaccard with a Track A item"
    if "excluded organisation" in reason:
        return "excerpt names an excluded organisation"
    if reason == "excerpt lacks the term":
        return "excerpt lacks the term"
    return reason


def run_rejects(cfg: dict, run: str) -> list[dict]:
    p = run_dir(cfg, run, create=False) / "rejected.jsonl"
    return read_jsonl(p) if p.exists() else []


def spend_by_run(cfg: dict) -> list[tuple[str, float, int]]:
    """(run, $ spent on paid calls, paid calls) for every run folder with a call log."""
    out = []
    root = run_dir(cfg, "x", create=False).parent
    logs = [p for p in root.iterdir() if (p / "llm_calls.jsonl").exists()]
    logs += [p for p in root.glob("*/rejudge-*") if (p / "llm_calls.jsonl").exists()]
    for rd in sorted(logs):
        paid = [c for c in read_jsonl(rd / "llm_calls.jsonl") if "tokens" in c and not c.get("replayed")]
        out.append((rd.relative_to(root).as_posix(), sum(c.get("cost") or 0.0 for c in paid), len(paid)))
    return out


def tool_version(cmd: list[str]) -> str:
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=30).stdout.strip() or "unknown"
    except Exception:
        return "unknown"


def run_pytest() -> str:
    try:
        p = subprocess.run(["uv", "run", "pytest", "-q"], cwd=DATASETS, capture_output=True, text=True, timeout=3600)
        lines = [ln for ln in p.stdout.splitlines() if re.search(r"\d+ (passed|failed)", ln)]
        return lines[-1].strip("= ") if lines else f"exit {p.returncode}"
    except Exception as exc:  # pragma: no cover
        return f"not run ({exc})"


def dataset2_rows(path: Path) -> list[dict] | None:
    return read_jsonl(path) if path.exists() else None


# ---------------------------------------------------------------- report


def write_report(cfg: dict, res: dict, pytest_line: str, path: Path = REPORT) -> str:
    leak = leak_mod()
    final, files, bench = res["final"], res["files"], res["bench"]
    runs = cfg["build"]["runs"]
    lc = cfg["leak"]
    train, dev = files["train.jsonl"], files["dev.jsonl"]
    n = len(final)
    commit = git_commit()
    L = [
        "# dataset1 report",
        "",
        "Written by `build.py` from the reviewed runs (`runs/`, gitignored). The outputs `out/dataset1.jsonl`, "
        "`out/train.jsonl` and `out/dev.jsonl` are gitignored and rebuilt with the command below.",
        "",
        "## Build",
        "",
        "| Item | Value |",
        "|---|---|",
        f"| Command | `{COMMAND}` (from `datasets/`) |",
        f"| Seed | {cfg['seed']} (split: `seeded(seed, \"split\", field)`, by concept unit) |",
        f"| Versions | Python {platform.python_version()}, {tool_version(['uv', '--version'])} |",
        f"| Code commit | `{commit}`" + (" (`-dirty`: the tree had uncommitted changes when the build ran)" if commit.endswith("-dirty") else "") + " |",
        f"| Runs | {', '.join(runs)} |",
        f"| Examples | **{n:,}**: {len(train):,} train, {len(dev):,} dev |",
        f"| Terms | {len({e['term_id'] for e in final}):,} ({len({r['term_id'] for r in train}):,} train, {len({r['term_id'] for r in dev}):,} dev) |",
        "| SHA-256 (first 16 hex) | " + ", ".join(f"`{k}` {v}" for k, v in res["hashes"].items()) + " |",
        f"| `pytest` | {pytest_line} |",
    ]
    for run, ri in res["rejudge_info"].items():
        L.append(f"| Re-judged | {run} with {ri['prompt']}: {ri['judged']} clean examples judged, {ri['rejected']} rejected and "
                 f"dropped (`runs/{run}/rejudge-{ri['prompt']}/verdicts.jsonl`, `rejudge.py`) |")
    L += [
        "",
        "## Counts per run",
        "",
        "| run | accepted | leak-flagged | clean | re-judge rejects | cross-run duplicates | dropped by hand | final |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    tot = Counter()
    for run in runs:
        row = Counter(
            accepted=sum(1 for e in res["rows"] if e["run"] == run),
            flagged=sum(1 for e in res["flagged"] if e["run"] == run),
            clean=sum(1 for e in res["clean"] if e["run"] == run),
            rejudge=sum(1 for e in res["rejudged"] if e["run"] == run),
            xdup=sum(1 for e in res["xdups"] if e["run"] == run),
            hand=sum(1 for e in res["hand"] if e["run"] == run),
            final=sum(1 for e in final if e["run"] == run))
        tot.update(row)
        L.append(f"| {run} | {row['accepted']} | {row['flagged']} | {row['clean']} | {row['rejudge']} | {row['xdup']} | "
                 f"{row['hand']} | {row['final']} |")
    L.append(f"| **total** | {tot['accepted']} | {tot['flagged']} | {tot['clean']} | {tot['rejudge']} | {tot['xdup']} | "
             f"{tot['hand']} | **{tot['final']}** |")
    if res["rejudge_info"]:
        L += ["", "Dropped by the re-judge (`build.rejudge`; the critic's code and reason):" + ("" if res["rejudged"] else " none.")]
        for e in res["rejudged"]:
            r = e["rejudge"]
            L.append(f"- `{e['id']}` ({e['task_type']}): {r['code']} ({r['prompt']}). {r['reason']}")
    L += ["", "Cross-run duplicates dropped: " + (", ".join(f"`{d['id']}` ({d['reasons'][0]})" for d in res["xdups"])
                                                    if res["xdups"] else "none (the earlier example is kept when there is one)."),
          ""]
    L.append("Dropped by hand (`build.drop_ids`):" + ("" if res["hand"] else " none."))
    for e in res["hand"]:
        L.append(f"- `{e['id']}`: {res['drops'][e['id']] or 'no reason given'}")
    if res.get("hand_gone"):
        L += ["", "Listed in `build.drop_ids` but already left out by an earlier step (the leak check, the "
              "re-judge or cross-run dedup):"]
        L += [f"- `{i}`: {res['drops'][i] or 'no reason given'}" for i in res["hand_gone"]]
    if res["mismatch"]:
        L += ["", "The fresh leak check disagrees with a run's stored flag for these examples (the fresh check is used):", ""]
        L += [f"- `{m['id']}`: stored {m['stored']}, now {m['now']} ({'; '.join(m['reasons']) or 'no reason'})" for m in res["mismatch"]]
    else:
        L += ["", "The fresh leak check agrees with every run's stored flag."]

    # fields
    lo, hi = cfg["field_share"]["min"], cfg["field_share"]["max"]
    fa, ft, fd = (Counter(r["field"] for r in rs) for rs in (final, train, dev))
    L += ["", f"## Fields (target {lo:.0%} to {hi:.0%} each)", "",
          "| field | all | share | train | train share | dev | dev share | in target (train) |",
          "|---|---:|---:|---:|---:|---:|---:|---|"]
    for f in cfg["fields"]:
        s = ft[f] / max(1, len(train))
        L.append(f"| {f} | {fa[f]} | {fa[f] / max(1, n):.2%} | {ft[f]} | {s:.2%} | {fd[f]} | {fd[f] / max(1, len(dev)):.2%} | "
                 f"{'yes' if lo <= s <= hi else '**no**'} |")

    # task types and forms
    ta = Counter(e["task_type"] for e in final)
    L += ["", "## Task types", "", "| task type | examples | share | target |", "|---|---:|---:|---:|"]
    for t, share in cfg["task_shares"].items():
        L.append(f"| {t} | {ta[t]} | {pct(ta[t] / max(1, n))} | {share:.0%} |")
    fo = Counter((e["task_type"], e.get("task_form")) for e in final)
    L += ["", "Question forms (share within the task type; pilot-01's writer_v1 had no forms, shown as «none»):", "",
          "| task type | form | examples | share in type | target |", "|---|---|---:|---:|---:|"]
    for t, forms in cfg["task_forms"].items():
        for form, w in forms.items():
            L.append(f"| {t} | {form} | {fo[(t, form)]} | {pct(fo[(t, form)] / max(1, ta[t]))} | {w:.0%} |")
        if fo[(t, None)]:
            L.append(f"| {t} | none | {fo[(t, None)]} | {pct(fo[(t, None)] / max(1, ta[t]))} | |")
    to = Counter(e["term_origin"] for e in final)
    terms_o = Counter()
    for tid, origin in {e["term_id"]: e["term_origin"] for e in final}.items():
        terms_o[origin] += 1
    L += ["", "Term origin: " + "; ".join(f"{k} {terms_o[k]} terms, {to[k]} examples" for k in sorted(to)) + "."]

    # critic and code checks
    L += ["", "## Critic pass rates and code rejects", "",
          "Pass rate = tasks the critic accepted / tasks it judged (tasks that failed the code checks never reach it). "
          "Counted from each run's `examples.jsonl` and `rejected.jsonl`, before the leak filter. A re-judge row counts "
          "the run's clean examples (after the leak filter) that the later critic judged again.", "",
          "| run | prompts | judged | critic rejects | pass rate | code rejects |", "|---|---|---:|---:|---:|---:|"]
    by_type = defaultdict(Counter)
    code_reasons = Counter()
    gen = gen_mod()
    for run in runs:
        rej = run_rejects(cfg, run)
        acc = [e for e in res["rows"] if e["run"] == run]
        dd = [x for x in rej if x["stage"] == "dedup"]
        cr = [x for x in rej if x["stage"] == "critic"]
        cd = [x for x in rej if x["stage"] == "code"]
        for e in acc + dd:
            by_type[e["task_type"]]["ok"] += 1
        for x in cr:
            by_type[x["task_type"]]["rej"] += 1
        for x in cd:
            for r in x["reasons"]:
                code_reasons[gen.reason_key(r)] += 1
        judged = len(acc) + len(dd) + len(cr)
        pv = acc[0]["prompt_versions"] if acc else {}
        L.append(f"| {run} | {pv.get('writer')} / {pv.get('critic')} | {judged} | {len(cr)} | "
                 f"{pct(1 - len(cr) / max(1, judged))} | {len(cd)} |")
        ri = res["rejudge_info"].get(run)
        if ri:
            L.append(f"| {run} re-judge | {pv.get('writer')} / {ri['prompt']} | {ri['judged']} | {ri['rejected']} | "
                     f"{pct(1 - ri['rejected'] / max(1, ri['judged']))} | |")
    L += ["", "| task type | judged | critic rejects | pass rate |", "|---|---:|---:|---:|"]
    for t in cfg["task_shares"]:
        c = by_type[t]
        L.append(f"| {t} | {c['ok'] + c['rej']} | {c['rej']} | {pct(c['ok'] / max(1, c['ok'] + c['rej']))} |")
    L += ["", "Code-check reject reasons (all runs):", "", "| reason | count |", "|---|---:|"]
    L += [f"| {k} | {v} |" for k, v in code_reasons.most_common()]

    # leak
    kinds = Counter(reason_kind(r) for e in res["flagged"] for r in e["leak"]["reasons"])
    js = [e["leak"]["jaccard"] for e in final]
    jc = [e["leak"]["context_jaccard"] for e in final if e["with_passage"]]
    cal = leak.calibration(cfg, bench, final) if bench.items_a else None
    L += ["", "## Leak check (merged set)", "",
          f"Every accepted example of the runs ({len(res['rows']):,}) was checked again against the frozen benchmark "
          f"with `leak_check.py`; {len(res['flagged'])} were flagged and left out. Reasons (an example can have more than one):", "",
          "| reason | examples |", "|---|---:|"]
    L += [f"| {k} | {v} |" for k, v in kinds.most_common()] or ["| none | 0 |"]
    L += ["",
          f"Over the {n:,} final examples: char {lc['char_n']}-gram Jaccard of question + answer against Track A question + options "
          f"(threshold {lc['jaccard_threshold']:.2f}): median {statistics.median(js) if js else 0:.3f}, "
          f"95th percentile {leak.pct(js, 0.95):.3f}, max {max(js, default=0):.3f}. "
          f"Excerpt against Track A context ({len(jc)} examples with an excerpt): median {statistics.median(jc) if jc else 0:.3f}, "
          f"max {max(jc, default=0):.3f}. Largest {lc['doc_n']}-gram share in a blocklisted document: "
          f"{max((e['leak']['doc_share'] for e in final), default=0):.3f} (flag at {lc['doc_share']:.2f}).", "",
          "| id | Jaccard | closest Track A item |", "|---|---:|---|"]
    for e in sorted(final, key=lambda e: (-e["leak"]["jaccard"], e["id"]))[:5]:
        L.append(f"| `{e['id']}` | {e['leak']['jaccard']:.4f} | `{e['leak']['jaccard_ref']}` |")
    if cal:
        rew = [r["own"] for r in cal["rewordings"]]
        L += ["", f"Threshold calibration: {len(rew)} hand rewordings of Track A items (`calibration/track_a_rewordings.jsonl`) "
                  f"score {min(rew):.3f} to {max(rew):.3f} against their own item; the final examples score at most "
                  f"{cal['hi_pilot']:.3f}. The midpoint of the gap is "
                  f"{cal['proposal'] if cal['proposal'] is not None else 'undefined (the ranges overlap)'}; the threshold in use "
                  f"stays {lc['jaccard_threshold']:.2f} (calibrated on pilot-01 and approved 2026-12-19)."]
    L += ["", "**A score under the threshold is not proof of zero leakage**; it only means that no example was close "
              "enough to a benchmark item to be flagged."]
    pairs, items_hit = leak.term_overlap([e["term_kk"] for e in final], bench.items_a)
    L += ["", "## Term overlap with Track A (reported only)", "",
          f"{len(pairs)} of {len({e['term_kk'] for e in final}):,} dataset1 terms name a Track A `key_terms_kk` entry (same stem or "
          f"the same content roots); {len(items_hit)} of {len(bench.items_a)} Track A items have a matching term. "
          "Terms are shared on purpose (A1 teaches terminology); the leak check above guards the wording."]

    # size
    L += ["", "## Size", "", "| split | examples | mean words per example | training tokens (chars / 3) |",
          "|---|---:|---:|---:|"]
    for name, rs in (("all", final), ("train", train), ("dev", dev)):
        w, t = text_stats(rs)
        L.append(f"| {name} | {len(rs):,} | {w:.1f} | {t:,.0f} |")

    # prompts and spend
    L += ["", "## Prompt versions and models", "", "| run | writer | critic | writer reasoning |", "|---|---|---|---|"]
    for run in runs:
        acc = [e for e in final if e["run"] == run]
        if acc:
            e = acc[0]
            L.append(f"| {run} | {e['prompt_versions']['writer']} | {e['prompt_versions']['critic']} | "
                     f"{json.dumps(e.get('writer_reasoning'))} |")
    models = sorted({(e["writer_model"], e["critic_model"]) for e in final})
    L += ["", "Models: " + "; ".join(f"writer `{w}`, critic `{c}`" for w, c in models)
          + ". The miner (`mine_v1`) used `" + cfg["models"]["miner"]["id"] + "`. pilot-01's records predate the "
          "`writer_reasoning` field; its value is taken from the run's logged writer requests."]
    sp = spend_by_run(cfg)
    in_ds = sorted((s for s in sp if s[0].split("/")[0] in runs), key=lambda s: (runs.index(s[0].split("/")[0]), s[0]))
    mine = [s for s in sp if s[0].startswith("mine-")]
    audit = [s for s in sp if s[0].startswith("audit-")]
    other = [s for s in sp if s not in in_ds and s not in mine and s not in audit]
    L += ["", "## Spend", "", "OpenRouter's usage.cost summed over each run's paid calls (`llm_calls.jsonl`).", "",
          "| run | kind | paid calls | spend |", "|---|---|---:|---:|"]
    for group, kind in ((in_ds, "in dataset1"), (mine, "term mining"), (audit, "audit screen (audit/), not in dataset1"),
                        (other, "test run, not in dataset1")):
        for r, cost, calls in group:
            L.append(f"| {r} | {'re-judge of ' + r.split('/')[0] if '/rejudge-' in r else kind} | {calls} | ${cost:.4f} |")
    L.append(f"| **total** | | {sum(s[2] for s in sp)} | **${sum(s[1] for s in sp):.2f}** |")

    # match with dataset2
    d2 = DATASETS / "dataset2" / "out"
    d2_train, d2_dev = dataset2_rows(d2 / "train.jsonl"), dataset2_rows(d2 / "dev.jsonl")
    L += ["", "## Size match with dataset2 (for the record)", "",
          "A1 trains on dataset1, A3 on dataset2. The counts were matched; tokens were not.", ""]
    if d2_train is None or d2_dev is None:
        L.append("dataset2 is not built (`dataset2/out/` missing): run `uv run python dataset2/generate.py` first.")
    else:
        L += ["| | dataset1 train | dataset2 train | dataset1 dev | dataset2 dev |", "|---|---:|---:|---:|---:|"]
        s = {k: text_stats(v) for k, v in (("1t", train), ("2t", d2_train), ("1d", dev), ("2d", d2_dev))}
        L.append(f"| examples | {len(train):,} | {len(d2_train):,} | {len(dev):,} | {len(d2_dev):,} |")
        L.append(f"| mean words per example | {s['1t'][0]:.1f} | {s['2t'][0]:.1f} | {s['1d'][0]:.1f} | {s['2d'][0]:.1f} |")
        L.append(f"| training tokens (chars / 3) | {s['1t'][1]:,.0f} | {s['2t'][1]:,.0f} | {s['1d'][1]:,.0f} | {s['2d'][1]:,.0f} |")
        L += ["", "Words and characters are counted over the user and assistant turns of `messages` in both datasets."]
    text = "\n".join(L) + "\n"
    path.write_text(text, encoding="utf-8")
    return text


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", default=None)
    ap.add_argument("--no-pytest", action="store_true", help="do not run pytest for the report")
    a = ap.parse_args(argv)
    cfg = load_config(a.config)
    res = build(cfg)
    pytest_line = "not run (--no-pytest)" if a.no_pytest else run_pytest()
    write_report(cfg, res, pytest_line)
    tr, dv = res["files"]["train.jsonl"], res["files"]["dev.jsonl"]
    print(f"{len(res['final'])} examples ({len(tr)} train, {len(dv)} dev); leak-flagged {len(res['flagged'])}, "
          f"cross-run duplicates {len(res['xdups'])}, dropped by hand {len(res['hand'])} -> {res['out']}")
    print("sha256: " + ", ".join(f"{k} {v}" for k, v in res["hashes"].items()))
    print(f"pytest: {pytest_line}; report -> {REPORT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
