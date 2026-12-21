"""Code checks of the final dataset1 file before training (audit, step 1). No LLM, no network.

    uv run python dataset1/audit/audit.py                 # all checks -> audit/flags.jsonl, counts on stdout
    uv run python dataset1/audit/audit.py --no-leak       # skip the leak check (fast)
    uv run python dataset1/audit/audit.py show ID [ID..]  # an example with the definition and excerpts the writer saw
    uv run python dataset1/audit/audit.py sample          # the seeded reading lists of step 3 -> audit/reading.json

Reads `out/dataset1.jsonl` as build.py wrote it and each run's `queue.jsonl` (the definition and the
excerpts the writer saw). Changes nothing in out/ or runs/. The checks (AUDIT.md, step 1):

  schema       record keys and types, unique ids, one user and one assistant turn, task fields that
               agree with each other, the shown excerpt equal to the queue's excerpt 1
  cut          empty text, unbalanced «», bare question or answer ending without final punctuation
  script       a word mixing Cyrillic and Latin letters; Russian function words
  sentences    an answer outside 1 to 4 sentences (checks.sentence_count, as the pipeline counts)
  excerpt      an excerpt task whose shown excerpt never has the term's words together (within the
               term's word count + 2 tokens); leak_check only asks for each word somewhere
  split        a term_id, a same_concept group or a term name in both train and dev; dev share per field
  dup          exact duplicate questions or answers; char 6-gram Jaccard >= 0.60 on question + answer
               (excerpt removed, as generate.dedup) over all pairs
  excluded     an excluded organisation (config `excluded_names`) in the question, answer or excerpt;
               a hit is marked exempt when the text comes from the Social Code (allowed_sources)
  leak         leak_check.Benchmark.check on every record (8-grams, 13-gram document share, Jaccard)
  number       a number, percentage or year in an answer that is in none of: the question, the
               definition, the excerpts the writer saw
  consistency  candidate groups: distinguish pairs (unordered, by stem) that appear more than once,
               and terms with four or more examples (by term_id)

Each flag is one row of audit/flags.jsonl: {"id", "check", "detail"}. That file is local output
(do not commit it). Deterministic: no clock, no randomness except seeded samples.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
D1 = HERE.parent
if str(D1) not in sys.path:
    sys.path.insert(0, str(D1))

from common import (  # noqa: E402
    EXCERPT_LEAD, WITH_PASSAGE, d2_leak, dpath, full_term_in_text, load_config, load_module, read_jsonl, run_dir,
    seeded, source_of, stem_key, words,
)

RECORD_KEYS = ["id", "term_id", "messages", "task_type", "task_form", "with_passage", "term_kk", "term2_kk",
               "term_origin", "field", "source_id", "passage_id", "support_passage_ids", "excerpt_passage_id",
               "run", "split", "writer_model", "writer_reasoning", "critic_model", "critic_verdict", "prompt_versions"]
FLAGS = HERE / "flags.jsonl"
READING = HERE / "reading.json"

CYR = "а-яёәғқңөұүһі"
MIXED = re.compile(rf"\b(?=\w*[{CYR}])(?=\w*[a-z])\w+\b", re.I)
# Russian function words that are not Kazakh words. «не» and «да» are Kazakh too, so they are not listed.
RUSSIAN = {"и", "в", "на", "что", "это", "для", "по", "от", "как", "или", "который", "которые", "также", "является"}
FINAL_PUNCT = tuple(".!?…»)\"")
NUMBER = re.compile(r"(?<![\w.,])(\d{1,3}(?:[ \u00a0]\d{3})+(?:[.,]\d+)?|\d+(?:[.,]\d+)?)(\s*%)?")
YEAR = re.compile(r"^(19|20)\d\d$")


# ---------------------------------------------------------------- text helpers


def bare_question(user: str) -> tuple[str | None, str]:
    """(shown excerpt or None, question) of a composed user turn (generate.compose_user in reverse)."""
    if user.startswith(EXCERPT_LEAD) and "\n\n" in user:
        body = user[len(EXCERPT_LEAD):].strip()
        exc, q = body.rsplit("\n\n", 1)
        return exc.strip()[1:-1] if exc.strip().startswith("«") and exc.strip().endswith("»") else exc.strip(), q.strip()
    return None, user.strip()


def cut_issues(text: str) -> list[str]:
    t = (text or "").strip()
    if not t:
        return ["empty"]
    out = []
    if t.count("«") != t.count("»"):
        out.append(f"unbalanced «» ({t.count('«')} / {t.count('»')})")
    if not t.endswith(FINAL_PUNCT):
        out.append(f"no final punctuation (ends «…{t[-25:]}»)")
    return out


def mixed_words(text: str) -> list[str]:
    return MIXED.findall(text or "")


def russian_words(text: str) -> list[str]:
    return [w for w in re.findall(rf"[{CYR}]+", (text or "").lower()) if w in RUSSIAN]


def norm_number(s: str) -> str:
    s = s.replace("\u00a0", "").replace(" ", "").replace(",", ".")
    if "." in s:
        s = s.rstrip("0").rstrip(".") or "0"
    return s


def numbers(text: str) -> list[tuple[str, str]]:
    """(normalised number, kind) for each number in the text; kind is percent, year or number."""
    out = []
    for m in NUMBER.finditer(text or ""):
        n = norm_number(m.group(1))
        kind = "percent" if m.group(2) or re.match(r"\s*пайыз", text[m.end():m.end() + 8]) else (
            "year" if YEAR.match(n) else "number")
        out.append((n, kind))
    return out


THOUSANDS_DOT = re.compile(r"(?<=\d)[.,](?=\d{3}(?!\d))")


def number_set(text: str) -> set[str]:
    """Numbers of a source text, also read with «.» or «,» before three digits as a thousands
    separator (financial statements write 301.241 for 301 241)."""
    text = text or ""
    return {n for n, _ in numbers(text)} | {n for n, _ in numbers(THOUSANDS_DOT.sub("", text))}


def term_phrase_in(term: str, text: str, slack: int = 2) -> bool:
    """The whole term in one window of its word count + `slack` tokens (full_term_in_text on the
    window). Stricter than leak_check's whole-text test, which finds each word anywhere."""
    n = len(words(term))
    toks = words(text)
    return any(full_term_in_text(term, " ".join(toks[i:i + n + slack])) for i in range(max(1, len(toks))))


# ---------------------------------------------------------------- loading


def load_final(cfg: dict, path: Path | None = None) -> list[dict]:
    return read_jsonl(path or (dpath(cfg, "out") / "dataset1.jsonl"))


def load_queues(cfg: dict, runs: list[str]) -> dict[str, dict]:
    out = {}
    for run in runs:
        for q in read_jsonl(run_dir(cfg, run, create=False) / "queue.jsonl"):
            out[q["term_id"]] = q
    return out


def concept_of(cfg: dict) -> dict[str, int]:
    groups = (cfg.get("terms") or {}).get("same_concept") or []
    return {stem_key(t): i for i, g in enumerate(groups) for t in g}


# ---------------------------------------------------------------- checks


def check_schema(r: dict, cfg: dict, queue: dict | None) -> list[str]:
    out = []
    if list(r.keys()) != RECORD_KEYS:
        out.append(f"keys differ: missing {sorted(set(RECORD_KEYS) - set(r))}, extra {sorted(set(r) - set(RECORD_KEYS))}")
    types = {"id": str, "term_id": str, "messages": list, "task_type": str, "with_passage": bool, "term_kk": str,
             "term_origin": str, "field": str, "source_id": str, "passage_id": str, "support_passage_ids": list,
             "run": str, "split": str, "writer_model": str, "critic_model": str, "critic_verdict": str,
             "prompt_versions": dict}
    for k, t in types.items():
        if not isinstance(r.get(k), t):
            out.append(f"{k} is {type(r.get(k)).__name__}, not {t.__name__}")
    msgs = r.get("messages") or []
    if [m.get("role") for m in msgs] != ["user", "assistant"]:
        out.append(f"roles {[m.get('role') for m in msgs]}")
    if any(not isinstance(m.get("content"), str) or set(m) != {"role", "content"} for m in msgs):
        out.append("message without string content or with extra keys")
    tt = r.get("task_type")
    if tt not in cfg["task_shares"]:
        out.append(f"task_type {tt!r}")
    elif r.get("task_form") not in (None, *cfg["task_forms"][tt]):
        out.append(f"task_form {r.get('task_form')!r} not a form of {tt}")
    if r.get("field") not in cfg["fields"]:
        out.append(f"field {r.get('field')!r}")
    if r.get("split") not in ("train", "dev"):
        out.append(f"split {r.get('split')!r}")
    if r.get("run") not in cfg["build"]["runs"]:
        out.append(f"run {r.get('run')!r}")
    if r.get("term_origin") not in ("legal_definition", "mined"):
        out.append(f"term_origin {r.get('term_origin')!r}")
    if r.get("critic_verdict") != "accept":
        out.append(f"critic_verdict {r.get('critic_verdict')!r}")
    wp = tt in WITH_PASSAGE
    if r.get("with_passage") != wp:
        out.append(f"with_passage {r.get('with_passage')} for {tt}")
    if wp != bool(r.get("excerpt_passage_id")):
        out.append(f"excerpt_passage_id {r.get('excerpt_passage_id')!r} for {tt}")
    if (tt == "distinguish") != bool(r.get("term2_kk")):
        out.append(f"term2_kk {r.get('term2_kk')!r} for {tt}")
    if not str(r.get("id", "")).startswith(f"d1.{r.get('term_id')}.t") or not str(r.get("id", "")).endswith(f".{tt}"):
        out.append("id does not match term_id and task_type")
    if r.get("passage_id") and r.get("support_passage_ids") and r["passage_id"] != r["support_passage_ids"][0]:
        out.append("passage_id is not the first support passage")
    if queue is None:
        out.append("term not in any run's queue.jsonl")
    elif msgs:
        exc, _ = bare_question(msgs[0].get("content", ""))
        if wp:
            first = queue["excerpts"][0]
            if exc != first["text"]:
                out.append("shown excerpt differs from the queue's excerpt 1")
            if r.get("excerpt_passage_id") != first["passage_id"]:
                out.append("excerpt_passage_id is not the queue's excerpt 1")
        elif exc is not None:
            out.append(f"{tt} shows an excerpt")
        if queue["term_kk"] != r.get("term_kk"):
            out.append("term_kk differs from the queue")
    return out


def ngram_sets(rows: list[dict]) -> list[set[int]]:
    lk = d2_leak()
    out = []
    for r in rows:
        _, q = bare_question(r["messages"][0]["content"])
        out.append({hash(g) for g in lk.char_ngrams(lk.normalize(q + " " + r["messages"][1]["content"]))})
    return out


def near_pairs(sets: list[set[int]], threshold: float) -> list[tuple[int, int, float]]:
    """All pairs with Jaccard >= threshold. Pairs whose sizes differ too much to reach it are skipped."""
    order = sorted(range(len(sets)), key=lambda i: len(sets[i]))
    out = []
    for a_pos, i in enumerate(order):
        si = sets[i]
        if not si:
            continue
        for j in order[a_pos + 1:]:
            sj = sets[j]
            if len(si) < threshold * len(sj):
                break
            inter = len(si & sj)
            jac = inter / (len(si) + len(sj) - inter)
            if jac >= threshold:
                out.append((min(i, j), max(i, j), jac))
    return sorted(out, key=lambda p: -p[2])


def number_flags(r: dict, q: dict | None) -> list[dict]:
    exc_shown, question = bare_question(r["messages"][0]["content"])
    answer = r["messages"][1]["content"]
    seen_excerpts = [e["text"] for e in (q or {}).get("excerpts", [])]
    definition = (q or {}).get("definition_kk") or ""
    have_q = number_set(question)
    have_def = number_set(definition)
    have_shown = number_set(exc_shown or "")
    have_all = set().union(*(number_set(t) for t in seen_excerpts)) if seen_excerpts else set()
    out = []
    for n, kind in numbers(answer):
        if n in have_q or n in have_def or n in have_all or n in have_shown:
            if exc_shown is not None and n not in have_shown and n not in have_q and n not in have_def:
                out.append({"number": n, "kind": kind, "where": "only in excerpt 2 (not shown to the user)"})
            continue
        out.append({"number": n, "kind": kind, "where": "nowhere the writer saw"})
    return out


def pair_key(a: str, b: str) -> tuple[str, str]:
    return tuple(sorted((stem_key(a), stem_key(b))))


def run_checks(cfg: dict, rows: list[dict], queues: dict[str, dict], leak: bool = True, bench=None) -> dict:
    flags: list[dict] = []

    def flag(rid: str, check: str, detail) -> None:
        flags.append({"id": rid, "check": check, "detail": detail})

    # schema and ids
    for rid, n in Counter(r.get("id") for r in rows).items():
        if n > 1:
            flag(rid, "schema", f"id appears {n} times")
    for r in rows:
        for issue in check_schema(r, cfg, queues.get(r.get("term_id"))):
            flag(r.get("id"), "schema", issue)

    st = load_module("d1_checks", D1 / "checks.py")
    lo, hi = cfg["limits"]["assistant_sentences"]
    for r in rows:
        exc, q = bare_question(r["messages"][0]["content"])
        a = r["messages"][1]["content"]
        for where, text in (("question", q), ("answer", a)):
            for issue in cut_issues(text):
                flag(r["id"], "cut", f"{where}: {issue}")
            for w in mixed_words(text):
                flag(r["id"], "script", f"{where}: mixed Cyrillic/Latin word «{w}»")
            ru = russian_words(text)
            if ru:
                flag(r["id"], "script", f"{where}: Russian function words {sorted(set(ru))}")
        if exc is not None and not term_phrase_in(r["term_kk"], exc):
            flag(r["id"], "excerpt", "the term's words never stand together in the shown excerpt")
        n = st.sentence_count(a)
        if not lo <= n <= hi:
            flag(r["id"], "sentences", f"answer has {n} sentences")

    # split integrity
    split_terms = defaultdict(set)
    split_concepts = defaultdict(set)
    split_names = defaultdict(set)
    concepts = concept_of(cfg)
    for r in rows:
        split_terms[r["term_id"]].add(r["split"])
        g = concepts.get(stem_key(r["term_kk"]))
        if g is not None:
            split_concepts[g].add(r["split"])
        split_names[stem_key(r["term_kk"])].add((r["split"], r["term_id"]))
    for tid, s in split_terms.items():
        if len(s) > 1:
            flag(tid, "split", "term_id in both train and dev")
    for g, s in split_concepts.items():
        if len(s) > 1:
            flag(f"same_concept[{g}]", "split", "same_concept group in both train and dev")
    for name, s in split_names.items():
        if len({x for x, _ in s}) > 1:
            flag(name, "split", f"term name (stem) in both splits under {sorted({t for _, t in s})}")
    field_split = defaultdict(Counter)
    for r in rows:
        field_split[r["field"]][r["split"]] += 1

    # duplicates
    by_q, by_a = defaultdict(list), defaultdict(list)
    for r in rows:
        by_q[bare_question(r["messages"][0]["content"])[1].strip().lower()].append(r["id"])
        by_a[r["messages"][1]["content"].strip().lower()].append(r["id"])
    for kind, table in (("question", by_q), ("answer", by_a)):
        for ids in table.values():
            if len(ids) > 1:
                for i in ids:
                    flag(i, "dup", f"exact duplicate {kind} with {[x for x in ids if x != i]}")
    sets = ngram_sets(rows)
    close = near_pairs(sets, 0.45)
    for i, j, jac in close:
        if jac >= cfg["dedup_jaccard"]:
            flag(rows[i]["id"], "dup", f"near duplicate of {rows[j]['id']} (Jaccard {jac:.3f})")
            flag(rows[j]["id"], "dup", f"near duplicate of {rows[i]['id']} (Jaccard {jac:.3f})")

    # excluded organisations
    ex = cfg.get("excluded_names") or {}
    allowed = set(ex.get("allowed_sources", []))
    for r in rows:
        exc, q = bare_question(r["messages"][0]["content"])
        parts = [("question", q, r["source_id"]), ("answer", r["messages"][1]["content"], r["source_id"])]
        if exc:
            parts.append(("excerpt", exc, source_of(r.get("excerpt_passage_id") or "")))
        for where, text, src in parts:
            for pat in ex.get("patterns", []):
                m = re.search(pat, text)
                if m:
                    flag(r["id"], "excluded", {"where": where, "name": m.group(0), "source": src,
                                               "exempt": src in allowed})
                    break

    # leak
    leak_stats = None
    if leak:
        lm = load_module("d1_leak_check", D1 / "leak_check.py")
        bench = bench if bench is not None else lm.Benchmark(cfg)
        js, docs = [], []
        for r in rows:
            res = bench.check(r)
            js.append((res["jaccard"], r["id"], res["jaccard_ref"]))
            docs.append(res["doc_share"])
            for reason in res["reasons"]:
                flag(r["id"], "leak", reason)
        js.sort(reverse=True)
        leak_stats = {"max_jaccard": js[0], "top": js[:5], "max_doc_share": max(docs),
                      "n_jaccard_ge_0.19": sum(1 for j, _, _ in js if j >= 0.19)}

    # numbers
    for r in rows:
        for nf in number_flags(r, queues.get(r["term_id"])):
            flag(r["id"], "number", nf)

    # consistency candidates
    pairs = defaultdict(list)
    for r in rows:
        if r["task_type"] == "distinguish" and r.get("term2_kk"):
            pairs[pair_key(r["term_kk"], r["term2_kk"])].append(r["id"])
    rep_pairs = {k: v for k, v in pairs.items() if len(v) > 1}
    for k, ids in sorted(rep_pairs.items()):
        for i in ids:
            flag(i, "consistency", f"pair {list(k)} appears {len(ids)} times: {ids}")
    by_term = defaultdict(list)
    for r in rows:
        by_term[r["term_id"]].append(r["id"])
    big = {t: ids for t, ids in by_term.items() if len(ids) >= 4}
    for t, ids in sorted(big.items()):
        for i in ids:
            flag(i, "consistency", f"term {t} has {len(ids)} examples")

    return {"flags": flags, "field_split": field_split, "close_pairs": close, "rep_pairs": rep_pairs,
            "big_terms": big, "leak": leak_stats, "rows": rows}


def summarize(res: dict) -> str:
    flags = res["flags"]
    by_check = Counter(f["check"] for f in flags)
    ids_by_check = defaultdict(set)
    for f in flags:
        ids_by_check[f["check"]].add(f["id"])
    lines = ["| check | flags | records |", "|---|---:|---:|"]
    for c in ["schema", "cut", "script", "sentences", "excerpt", "split", "dup", "excluded", "leak", "number", "consistency"]:
        lines.append(f"| {c} | {by_check.get(c, 0)} | {len(ids_by_check.get(c, ()))} |")
    lines.append("")
    lines.append("dev share per field: " + ", ".join(
        f"{f} {c['dev']}/{c['dev'] + c['train']} ({c['dev'] / (c['dev'] + c['train']):.1%})"
        for f, c in sorted(res["field_split"].items())))
    n = len(res["rows"])
    tr = Counter(r["field"] for r in res["rows"] if r["split"] == "train")
    ntr = sum(tr.values())
    lines.append("train share per field: " + ", ".join(f"{f} {c / ntr:.2%}" for f, c in sorted(tr.items())))
    lines.append(f"records {n}; char 6-gram pairs >= 0.45: {len(res['close_pairs'])}; "
                 f"top: {[(res['rows'][i]['id'], res['rows'][j]['id'], round(jac, 3)) for i, j, jac in res['close_pairs'][:5]]}")
    lines.append(f"repeated distinguish pairs: {len(res['rep_pairs'])} "
                 f"({sum(len(v) for v in res['rep_pairs'].values())} examples); terms with >= 4 examples: {len(res['big_terms'])}")
    nk = Counter((f["detail"]["kind"], f["detail"]["where"]) for f in flags if f["check"] == "number")
    lines.append("numbers: " + ", ".join(f"{k} / {w}: {v}" for (k, w), v in sorted(nk.items())))
    ex = Counter((f["detail"]["where"], f["detail"]["exempt"]) for f in flags if f["check"] == "excluded")
    lines.append("excluded names: " + (", ".join(f"{w} exempt={e}: {v}" for (w, e), v in sorted(ex.items())) or "none"))
    if res["leak"]:
        lines.append(f"leak: max Jaccard {res['leak']['max_jaccard']}, max 13-gram doc share {res['leak']['max_doc_share']}, "
                     f"Jaccard >= 0.19: {res['leak']['n_jaccard_ge_0.19']}")
    return "\n".join(lines)


# ---------------------------------------------------------------- reading aids


def show(r: dict, q: dict | None) -> str:
    exc, question = bare_question(r["messages"][0]["content"])
    out = [f"=== {r['id']}  [{r['task_type']}/{r.get('task_form')}, {r['field']}, {r['run']}, {r['split']}, {r['term_origin']}]",
           f"term: {r['term_kk']}" + (f"   term2: {r['term2_kk']}" if r.get("term2_kk") else "")]
    if q and q.get("definition_kk"):
        out.append(f"definition: {q['definition_kk']}")
    for i, e in enumerate((q or {}).get("excerpts", []), 1):
        mark = " [SHOWN]" if exc is not None and i == 1 else ""
        out.append(f"excerpt {i} ({e['passage_id']}){mark}: {e['text']}")
    out.append(f"Q: {question}")
    out.append(f"A: {r['messages'][1]['content']}")
    return "\n".join(out)


def reviewed_ids() -> set[str]:
    ids = set()
    for p in sorted((D1 / "review").glob("*.md")):
        ids |= set(re.findall(r"d1\.[\w.]+?\.t\d+\.[a-z_]+", p.read_text(encoding="utf-8")))
    return ids


def reading_lists(cfg: dict, rows: list[dict], flagged: set[str], n_sample: int = 150, n_terms: int = 40) -> dict:
    """Seeded lists for step 3: the stratified sample and the consistency terms."""
    seed = cfg["seed"]
    by_term = defaultdict(list)
    for r in rows:
        by_term[r["term_id"]].append(r["id"])
    # terms with 4+ examples: by term_id first; topped up to n_terms with terms that have 4+ examples
    # when their appearances as a distinguish second term are counted (stem match).
    big = sorted(t for t, ids in by_term.items() if len(ids) >= 4)
    as_term2 = defaultdict(list)
    for r in rows:
        if r.get("term2_kk"):
            as_term2[stem_key(r["term2_kk"])].append(r["id"])
    name = {r["term_id"]: r["term_kk"] for r in rows}
    extra = sorted(t for t, ids in by_term.items()
                   if t not in big and len(ids) + len(as_term2.get(stem_key(name[t]), [])) >= 4)
    seeded(seed, "audit", "terms").shuffle(extra)
    terms = big + extra[:max(0, n_terms - len(big))]
    term_groups = {t: sorted(set(by_term[t]) | set(as_term2.get(stem_key(name[t]), []))) for t in terms}

    # stratified sample: not in any review, not flagged in step 1 or 2, about n/8 per field;
    # within a field, weight pilot-01 and the excerpt tasks double.
    seen = reviewed_ids() | flagged | {i for ids in term_groups.values() for i in ids}
    pool = defaultdict(list)
    for r in rows:
        if r["id"] not in seen:
            pool[r["field"]].append(r)
    per_field = n_sample // len(cfg["fields"])
    rest = n_sample - per_field * len(cfg["fields"])
    sample = []
    for k, f in enumerate(sorted(pool)):
        rng = seeded(seed, "audit", "sample", f)
        cands = sorted(pool[f], key=lambda r: r["id"])
        weights = [(2 if r["run"] == "pilot-01" else 1) * (2 if r["task_type"] in WITH_PASSAGE else 1) for r in cands]
        take = per_field + (1 if k < rest else 0)
        chosen = []
        for _ in range(min(take, len(cands))):
            i = rng.choices(range(len(cands)), weights=weights)[0]
            chosen.append(cands.pop(i)["id"])
            weights.pop(i)
        sample += chosen
    return {"terms": term_groups, "sample": sorted(sample)}


# ---------------------------------------------------------------- main


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", nargs="?", default="check", choices=["check", "show", "sample"])
    ap.add_argument("ids", nargs="*")
    ap.add_argument("--no-leak", action="store_true")
    ap.add_argument("--screen", default=None, help="step 2 verdicts.jsonl, whose flags the sample leaves out")
    ap.add_argument("--config", default=None)
    a = ap.parse_args(argv)
    cfg = load_config(a.config)
    rows = load_final(cfg)
    queues = load_queues(cfg, cfg["build"]["runs"])
    if a.cmd == "show":
        by_id = {r["id"]: r for r in rows}
        for i in a.ids:
            print(show(by_id[i], queues.get(by_id[i]["term_id"])) if i in by_id else f"=== {i}: not in the file")
            print()
        return 0
    if a.cmd == "sample":
        flagged = {f["id"] for f in read_jsonl(FLAGS) if f["check"] != "consistency"} if FLAGS.exists() else set()
        if a.screen:
            flagged |= {v["id"] for v in read_jsonl(Path(a.screen)) if v.get("verdict") != "ok"}
        lists = reading_lists(cfg, rows, flagged)
        READING.write_text(json.dumps(lists, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print(f"{len(lists['terms'])} terms ({sum(len(v) for v in lists['terms'].values())} examples), "
              f"{len(lists['sample'])} sample examples -> {READING}")
        return 0
    res = run_checks(cfg, rows, queues, leak=not a.no_leak)
    with FLAGS.open("w", encoding="utf-8") as f:
        for fl in res["flags"]:
            f.write(json.dumps(fl, ensure_ascii=False) + "\n")
    print(summarize(res))
    print(f"-> {FLAGS}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
