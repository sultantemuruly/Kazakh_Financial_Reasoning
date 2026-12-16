"""Extract running text and tables from the training-pool sources.

Reuses benchmark/extract/extract.py (the same PDF, HTML and adilet-JSON readers, cleaning,
passage chunking and report) and points it at this folder:

  reads   datasets/sources/sources.yaml, manifest.json, raw/<id>/kk.<ext>
  writes  datasets/extract/out/<id>/kk.md, out/<id>/kk.tables/*.csv, out/documents.json,
          out/report.md, passages.jsonl, tables.jsonl

Usage (from datasets/):
    uv run python extract/extract.py                       # extract + report
    uv run python extract/extract.py extract --only law_banks_2026
    uv run python extract/extract.py report

The pool is Kazakh only, so the benchmark's kk-to-en alignment step is not run.
No network, no LLM calls; deterministic.
"""

from __future__ import annotations

import argparse
import importlib.util
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCES = HERE.parent / "sources"
BENCH_EXTRACT = HERE.parents[1] / "benchmark/extract/extract.py"

# Loaded at import time (not in main) so worker processes started with "spawn" (macOS)
# can unpickle functions from this module. Workers get their paths from each job.
_spec = importlib.util.spec_from_file_location("benchmark_extract", BENCH_EXTRACT)
bx = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = bx
_spec.loader.exec_module(bx)


def configure() -> None:
    bx.configure(HERE, SOURCES, "datasets/extract/extract.py")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("step", nargs="?", default="all", choices=["all", "extract", "report"])
    ap.add_argument("--only", nargs="+", metavar="ID", help="re-extract only these source ids (others are kept)")
    ap.add_argument("--jobs", type=int, default=min(4, os.cpu_count() or 1), help="parallel workers (default 4)")
    args = ap.parse_args(argv)
    configure()
    if args.step in ("all", "extract"):
        bx.step_extract(set(args.only) if args.only else None, args.jobs)
    if args.step in ("all", "report"):
        print()
        print(bx.step_report())
    return 0


if __name__ == "__main__":
    sys.exit(main())
