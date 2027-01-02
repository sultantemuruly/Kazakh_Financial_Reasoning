# AGENTS.md

Guidance for AI coding assistants working in this repository. Human readers should start with [README.md](README.md).

## Project

Research project on adapting LLMs for financial reasoning in **Kazakh**.

1. **Benchmark** (frozen before any training): Kazakh-only questions in two tracks.
   - **Track A**, term-dependent understanding, grounded in real Kazakh financial sources.
   - **Track B**, single- and multi-step calculation (ROE, loan payments, NPV, VAT, depreciation, ...). Questions come from templates and **code computes every answer**.
2. **Fine-tuning**: LoRA adapters compared against the base model: A0 base, A1 terminology, A2 terminology + reasoning, A3 reasoning only.
3. **Evaluation**: accuracy per track with confidence intervals, plus a general Kazakh knowledge check.

## Layout

| Path | Contents |
|---|---|
| `benchmark/` | uv project for building the benchmark |
| `benchmark/sources/` | `sources.yaml` (document list), `download.py`, `manifest.json`. See its README. |
| `benchmark/extract/` | `extract.py`: raw files to passages, tables and kk-to-en alignment. See its README. |
| `benchmark/track_a/` | Track A MCQ pipeline (LangGraph + OpenRouter via the `openai` SDK). See its README and DESIGN.md. `runs/` is gitignored. |
| `docs/kazakh_style_guide.md` | Terminology, grammar, precision and QA rules for all Kazakh text |
| `docs/prompts/` | Generation, critique and revision prompts (published with the dataset) |
| `docs/archive/` | Finished audit reports, research notes and the dataset1 batch reviews in `dataset1_reviews/` (read-only; benchmark audit summary in `benchmark/AUDITS.md`) |
| `datasets/` | Training data for the adapters. `PLAN.md` records the agreed approach (dataset1 terminology, dataset2 worked reasoning, separation from the benchmark). **`IMPROVEMENT_PLAN.md` has the results of the first fine-tuning and the next steps (v2): read it before working on the datasets or training.** |
| `datasets/sources/` | Training-pool `sources.yaml`, `guard.py` (blocks benchmark material) and `download.py` (reuses the benchmark downloader). See its README and RESEARCH.md. |
| `datasets/extract/`, `datasets/overlap/`, `datasets/quality/` | Training-pool extraction (reuses the benchmark extractor), the n-gram overlap check against all benchmark items and blocklisted documents, and the quality filter (short or fragment passages). See `datasets/README.md`. |
| `datasets/dataset1/` | dataset1 (terminology instruction data): `terms.py`, `mine_terms.py`, `term_queue.py`, `generate.py`, `checks.py`, `leak_check.py`, `rejudge.py` (re-judge a run with a later critic), `build.py` (final build), `config.yaml`. `DESIGN.md` records the agreed approach; `docs/archive/dataset1_reviews/<run>.md` the review of each batch; `report.md` the final build. Runs go to `runs/` (gitignored). |
| `datasets/dataset2/` | dataset2 (worked reasoning from code-built templates): `templates_kk.yaml`, `solvers.py`, `generate.py`, `style.py`, `leak_check.py`. `DESIGN.md` holds the design and build status. `v2_steps_graph/` is the LangGraph step-template pipeline for remaining v2 templates (never modifies existing entries; merge is review-gated). |
| `training/` | `train_t4.ipynb`: LoRA fine-tuning on a Colab T4 in resumable blocks. `check_train_t4.py`: CPU checks (`uv run training/check_train_t4.py`). `train_v2_pilot_t4.ipynb`: 64-step dataset2-v2-only pilot with masked calculator results and dev solving with the calculator (`check_train_v2_pilot_t4.py`: `uv run training/check_train_v2_pilot_t4.py`). |
| `eval/` | `eval_t4.ipynb`: raw against fine-tuned model on the benchmark, resumable. `check_eval_t4.py`: CPU checks (`uv run eval/check_eval_t4.py`). Prompts: `docs/prompts/evaluation.md`. |
| `experiments/` | Small tests that guide the next data version. `calculator/`: does a calculator help Qwen (test 1 ran locally with MLX; test 2 is `test2_t4.ipynb` for Colab, CPU checks in `check_test2_t4.py`). Plan: `datasets/IMPROVEMENT_PLAN.md`. |

Each top-level folder is an independent uv project (`uv init --bare`, not a workspace). Run commands from that folder.

## Commands

From `benchmark/`:

```bash
uv sync
uv run python sources/download.py   # fetch sources into sources/raw/
uv run python extract/extract.py    # extract + align + write extract/out/report.md
uv run pytest                       # tests
```

From `datasets/`:

```bash
uv sync
uv run python sources/guard.py      # check sources.yaml against the benchmark (no network)
uv run python sources/download.py   # guard, then fetch into sources/raw/
uv run python extract/extract.py    # passages + tables (reuses benchmark/extract/extract.py)
uv run python overlap/overlap.py    # drop passages that repeat benchmark items or documents
uv run python quality/quality.py    # drop short passages and broken bullet lists
uv run python dataset2/generate.py  # dataset2: render templates to dataset2/out/ (gitignored)
uv run python dataset2/leak_check.py  # dataset2 vs Track B; writes dataset2/report.md
uv run python dataset1/terms.py     # dataset1: legal definitions -> dataset1/out/ (gitignored)
uv run python dataset1/mine_terms.py --run mine-01 --dry-run    # paid runs need --max-spend
uv run python dataset1/term_queue.py --run pilot-01 --terms 50  # coverage table, no LLM
uv run python dataset1/generate.py --run pilot-01 --dry-run     # paid runs need --max-spend
uv run python dataset1/leak_check.py --run pilot-01 --calibrate
uv run python dataset1/rejudge.py --run pilot-01 --prompt critic_v2 --dry-run  # re-judge a run's clean examples (paid runs need --max-spend)
uv run python dataset1/build.py      # dataset1 final build: merge runs, split, out/ (gitignored) + report.md
uv run pytest                       # tests
```

## Where things run

- **All model work runs on a Google Colab GPU, never on the owner's Mac**: training, answering questions with a model, and small tests too. This includes MLX. The only exception is when the owner asks for a local run in the current conversation.
- **Do not download model weights to the Mac.** Tokenizers and config files (a few MB) are fine for the CPU checks.
- Agents write the notebooks. The owner connects the Colab kernel and runs them.
- Keep checkpoints, adapters and saved answers on the owner's Google Drive, not on the Mac.
- The Mac is for light CPU work: editing, building data from templates, tests and the `check_*.py` scripts.
- Before starting anything long, say where it will run and how long it should take.

## Rules

- **Keep `AGENTS.md` and `CLAUDE.md` in sync.** Both files carry the same repository guidance and must stay identical except for their title (`# AGENTS.md` vs `# CLAUDE.md`). Whenever you edit one, apply the same change to the other in the same commit, **unless** the owner explicitly states otherwise or the text is explicitly marked as applying to only one of the two files.
- **Kazakh only.** Benchmark items and training data are in Kazakh. English sources are reference only, for checking facts and terms. Never translate English or Russian text into items.
- **Follow [docs/kazakh_style_guide.md](docs/kazakh_style_guide.md)** for any Kazakh text: terms, suffixes after placeholders, rounding wording, question endings. Check every new item or template against its QA checklist (§8). Accept, revise or reject Track A items only by the rules in §8's Track A critic block, whether you are a critic model, a coding agent or a reviewer.
- **Code computes all Track B answers.** Never write a numeric answer by hand or take it from an LLM.
- **Never commit raw or extracted data.** `sources/raw/`, `extract/out/` (except `report.md`), `passages.jsonl` and `tables.jsonl` are gitignored because many sources allow only short quotes. They are rebuilt from `sources.yaml` and the scripts.
- **Save every prompt used to generate or judge data under `docs/prompts/`**, so the pipeline can be reproduced and disclosed.
- **Keep benchmark sources out of the training corpus** (document-level split and n-gram overlap check). Do not change the benchmark after it is frozen.
- Use current Kazakhstan figures: amounts in tenge, VAT 16% from 2026 (new Tax Code), rates near the current NBK base rate.
- Run the tests before committing. Add tests for new parsing or answer-computing code.
- Keep scripts deterministic (fixed seeds) and free of network or LLM calls unless that is their stated purpose.
