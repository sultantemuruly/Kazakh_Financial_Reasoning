# Track A: MCQ generation pipeline

Builds Kazakh multiple-choice questions on financial terms, grounded in real Kazakh passages. Design: [DESIGN.md](DESIGN.md). Model choice: [MODEL_RESEARCH.md](../../docs/archive/MODEL_RESEARCH.md). Prompts: [docs/prompts/track_a/](../../docs/prompts/track_a/).

All models are called through OpenRouter with the official `openai` SDK. LangGraph runs the item graph. The key comes from `OPENROUTER_API_KEY` in the repo's `.env`.

## Run

From `benchmark/`:

```bash
uv run pytest track_a                                               # tests, no network
uv run python track_a/mine.py --run pilot-01 --per-topic 5 --concepts 20   # Stage 1: concept queue
uv run python track_a/mine.py --run full-01                                # skips concepts of mining.exclude_runs (pilot-03 to 05)
uv run python track_a/run.py  --run pilot-01 --limit 20 --max-spend 3      # Stage 2: item graph
uv run python track_a/run.py  --run pilot-01 --reference-critic            # Claude Sonnet 5.5 reviews accepted items
uv run python track_a/postprocess.py --run pilot-01                        # dedup, letters, review sheet, blocklist
uv run python track_a/pilot_checks.py --run pilot-01 --flawed <file>       # DESIGN §7, after the review
uv run python track_a/label_pack.py --run pilot-01                        # blind-labelling pack: items, passages, §8 rules, §2 terms
```

- `--mock` (mine, run, pilot_checks) uses a scripted fake LLM: no network, no key.
- `--dry-run` (mine, run) prints the planned calls and an estimate from config prices.
- `run.py` skips saved concepts and resumes interrupted ones (`runs/<run>/checkpoints.sqlite`, `thread_id` = concept id). Before each concept, it adds up `usage.cost` from `llm_calls.jsonl` and stops cleanly if the next concept would pass `--max-spend`. It also stops if one concept costs more than 5× the running average, or if a writer response is not served on the Flex tier.
- A repeated request is replayed from `llm_calls.jsonl` and is not paid again.

## Files

| Path | What |
|---|---|
| `config.yaml` | models and OpenRouter options, prompt versions, source pool, filters, caps, seed |
| `schemas.py` | Pydantic models (DESIGN §5) and the strict JSON schemas sent to the models |
| `llm.py` | OpenRouter client, call log, replay cache, cost, Flex check, mock client |
| `tools/` | passages and BM25, style-guide terms and stemming, English alignment, coverage, checks, shuffle |
| `nodes/`, `graph.py` | the LangGraph item graph (DESIGN §1, §4) |
| `mine.py`, `run.py`, `postprocess.py`, `pilot_checks.py`, `report.py` | the CLIs |
| `mock.py` | scripted fake outputs for `--mock` and the tests |
| `final/` | curated pilot-03 to pilot-05 items (`items.jsonl`) and `CURATION.md` |
| `runs/<run>/` | gitignored: queue, call log, attempts, candidates, gave_up, review sheet, report |

`runs/` contains passage text, so it is never committed.
