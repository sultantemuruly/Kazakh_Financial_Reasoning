"""Build a run's term queue from the legal and mined term lists (no LLM, no network).

    uv run python dataset1/term_queue.py --run pilot-01 --terms 50

(Named term_queue.py, not queue.py: a dataset1/queue.py on sys.path would shadow the standard
library's `queue` module, which concurrent.futures and the openai client import.)

Steps, all deterministic (config `seed`):
  1. Merge out/terms_legal.jsonl and out/terms_mined.jsonl.
  2. Drop terms that match `terms.reject_patterns`, are too long or short, or (Social Code only)
     have no finance root in the term or its definition.
  3. Deduplicate: one row per Track A term_stem (legal definitions first, then the term mined from
     the most passages), then drop a term that shares its content roots with a term kept before it
     (the idea of Track A's same_concept, narrowed: see common.py), or that config
     `terms.same_concept` lists in one group with it (one concept in other words).
  4. Cap the list so no source document gives more than `terms.max_doc_share` of
     `terms.target_total` terms.
  5. Drop terms that name the same concept as a term in any run of `terms.exclude_runs`, and terms
     whose own passage has no sentence with the whole term (every word: full_term_in_text), since
     their excerpt would not show the term.
  6. Pick the next N terms round-robin over the eight fields (seeded order within a field), with
     no source over `max_doc_share` of the run.
  7. Attach one or two supporting passages (the term's own passage and another pool passage that
     uses it, from another source when possible), an excerpt of each (<= limits.excerpt_words),
     a related second term for `distinguish` (same field, same or neighbouring passage), and three
     or four task types so the run's mix follows `task_shares`.

Writes runs/<run>/queue.jsonl and runs/<run>/queue_stats.json and prints a coverage table
before any paid call.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter, defaultdict
from functools import lru_cache
from pathlib import Path

if str(Path(__file__).resolve().parent) not in sys.path:  # as a script it is sys.path[0] already
    sys.path.insert(0, str(Path(__file__).resolve().parent))

from common import (  # noqa: E402
    excerpt, full_term_in_text, load_config, load_passages, out_dir, read_jsonl, run_dir, same_term, seeded,
    sentences, short_hash, stem_key, term_roots, term_stem, word_count, write_jsonl, WORD, _root_same, names_excluded,
)

LATIN = re.compile(r"[A-Za-z]")
CONJUNCTIONS = {"мен", "бен", "пен", "және", "немесе", "не"}

SOCIAL_FINANCE = re.compile(
    r"зейнетақ|жарна|төлем|жәрдемақ|сақтандыр|аударым|табыс|кіріс|қор|актив|ақша|аннуитет|салық|"
    r"инвестиц|кірістілік|міндеттеме|шот|қаражат|өтемақ",
    re.I,
)
FIELD_ORDER_KEY = "fields"


# ---------------------------------------------------------------- 1-2 merge and reject


def reject_reason(row: dict, cfg: dict) -> str | None:
    t = cfg["terms"]
    term = row["term_kk"]
    if len(term) < t["min_chars"]:
        return "too short"
    if word_count(term) > t["max_words"]:
        return "too long"
    if t.get("reject_latin") and LATIN.search(term):
        return "latin letters"
    if t.get("reject_repeated_word"):
        ws = [w for w in term_stem(term).split() if len(w) >= 3 and w not in CONJUNCTIONS]
        if len(ws) != len(set(ws)):
            return "same word twice"
    for pat in t["reject_patterns"]:
        if re.search(pat, term, re.I):
            return f"pattern {pat}"
    if row["source_id"] == "social_code" and not SOCIAL_FINANCE.search(term + " " + row.get("definition_kk", "")):
        return "social code: no finance root"
    return None


# ---------------------------------------------------------------- 3 dedup


def group_by_stem(rows: list[dict]) -> list[dict]:
    """One canonical row per stem. Legal definitions (with a definition) win; else the form mined
    most often. The row lists every passage the stem was found in."""
    groups: dict[str, list[dict]] = defaultdict(list)
    for r in rows:
        groups[stem_key(r["term_kk"])].append(r)
    out = []
    for stem in sorted(groups):
        g = groups[stem]
        legal = [r for r in g if r["term_origin"] == "legal_definition"]
        forms = Counter(r["term_kk"] for r in g)
        if legal:
            best = sorted(legal, key=lambda r: (not r.get("definition_kk"), r["passage_id"], r["term_kk"]))[0]
            field = best["field"]
        else:
            form = sorted(forms, key=lambda f: (-forms[f], f))[0]
            best = sorted((r for r in g if r["term_kk"] == form), key=lambda r: r["passage_id"])[0]
            fields = Counter(r["field"] for r in g)
            field = sorted(fields, key=lambda f: (-fields[f], f))[0]
        passages = sorted({r["passage_id"] for r in g})
        out.append({**{k: best[k] for k in ("term_kk", "definition_kk", "passage_id", "source_id", "term_origin")},
                    "field": field, "stem": stem, "n_passages": len(passages), "found_in": passages})
    return out


def priority(r: dict) -> tuple:
    return (r["term_origin"] != "legal_definition", -r["n_passages"], r["stem"])


def concept_groups(cfg: dict | None) -> dict[str, int]:
    """stem_key -> group number for config `terms.same_concept`: terms that name one concept in
    other words, which root dedup cannot see (базистік тармақ / базистік пункт). After batch-02."""
    groups = ((cfg or {}).get("terms") or {}).get("same_concept") or []
    return {stem_key(t): i for i, g in enumerate(groups) for t in g}


class RootIndex:
    """Kept terms by root prefix, so a new term is compared only with terms that share a root.
    `concepts` (concept_groups) makes two terms of one listed group clash as well."""

    def __init__(self, concepts: dict[str, int] | None = None):
        self.terms: list[tuple[str, set[str]]] = []
        self.by_prefix: dict[str, set[int]] = defaultdict(set)
        self.concepts = concepts or {}
        self.by_concept: dict[int, str] = {}

    def add(self, term: str) -> None:
        roots = term_roots(term)
        i = len(self.terms)
        self.terms.append((term, roots))
        for r in roots:
            self.by_prefix[r[:4]].add(i)
        g = self.concepts.get(stem_key(term))
        if g is not None:
            self.by_concept.setdefault(g, term)

    def clash(self, term: str) -> str | None:
        g = self.concepts.get(stem_key(term))
        if g is not None and g in self.by_concept:
            return self.by_concept[g]
        roots = term_roots(term)
        cand = set()
        for r in roots:
            cand |= self.by_prefix.get(r[:4], set())
        st = stem_key(term)
        for i in sorted(cand):
            other = self.terms[i][0]
            if same_term(term, other):
                return other
        for other, _ in self.terms:  # identical stems with no 4-letter root (abbreviations)
            if not roots and stem_key(other) == st:
                return other
        return None


def dedup_roots(groups: list[dict], concepts: dict[str, int] | None = None) -> tuple[list[dict], list[dict]]:
    kept, dropped = [], []
    idx = RootIndex(concepts)
    for r in sorted(groups, key=priority):
        other = idx.clash(r["term_kk"])
        if other:
            dropped.append({**r, "drop_reason": f"same concept as «{other}»"})
            continue
        idx.add(r["term_kk"])
        kept.append(r)
    return kept, dropped


# ---------------------------------------------------------------- 4 cap


def cap_per_document(rows: list[dict], cap: int) -> tuple[list[dict], list[dict]]:
    kept, dropped, n = [], [], Counter()
    for r in sorted(rows, key=priority):
        if n[r["source_id"]] >= cap:
            dropped.append({**r, "drop_reason": f"document cap {cap}"})
            continue
        n[r["source_id"]] += 1
        kept.append(r)
    return kept, dropped


# ---------------------------------------------------------------- 5 exclude earlier runs


def earlier_terms(runs_dir: Path, run_ids: list[str]) -> list[str]:
    """Terms an earlier run used: those it processed (term_results.jsonl), so the unprocessed tail
    of a run stopped by its spend cap can be drawn again; its whole queue if it has no results."""
    terms = []
    for rid in run_ids:
        path = runs_dir / rid / "queue.jsonl"
        if not path.exists():
            raise FileNotFoundError(f"exclude_runs: {path} not found")
        results = read_jsonl(runs_dir / rid / "term_results.jsonl")
        terms += [r["term_kk"] for r in (results or read_jsonl(path))]
    return terms


def exclude(rows: list[dict], earlier: list[str], concepts: dict[str, int] | None = None) -> tuple[list[dict], list[dict]]:
    if not earlier:
        return rows, []
    idx = RootIndex(concepts)
    for t in earlier:
        idx.add(t)
    kept, dropped = [], []
    for r in rows:
        other = idx.clash(r["term_kk"])
        if other:
            dropped.append({**r, "drop_reason": f"used in an earlier run as «{other}»"})
        else:
            kept.append(r)
    return kept, dropped


# ---------------------------------------------------------------- 6 pick


def pick(rows: list[dict], n: int, fields: list[str], max_doc_share: float, seed: int, run: str) -> list[dict]:
    """Round-robin over fields; within a field a seeded order. No source above the run cap."""
    pools: dict[str, list[dict]] = {f: [] for f in fields}
    for r in sorted(rows, key=lambda r: r["stem"]):
        pools.setdefault(r["field"], []).append(r)
    for f in fields:
        seeded(seed, run, f).shuffle(pools[f])
    cap = max(1, int(max_doc_share * n))
    per_src: Counter = Counter()
    out: list[dict] = []
    active = [f for f in fields if pools[f]]
    while len(out) < n and active:
        for f in list(active):
            if len(out) >= n:
                break
            chosen = next((r for r in pools[f] if per_src[r["source_id"]] < cap), None)
            if chosen is None:
                active.remove(f)
                continue
            pools[f].remove(chosen)
            per_src[chosen["source_id"]] += 1
            out.append(chosen)
    return out


# ---------------------------------------------------------------- 7 passages, term2, task types


@lru_cache(maxsize=200_000)
def _wstem(w: str) -> str:
    return term_stem(w)


class PassageStems:
    def __init__(self, passages: list[dict]):
        self.by_id = {p["passage_id"]: p for p in passages}
        self._stems: dict[str, set[str]] = {}
        self._names: dict[str, str | None] = {}

    def stems(self, pid: str) -> set[str]:
        s = self._stems.get(pid)
        if s is None:
            s = self._stems[pid] = {_wstem(w) for w in WORD.findall(self.by_id[pid]["text"].lower()) if len(w) >= 3}
        return s

    def names(self, pid: str, cfg: dict) -> str | None:
        """The excluded organisation the passage names (cached)."""
        if pid not in self._names:
            p = self.by_id[pid]
            self._names[pid] = names_excluded(p["text"], p["source_id"], cfg)
        return self._names[pid]

    def uses(self, pid: str, term: str) -> bool:
        ws = [w for w in term_stem(term).split() if len(w) >= 3]
        if not ws:
            return term.lower() in self.by_id[pid]["text"].lower()
        have = self.stems(pid)
        return all(w in have or any(h.startswith(w) for h in have if len(w) >= 4) for w in ws)


def support_passages(row: dict, ps: PassageStems, seed: int, cfg: dict | None = None) -> list[str]:
    """The term's own passage, plus one other pool passage that uses every word of the term:
    one it was also found in, else one found by search; another source preferred. A passage that
    names an excluded organisation (config `excluded_names`) is never chosen."""
    own = row["passage_id"]

    def ok(pid: str) -> bool:
        return cfg is None or not ps.names(pid, cfg)

    found = [p for p in row["found_in"] if p != own and p in ps.by_id and ok(p)]
    if not found:
        cands = [pid for pid in sorted(ps.by_id) if pid != own and ps.uses(pid, row["term_kk"]) and ok(pid)]
        found = cands
    if not found:
        return [own]
    other_src = [p for p in found if ps.by_id[p]["source_id"] != row["source_id"]]
    pool = other_src or found
    return [own, seeded(seed, "support", row["stem"]).choice(sorted(pool))]


def _pnum(pid: str) -> int:
    m = re.search(r"\.p(\d+)$", pid)
    return int(m.group(1)) if m else -1


def related_term(row: dict, candidates: list[dict], window: int = 3) -> str | None:
    """A second term from the same field and the same or a neighbouring passage of the same
    source, not the same concept. A term sharing a root with the first is preferred (closer
    contrast); then the nearest passage; then the stem."""
    base = _pnum(row["passage_id"])
    best = None
    for c in candidates:
        if c is row or c["field"] != row["field"] or c["source_id"] != row["source_id"]:
            continue
        dist = abs(_pnum(c["passage_id"]) - base)
        if dist > window or same_term(c["term_kk"], row["term_kk"]):
            continue
        shares = any(_root_same(a, b) for a in term_roots(c["term_kk"]) for b in term_roots(row["term_kk"]))
        key = (not shares, dist, c["stem"])
        if best is None or key < best[0]:
            best = (key, c["term_kk"])
    return best[1] if best else None


def assign_task_types(n_terms: int, shares: dict[str, float], per_term: list[int]) -> list[list[str]]:
    """Three or four distinct task types per term (even positions get the larger count), chosen
    by the largest shortfall against the target shares so far. Deterministic."""
    types = list(shares)
    used = Counter()
    total = 0
    out = []
    for i in range(n_terms):
        k = per_term[-1] if i % 2 == 0 else per_term[0]
        chosen: list[str] = []
        for _ in range(k):
            best = min((t for t in types if t not in chosen),
                       key=lambda t: ((used[t] + 1) / shares[t] if shares[t] else float("inf"), types.index(t)))
            chosen.append(best)
            used[best] += 1
            total += 1
        out.append([t for t in types if t in chosen])  # fixed order within a term
    return out


def assign_forms(types: list[list[str]], forms: dict[str, dict[str, float]], seed: int, run: str) -> list[list[str | None]]:
    """A question form per task: for each task type, the form with the largest shortfall against
    its weight so far; ties broken by a seeded order. Deterministic; no form dominates."""
    used: dict[str, Counter] = {t: Counter() for t in forms}
    out = []
    for i, tt in enumerate(types):
        row = []
        for t in tt:
            w = forms.get(t)
            if not w:
                row.append(None)
                continue
            names = list(w)
            seeded(seed, run, "form", i, t).shuffle(names)
            best = min(names, key=lambda f: (used[t][f] + 1) / w[f])
            used[t][best] += 1
            row.append(best)
        out.append(row)
    return out


def term_id(row: dict) -> str:
    return f"{row['source_id']}.p{_pnum(row['passage_id']):05d}.{short_hash(row['stem'])}"


# ---------------------------------------------------------------- build


def load_terms(cfg: dict) -> list[dict]:
    od = out_dir(cfg)
    legal, mined = read_jsonl(od / "terms_legal.jsonl"), read_jsonl(od / "terms_mined.jsonl")
    if not legal:
        raise SystemExit(f"{od / 'terms_legal.jsonl'} is missing or empty: run dataset1/terms.py first")
    if not mined:
        print(f"note: {od / 'terms_mined.jsonl'} is missing or empty (run dataset1/mine_terms.py); legal terms only")
    return legal + mined


def build(cfg: dict, terms: list[dict], passages: list[dict], run: str, n: int,
          exclude_runs: list[str] | None = None) -> tuple[list[dict], dict]:
    t = cfg["terms"]
    stats: dict = {"input": Counter(r["term_origin"] for r in terms)}
    rows = []
    rejected = Counter()
    for r in terms:
        why = reject_reason(r, cfg)
        if why:
            rejected[why.split(" ")[0] if why.startswith("pattern") else why] += 1
        else:
            rows.append(r)
    stats["rejected"] = rejected
    groups = group_by_stem(rows)
    stats["after_stem_dedup"] = Counter(r["term_origin"] for r in groups)
    concepts = concept_groups(cfg)
    kept, dropped_roots = dedup_roots(groups, concepts)
    stats["after_root_dedup"] = Counter(r["term_origin"] for r in kept)
    cap = max(1, int(t["max_doc_share"] * t["target_total"]))
    kept, dropped_cap = cap_per_document(kept, cap)
    stats["doc_cap"] = cap
    stats["dropped_doc_cap"] = Counter(r["source_id"] for r in dropped_cap)
    stats["after_caps"] = Counter(r["term_origin"] for r in kept)
    stats["after_caps_field_origin"] = Counter(f"{r['field']}|{r['term_origin']}" for r in kept)
    ex_runs = t.get("exclude_runs", []) if exclude_runs is None else exclude_runs
    available, dropped_ex = exclude(kept, earlier_terms(run_dir(cfg, run, create=False).parent, ex_runs), concepts)
    stats["excluded_earlier_runs"] = len(dropped_ex)
    stats["available"] = len(available)

    ps = PassageStems(passages)
    # the term's own passage is excerpt 1: a term found only in a passage naming an excluded
    # organisation is dropped
    named = [r for r in available if r["passage_id"] in ps.by_id and ps.names(r["passage_id"], cfg)]
    named_ids = {id(r) for r in named}
    available = [r for r in available if id(r) not in named_ids]
    stats["dropped_excluded_names"] = len(named)
    # the term's own passage must hold the whole term in one sentence, or excerpt 1 cannot show it
    # (docs/archive/dataset1_reviews/batch-02.md §9 P1: half-matches gave excerpts without the term)
    no_term = [r for r in available if r["passage_id"] in ps.by_id
               and not any(full_term_in_text(r["term_kk"], s) for s in sentences(ps.by_id[r["passage_id"]]["text"]))]
    no_term_ids = {id(r) for r in no_term}
    available = [r for r in available if id(r) not in no_term_ids]
    stats["dropped_term_not_in_passage"] = len(no_term)
    stats["dropped_term_not_in_passage_origin"] = Counter(r["term_origin"] for r in no_term)
    stats["available"] = len(available)
    chosen = pick(available, n, cfg["fields"], t["max_doc_share"], cfg["seed"], run)
    types = assign_task_types(len(chosen), cfg["task_shares"], cfg["tasks_per_term"])
    forms = assign_forms(types, cfg.get("task_forms", {}), cfg["seed"], run)
    queue = []
    max_w = cfg["limits"]["excerpt_words"]
    for i, (r, tt, ff) in enumerate(zip(chosen, types, forms)):
        sup = support_passages(r, ps, cfg["seed"], cfg)
        ex = [{"passage_id": pid, "source_id": ps.by_id[pid]["source_id"],
               "text": excerpt(ps.by_id[pid]["text"], r["term_kk"], max_w)} for pid in sup]
        queue.append({
            "term_id": term_id(r), "run": run, "position": i, "term_kk": r["term_kk"], "stem": r["stem"],
            "definition_kk": r.get("definition_kk", ""), "term_origin": r["term_origin"], "field": r["field"],
            "source_id": r["source_id"], "passage_id": r["passage_id"], "n_passages": r["n_passages"],
            "support_passage_ids": sup, "excerpts": ex,
            "term2_kk": related_term(r, kept) if "distinguish" in tt else None,
            "task_types": tt, "task_forms": ff,
        })
    stats["queue_field_origin"] = Counter(f"{q['field']}|{q['term_origin']}" for q in queue)
    stats["queue_task_types"] = Counter(t for q in queue for t in q["task_types"])
    stats["queue_task_forms"] = Counter(f"{t}|{f}" for q in queue for t, f in zip(q["task_types"], q["task_forms"]))
    stats["queue_sources"] = Counter(q["source_id"] for q in queue)
    return queue, stats


def coverage_table(stats: dict, fields: list[str]) -> str:
    lines = ["term list after dedup and caps (all runs):",
             f"{'field':24s} {'legal':>6s} {'mined':>6s} {'total':>6s}"]
    fo = stats["after_caps_field_origin"]
    tot = 0
    for f in fields:
        lg, mn = fo.get(f"{f}|legal_definition", 0), fo.get(f"{f}|mined", 0)
        tot += lg + mn
        lines.append(f"{f:24s} {lg:6d} {mn:6d} {lg + mn:6d}")
    lines.append(f"{'total':24s} {'':6s} {'':6s} {tot:6d}")
    q = stats["queue_field_origin"]
    nq = sum(q.values())
    lines += ["", "this run's queue:", f"{'field':24s} {'legal':>6s} {'mined':>6s} {'total':>6s} {'share':>6s}"]
    for f in fields:
        lg, mn = q.get(f"{f}|legal_definition", 0), q.get(f"{f}|mined", 0)
        lines.append(f"{f:24s} {lg:6d} {mn:6d} {lg + mn:6d} {((lg + mn) / nq if nq else 0):6.0%}")
    tt = stats["queue_task_types"]
    nt = sum(tt.values())
    lines += ["", "task types: " + ", ".join(f"{k} {v} ({v / nt:.0%})" for k, v in tt.items()) + f"; total {nt}"]
    lines.append("sources: " + ", ".join(f"{k} {v}" for k, v in sorted(stats["queue_sources"].items())))
    return "\n".join(lines)


def _jsonable(stats: dict) -> dict:
    return {k: (dict(sorted(v.items())) if isinstance(v, Counter) else v) for k, v in stats.items()}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--run", required=True)
    ap.add_argument("--terms", type=int, required=True)
    ap.add_argument("--config", default=None)
    ap.add_argument("--pool", default=None, help="override paths.passages")
    a = ap.parse_args(argv)
    cfg = load_config(a.config)
    terms = load_terms(cfg)
    passages = load_passages(cfg, a.pool)
    queue, stats = build(cfg, terms, passages, a.run, a.terms)
    rd = run_dir(cfg, a.run)
    write_jsonl(rd / "queue.jsonl", queue)
    (rd / "queue_stats.json").write_text(json.dumps(_jsonable(stats), ensure_ascii=False, indent=1, sort_keys=True) + "\n",
                                         encoding="utf-8")
    print(f"input: {dict(stats['input'])}; rejected: {sum(stats['rejected'].values())} {dict(stats['rejected'])}")
    print(f"after stem dedup {dict(stats['after_stem_dedup'])}; after root dedup {dict(stats['after_root_dedup'])}; "
          f"after document cap ({stats['doc_cap']}) {dict(stats['after_caps'])}; "
          f"excluded by earlier runs {stats['excluded_earlier_runs']}; passage names an excluded organisation {stats.get('dropped_excluded_names', 0)}; "
          f"own passage lacks the whole term {stats.get('dropped_term_not_in_passage', 0)}; available {stats['available']}")
    print()
    print(coverage_table(stats, cfg["fields"]))
    print(f"\nqueue: {len(queue)} terms -> {rd / 'queue.jsonl'}")
    if len(queue) < a.terms:
        print(f"WARNING: only {len(queue)} of {a.terms} terms available")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
