"""Everything a Track A run shares: config, run directory, passages, alignment, style guide,
prompts and the LLM client. Built once per process and passed to the graph nodes."""

from __future__ import annotations

import hashlib
import json
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from llm import BaseClient, CallLog, MockClient, OpenRouterClient
from prompts import load_prompt
from tools.alignment import en_by_section, load_alignment
from tools.passages import PassageIndex, load_passages

TRACK_A = Path(__file__).resolve().parent
BENCH = TRACK_A.parent
REPO = BENCH.parent


def load_config(path: str | Path | None = None) -> dict:
    return yaml.safe_load(Path(path or TRACK_A / "config.yaml").read_text(encoding="utf-8"))


def bench_path(cfg: dict, key: str) -> Path:
    p = Path(cfg["paths"][key])
    return p if p.is_absolute() else BENCH / p


def run_dir(cfg: dict, run_id: str) -> Path:
    d = bench_path(cfg, "runs") / run_id
    d.mkdir(parents=True, exist_ok=True)
    return d


def git_commit() -> str:
    try:
        out = subprocess.run(["git", "rev-parse", "HEAD"], cwd=REPO, capture_output=True, text=True, check=True)
        dirty = subprocess.run(["git", "status", "--porcelain"], cwd=REPO, capture_output=True, text=True).stdout
        return out.stdout.strip() + ("-dirty" if dirty.strip() else "")
    except Exception:
        return "unknown"


def load_env() -> None:
    try:
        from dotenv import load_dotenv

        load_dotenv(REPO / ".env")
        load_dotenv(BENCH / ".env")
    except ImportError:
        pass


def concept_seed(base: int, concept_id: str) -> int:
    return (base + int(hashlib.sha256(concept_id.encode()).hexdigest()[:8], 16)) % (2**31)


def load_sources(cfg: dict) -> dict[str, dict]:
    data = yaml.safe_load(bench_path(cfg, "sources").read_text(encoding="utf-8"))
    return {s["id"]: s for s in data["sources"]}


def source_url(sources: dict, source_id: str, lang: str = "kk") -> str | None:
    f = (sources.get(source_id) or {}).get("files", {}).get(lang)
    return f.get("url") if isinstance(f, dict) else f


@dataclass
class Runtime:
    cfg: dict
    run_id: str
    run_dir: Path
    client: BaseClient
    index: PassageIndex
    alignment: dict
    en_sections: dict
    sources: dict
    commit: str
    style_guide: str
    prompts_dir: str
    extras: dict = field(default_factory=dict)

    def prompt(self, name: str) -> dict[str, str]:
        return load_prompt(self.prompts_dir, self.cfg["prompts"][name])

    def prompt_version(self, name: str) -> str:
        return self.cfg["prompts"][name]

    def write_jsonl(self, name: str, rec: dict, key: str | None = None) -> bool:
        """Append a record; with `key`, skip it if a record with the same key value exists
        (so a resumed node can't write twice). Returns True if written."""
        path = self.run_dir / name
        if key and path.exists():
            with open(path, encoding="utf-8") as f:
                if any(json.loads(line).get(key) == _get(rec, key) for line in f if line.strip()):
                    return False
        with open(path, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        return True

    def read_jsonl(self, name: str) -> list[dict]:
        path = self.run_dir / name
        if not path.exists():
            return []
        with open(path, encoding="utf-8") as f:
            return [json.loads(line) for line in f if line.strip()]


def _get(rec: dict, key: str):
    v = rec
    for k in key.split("."):
        v = v.get(k) if isinstance(v, dict) else None
    return v


def build_runtime(
    cfg: dict,
    run_id: str,
    *,
    mock_script=None,
    client: BaseClient | None = None,
    passages_path: str | Path | None = None,
    hard_stop: float | None = None,
) -> Runtime:
    rd = run_dir(cfg, run_id)
    log = CallLog(rd / "llm_calls.jsonl")
    if client is None:
        if mock_script is not None:
            client = MockClient(cfg["models"], log, run_id, mock_script)
            client.hard_stop = hard_stop
        else:
            load_env()
            client = OpenRouterClient(cfg["models"], log, run_id, hard_stop=hard_stop,
                                      timeout_s=cfg.get("request_timeout_s", 240))
    rows = load_passages(passages_path or bench_path(cfg, "passages"))
    align_path = bench_path(cfg, "alignment")
    return Runtime(
        cfg=cfg,
        run_id=run_id,
        run_dir=rd,
        client=client,
        index=PassageIndex(rows, cfg["source_pool"]),
        alignment=load_alignment(align_path) if align_path.exists() else {},
        en_sections=en_by_section(rows),
        sources=load_sources(cfg),
        commit=git_commit(),
        style_guide=str(bench_path(cfg, "style_guide")),
        prompts_dir=str(bench_path(cfg, "prompts")),
    )
