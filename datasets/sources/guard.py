"""Keep benchmark documents out of the training pool.

Checks datasets/sources/sources.yaml against the frozen benchmark before anything is downloaded:

1. No training id may reuse a benchmark source id.
2. No training URL may be the URL of a document in benchmark/sources/benchmark_blocklist.yaml.
3. No document from the four Track B companies (Otbasy Bank, Halyk Bank, KazTransOil, ENPF),
   in any year or language, and nothing from their KASE ticker folders or their own websites.
4. No other issue of a benchmark document series (KASE annual reports and quarterly results,
   NBK Monetary Policy Reports), because they repeat the benchmark's wording.

No network and no LLM calls.
"""

from __future__ import annotations

import re
from pathlib import Path
from urllib.parse import unquote

import yaml

REPO = Path(__file__).resolve().parents[2]
BENCHMARK_SOURCES = REPO / "benchmark/sources/sources.yaml"
BENCHMARK_BLOCKLIST = REPO / "benchmark/sources/benchmark_blocklist.yaml"

# Track B companies: every year and every language is excluded (datasets/PLAN.md).
EXCLUDED_ISSUERS = {
    "otbasy": [r"hcsbk\.kz", r"otbasy", r"/emitters/HCSB/"],
    "halyk": [r"halykbank\.kz", r"halyk", r"/emitters/HSBK/"],
    "kaztransoil": [r"kaztransoil", r"/emitters/KZTO/"],
    "enpf": [r"enpf\.kz", r"\benpf\b"],
}
# Other issues of benchmark document series.
EXCLUDED_SERIES = {
    "kase_annual_report": [r"kase\.kz/files/reports/Annual_report_"],
    "kase_quarterly_results": [r"KASE_itogi", r"_KASE_kaz", r"kase\.kz/files/presentations/"],
    "nbk_monetary_policy_report": [r"obzor-inflyacii", r"monetary[-_ ]policy[-_ ]report", r"ДКП", r"\bmpr\b"],
}


def _load(path: Path) -> dict:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def _urls(entry: dict) -> list[str]:
    out = []
    for spec in (entry.get("files") or {}).values():
        out.append(spec if isinstance(spec, str) else spec.get("url", ""))
    return out


def _norm(url: str) -> str:
    u = unquote(url).strip().lower()
    u = re.sub(r"^https?://(www\.|old\.|new\.)?", "", u)
    return u.rstrip("/")


def check(training: list[dict], bench_sources: list[dict], blocklist_ids: set[str]) -> list[str]:
    """Return one message per problem. An empty list means the training list is clean."""
    problems: list[str] = []
    bench_ids = {s["id"] for s in bench_sources}
    blocked_urls = {_norm(u): s["id"] for s in bench_sources if s["id"] in blocklist_ids for u in _urls(s)}
    for e in training:
        sid = e.get("id", "?")
        if sid in bench_ids:
            problems.append(f"{sid}: id is already a benchmark source id")
        text = " ".join([sid, str(e.get("publisher", "")), *_urls(e)])
        for u in _urls(e):
            if _norm(u) in blocked_urls:
                problems.append(f"{sid}: URL is the blocklisted benchmark document {blocked_urls[_norm(u)]}")
        for name, pats in {**EXCLUDED_ISSUERS, **EXCLUDED_SERIES}.items():
            for pat in pats:
                if re.search(pat, unquote(text), flags=re.IGNORECASE):
                    problems.append(f"{sid}: matches excluded issuer or series '{name}' ({pat})")
                    break
    return problems


def check_files(training_yaml: Path) -> list[str]:
    training = _load(training_yaml)["sources"]
    bench = _load(BENCHMARK_SOURCES)["sources"]
    blocklist_ids = {d["source_id"] for d in _load(BENCHMARK_BLOCKLIST)["documents"]}
    return check(training, bench, blocklist_ids)


if __name__ == "__main__":
    import sys

    found = check_files(Path(__file__).resolve().parent / "sources.yaml")
    for p in found:
        print("BLOCKED", p)
    print("guard: clean" if not found else f"guard: {len(found)} problem(s)")
    sys.exit(1 if found else 0)
