"""Download the training-pool documents listed in datasets/sources/sources.yaml.

Reuses benchmark/sources/download.py (same options, same manifest format, same language
check) and runs guard.py first, so nothing from the benchmark is fetched.

Usage (from datasets/):
    uv run python sources/download.py                  # fetch missing files
    uv run python sources/download.py --only law_banks_2026
    uv run python sources/download.py --include-unverified
    uv run python sources/download.py --recheck        # no network: re-check files on disk

Files go to datasets/sources/raw/<id>/<lang>.<ext> (gitignored) and are described in
datasets/sources/manifest.json. No LLM calls and no web search.
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
BENCH_DOWNLOAD = HERE.parents[1] / "benchmark/sources/download.py"

sys.path.insert(0, str(HERE))
import guard  # noqa: E402


def _load_benchmark_downloader():
    spec = importlib.util.spec_from_file_location("benchmark_download", BENCH_DOWNLOAD)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod  # dataclasses look the module up while it loads
    spec.loader.exec_module(mod)
    return mod


def main(argv: list[str] | None = None) -> int:
    problems = guard.check_files(HERE / "sources.yaml")
    if problems:
        print("Refusing to download: sources.yaml lists benchmark material.")
        for p in problems:
            print("  BLOCKED", p)
        return 1
    dl = _load_benchmark_downloader()
    dl.configure(HERE, "datasets/sources/download.py")
    return dl.main(argv)


if __name__ == "__main__":
    sys.exit(main())
