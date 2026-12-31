"""Shared imports, paths and file helpers for v2_steps_graph.

Track A's `llm.py`, `schemas.py`, `prompts.py` and `tools/terms.py` are imported from
benchmark/track_a/ via sys.path (appended, never edited or copied) — the same pattern as
dataset1/common.py. `dataset2` goes on sys.path because `generate_v2.py` imports its sibling
modules by bare name. `style.py` and `leak_check.py` are loaded under private module names so they
cannot collide with another package's modules.
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import random
import sys
import threading
import unicodedata
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
DATASET2 = HERE.parent
DATASETS = DATASET2.parent
REPO = DATASETS.parent
BENCH = REPO / "benchmark"
TRACK_A = BENCH / "track_a"

# Put dataset2 and benchmark/track_a ahead of the package's own directory on sys.path. Without this,
# running `python dataset2/v2_steps_graph/run.py` puts v2_steps_graph/ at sys.path[0] and Track A's
# `import schemas` inside llm.py resolves to v2_steps_graph/schemas.py (relative-import crash).
for p in (DATASET2, TRACK_A):
    sp = str(p)
    if sp in sys.path:
        sys.path.remove(sp)
    sys.path.insert(0, sp)

# Never send prompt text to LangSmith tracing unless the owner explicitly opts in.
if "LANGSMITH_TRACING" not in os.environ and "LANGCHAIN_TRACING_V2" not in os.environ:
    os.environ["LANGSMITH_TRACING"] = "false"

import llm as ta_llm  # noqa: E402  (benchmark/track_a/llm.py)
import schemas as ta_schemas  # noqa: E402,F401  (benchmark/track_a/schemas.py)
from prompts import fill, load_prompt  # noqa: E402,F401  (benchmark/track_a/prompts.py)
from tools.terms import prompt_section, terms_block  # noqa: E402,F401  (benchmark/track_a/tools/terms.py)

import generate as v1  # noqa: E402  (dataset2/generate.py)
import generate_v2 as v2gen  # noqa: E402  (dataset2/generate.py + calculator)
from calculator import calculate, show  # noqa: E402,F401
from solvers import CONSTANTS, SOLVERS  # noqa: E402,F401

LOAD_LOCK = threading.Lock()
LOADED: dict[str, object] = {}


def load_module(name: str, path: Path):
    with LOAD_LOCK:
        if name in LOADED:
            return LOADED[name]
        spec = importlib.util.spec_from_file_location(name, path)
        mod = importlib.util.module_from_spec(spec)
        sys.modules[name] = mod
        spec.loader.exec_module(mod)
        LOADED[name] = mod
        return mod


def d2_style():
    return load_module("v2g_d2_style", DATASET2 / "style.py")


def d2_leak():
    return load_module("v2g_d2_leak", DATASET2 / "leak_check.py")


def load_config(path: str | Path | None = None) -> dict:
    cfg = yaml.safe_load(Path(path or HERE / "config.yaml").read_text(encoding="utf-8"))
    return with_critic_b_choice(cfg, cfg.get("critic_b_default", "mistral"))


def with_critic_b_choice(cfg: dict, choice: str | None) -> dict:
    """Return a copy of cfg with models.critic_b replaced from critic_b_options when choice is set."""
    if not choice:
        return cfg
    options = cfg.get("critic_b_options") or {}
    if choice not in options:
        raise ValueError(f"unknown critic B choice {choice!r}; expected one of {sorted(options)}")
    out = {**cfg, "models": {**cfg["models"], "critic_b": options[choice]}}
    return out


def dpath(cfg: dict, key: str) -> Path:
    p = Path(cfg["paths"][key])
    return p if p.is_absolute() else (DATASETS / p).resolve()


def run_dir(cfg: dict, run: str, create: bool = True) -> Path:
    d = dpath(cfg, "runs") / run
    if create:
        d.mkdir(parents=True, exist_ok=True)
    return d


def load_env() -> None:
    try:
        from dotenv import load_dotenv
    except ImportError:
        return
    load_dotenv(REPO / ".env")
    load_dotenv(DATASETS / ".env")
    load_dotenv(BENCH / ".env")


def git_commit() -> str:
    import subprocess

    try:
        out = subprocess.run(["git", "rev-parse", "HEAD"], cwd=REPO, capture_output=True, text=True, check=True)
        dirty = subprocess.run(["git", "status", "--porcelain"], cwd=REPO, capture_output=True, text=True).stdout
        return out.stdout.strip() + ("-dirty" if dirty.strip() else "")
    except Exception:
        return "unknown"


def read_jsonl(path: str | Path) -> list[dict]:
    path = Path(path)
    if not path.exists():
        return []
    with open(path, encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]


def write_jsonl(path: str | Path, rows: list[dict]) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")


def seeded(seed: int, *parts: object) -> random.Random:
    return random.Random(":".join([str(seed), *map(str, parts)]))


def short_hash(text: str, n: int = 12) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:n]


def nfc(text: str) -> str:
    return unicodedata.normalize("NFC", text)


def prompt_parts(cfg: dict, name: str) -> dict[str, str]:
    return load_prompt(str(dpath(cfg, "prompts")), cfg["prompts"][name])
