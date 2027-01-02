"""Shared runtime for one v2_steps_graph run."""

from __future__ import annotations

import hashlib
import json
import threading
from dataclasses import dataclass, field
from pathlib import Path

from .common import d2_leak, dpath, git_commit, load_config, load_env, read_jsonl, run_dir, ta_llm, v1
from prompts import fill, load_prompt



def concept_seed(base: int, template_id: str) -> int:
    return (base + int(hashlib.sha256(template_id.encode()).hexdigest()[:8], 16)) % (2**31)


@dataclass
class Runtime:
    cfg: dict
    run_id: str
    run_dir: Path
    client: ta_llm.BaseClient
    commit: str
    templates: dict[str, dict]
    existing_v2_ids: set[str]
    style_guide: str
    prompts_dir: str
    leak_index: object | None = None
    _rows_cache: dict[str, list[dict]] = field(default_factory=dict)
    _leak_built: bool = False
    _write_lock: threading.Lock = field(default_factory=threading.Lock)

    @property
    def is_mock(self) -> bool:
        return isinstance(self.client, ta_llm.MockClient)

    def prompt(self, name: str) -> dict[str, str]:
        return load_prompt(self.prompts_dir, self.cfg["prompts"][name])

    def prompt_version(self, name: str) -> str:
        return self.cfg["prompts"][name]

    def rows_for(self, tid: str) -> list[dict]:
        if tid not in self._rows_cache:
            self._rows_cache[tid] = v1.generate_template(self.templates[tid])
        return self._rows_cache[tid]

    def get_leak_index(self):
        if not self.cfg.get("leak_check", {}).get("against_track_b", True):
            return None
        if not self._leak_built:
            self.leak_index = d2_leak().TrackBIndex(d2_leak().track_b_docs())
            self._leak_built = True
        return self.leak_index

    def write_jsonl(self, name: str, rec: dict, key: str | None = None) -> bool:
        with self._write_lock:
            if key and self.has_key(name, rec, key):
                return False
            path = self.run_dir / name
            path.parent.mkdir(parents=True, exist_ok=True)
            with open(path, "a", encoding="utf-8") as fh:
                fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
            return True

    def has_key(self, name: str, rec: dict, key: str) -> bool:
        def get(d):
            cur = d
            for part in key.split("."):
                cur = cur.get(part) if isinstance(cur, dict) else None
            return cur

        target = get(rec)
        for row in read_jsonl(self.run_dir / name):
            if get(row) == target:
                return True
        return False

    def read_jsonl(self, name: str) -> list[dict]:
        return read_jsonl(self.run_dir / name)


def build_runtime(
    cfg: dict | None = None,
    run_id: str = "dev",
    *,
    mock_script=None,
    client=None,
    hard_stop: float | None = None,
    run_dir_path: str | Path | None = None,
    leak_index=None,
    v2_path=None,
) -> Runtime:
    from .specs import existing_v2_ids, load_v1_templates

    cfg = cfg or load_config()
    rd = Path(run_dir_path) if run_dir_path else run_dir(cfg, run_id)
    rd.mkdir(parents=True, exist_ok=True)
    log = ta_llm.CallLog(rd / "llm_calls.jsonl")
    if client is None:
        if mock_script is not None:
            client = ta_llm.MockClient(cfg["models"], log, run_id, mock_script)
            client.hard_stop = hard_stop
        else:
            load_env()
            client = ta_llm.OpenRouterClient(
                cfg["models"], log, run_id, hard_stop=hard_stop, timeout_s=cfg.get("request_timeout_s", 240)
            )
    return Runtime(
        cfg=cfg,
        run_id=run_id,
        run_dir=rd,
        client=client,
        commit=git_commit(),
        templates={t["id"]: t for t in load_v1_templates()},
        existing_v2_ids=set(existing_v2_ids(v2_path)),
        style_guide=str(dpath(cfg, "style_guide")),
        prompts_dir=str(dpath(cfg, "prompts")),
        leak_index=leak_index,
        _leak_built=leak_index is not None,
    )
