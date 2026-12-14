"""Every document behind a frozen Track A item must be in sources.yaml and the training blocklist."""

import json
from pathlib import Path

import yaml

BENCHMARK = Path(__file__).resolve().parents[2]
ITEMS = [
    json.loads(line)
    for line in (BENCHMARK / "track_a/final/items.jsonl").read_text(encoding="utf-8").splitlines()
    if line.strip()
]
SOURCES = {s["id"] for s in yaml.safe_load((BENCHMARK / "sources/sources.yaml").read_text(encoding="utf-8"))["sources"]}
BLOCKLIST = {
    d["source_id"]
    for d in yaml.safe_load((BENCHMARK / "sources/benchmark_blocklist.yaml").read_text(encoding="utf-8"))["documents"]
}


def test_item_ids_match_their_source():
    for it in ITEMS:
        assert it["id"].startswith(f"A.{it['source']['source_id']}."), it["id"]


def test_every_final_source_is_known_and_blocklisted():
    used = {it["source"]["source_id"] for it in ITEMS}
    assert used <= SOURCES, sorted(used - SOURCES)
    assert used <= BLOCKLIST, f"add to sources/benchmark_blocklist.yaml: {sorted(used - BLOCKLIST)}"
