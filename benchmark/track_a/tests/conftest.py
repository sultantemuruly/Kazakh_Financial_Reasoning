import copy
import json
import sys
from pathlib import Path

import pytest

TRACK_A = Path(__file__).resolve().parents[1]
# track_a modules import each other flat (as when run with `python track_a/run.py`).
sys.path.insert(0, str(TRACK_A))

from runtime import BENCH, build_runtime, load_config  # noqa: E402

from ta_helpers import S, concept, make_passages, para  # noqa: E402,F401


@pytest.fixture
def passages_file(tmp_path):
    p = tmp_path / "passages.jsonl"
    p.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in make_passages()), encoding="utf-8")
    return p


@pytest.fixture
def alignment_file(tmp_path):
    p = tmp_path / "alignment.jsonl"
    rows = [
        {"kk_section_id": "halyk_ar_2023.kk.s0001", "en_section_id": "halyk_ar_2023.en.s0001", "method": "heading_match", "confidence": 0.95},
        {"kk_section_id": "halyk_ar_2023.kk.s0002", "en_section_id": "halyk_ar_2023.en.s0001", "method": "page_range", "confidence": 0.3},
    ]
    p.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    return p


@pytest.fixture
def cfg(tmp_path, passages_file, alignment_file):
    c = copy.deepcopy(load_config())
    c["paths"] = {
        "passages": str(passages_file),
        "alignment": str(alignment_file),
        "sources": str(BENCH / "sources/sources.yaml"),
        "style_guide": str(BENCH / "../docs/kazakh_style_guide.md"),
        "prompts": str(BENCH / "../docs/prompts/track_a"),
        "blocklist": str(tmp_path / "blocklist.yaml"),
        "runs": str(tmp_path / "runs"),
    }
    # The real config excludes pilot runs that live only in the gitignored runs/ folder.
    c["mining"]["exclude_runs"] = []
    return c


@pytest.fixture
def style_guide():
    return str(BENCH / "../docs/kazakh_style_guide.md")


@pytest.fixture
def make_rt(cfg):
    def _make(script, run_id="t"):
        return build_runtime(cfg, run_id, mock_script=script)

    return _make
