# Prompt: build dataset1 and run its pilot (terminology training data)

**What this file is.** The instruction given to a coding agent (Claude Code) to build the dataset1 pipeline and run its pilot batch. dataset1 is the terminology instruction data for adapters A1 and A2: Kazakh tasks about financial terms, written by an LLM from passages of the clean training pool, checked by code and a lenient critic model, and reviewed batch by batch. It is published with the data so readers can see how dataset1 was made.

**Version:** v1, 2026-12-18. If the prompt changes, add a new version below this one and keep the old text.

---

## Prompt (v1)

Build the dataset1 pipeline in `datasets/dataset1/` following `datasets/dataset1/DESIGN.md`, then run the **pilot batch only** (`pilot-01`, 50 terms) and stop for review. Work on the branch `claude/project-thread-p0pluz` (PR 6) and add commits there. Do not open a pull request. Do not change anything under `benchmark/`, which is frozen.

### Read first

1. `CLAUDE.md`, `datasets/PLAN.md` and **`datasets/dataset1/DESIGN.md`**, which is the specification (fields, task types and shares, checks, leak check, record format). Where this prompt and DESIGN.md differ, DESIGN.md wins.
2. `docs/kazakh_style_guide.md`, the authority for all Kazakh text: §2 terms, §3.1 Kazakh letters only, §3.4 to §3.5 sentence construction and natural wording, §8 QA checklist. The §8 "Track A critic prompt block" is for benchmark items; dataset1's critic is lighter (see below), but its notes on invented abbreviations (TERM_WRONG) and source-passage typos apply.
3. How Track A was built, to reuse its patterns: `benchmark/track_a/config.yaml`, `llm.py`, `schemas.py`, `mine.py`, `run.py` (spend caps, call log, replay cache, run folders, `exclude_runs`). **Import `llm.py` and `schemas.py` from `benchmark/track_a/` by path** (put that folder on `sys.path`, as `datasets/sources/download.py` reuses the benchmark downloader). Do not copy or edit them.
4. dataset2 for conventions: `datasets/dataset2/style.py` (reuse its automatic checks), `leak_check.py` (reuse its normalisation, word 8-gram and char 6-gram functions), `generate.py` (record fields, deterministic output).
5. `benchmark/track_a/final/items.jsonl` and `benchmark/track_b/` **only for the leak check and the term-overlap report**. Never use benchmark items, concepts or `key_terms_kk` to choose terms or write tasks.
6. The pool: `datasets/quality/passages.jsonl` (gitignored; records have `passage_id`, `source_id`, `text`). If it is missing, rebuild it with the commands in `CLAUDE.md`. Field of each source: see the Fields table in DESIGN.md.

### Rules that override any habit

- **Kazakh only.** Every task and answer is written in Kazakh from the Kazakh passage. Never translate English or Russian text.
- **Clean pool only.** Passages come only from `datasets/quality/passages.jsonl`. Never use Otbasy Bank, Halyk Bank, KazTransOil or ENPF material in any year, or any document in `benchmark/sources/benchmark_blocklist.yaml`.
- **Grounded.** Every answer must follow from the passage the writer was given, plus general finance knowledge at textbook level. No figures, dates or legal details that the passage does not state.
- **Short quotes.** A passage shown in a prompt is at most about 150 words around the term; no answer copies more than 25 consecutive words of the passage.
- **No lettered options.** No A–D multiple-choice tasks anywhere in dataset1.
- **Spend caps.** Every paid run has `--max-spend` and uses the `llm.py` spend stop. The pilot cap is **$2.00**, term mining **$3.00**. Use `--dry-run` estimates first and print them.
- **Deterministic where possible.** Fixed seeds for sampling and ordering; scripts without LLM calls must give byte-identical output on rerun.
- **Don't commit generated data.** `datasets/dataset1/out/` and `datasets/dataset1/runs/` are gitignored. Commit code, config, prompts, tests, review notes and `report.md`.
- **Save every prompt** (miner, writer, critic) under `docs/prompts/dataset1/` as `<name>_v1.md`, each with a version header like this file's. Code loads the prompt text from those files.

### What to build

Add `openai`, `pydantic` and `python-dotenv` to `datasets/pyproject.toml` and `dataset1` to the pytest `pythonpath`. The OpenRouter key is read from the repo's `.env` (`OPENROUTER_API_KEY`), as Track A does.

1. **`dataset1/config.yaml`**: seed, models (copy the `writer`, `critic_a` → `critic`, `miner` entries from `benchmark/track_a/config.yaml`; check model ids and prices on OpenRouter and update the `price` block and its date if they changed), source → field map, field targets (min 8%, max 25%), task shares, per-document term cap (20%), reject patterns, `exclude_runs` (runs whose terms must not repeat; empty for the pilot), prompt versions.
2. **`dataset1/terms.py`** (no LLM): extract legal definitions from the laws, the Tax Code and the Social Code: numbered items in «негізгі ұғымдар» articles («1) X – …;» with – or —) and «X деп … түсініледі» sentences. Output `out/terms_legal.jsonl` with `term_kk`, `definition_kk`, `passage_id`, `source_id`, `field`, `term_origin: legal_definition`. Print counts per source and field. Tests on small hand-written Kazakh snippets for both patterns, including multi-line items and terms in «».
3. **`dataset1/mine_terms.py`** (cheap LLM, `miner` model): sample report passages stratified by source (seeded), ask for up to 5 financial terms each, as they appear in the passage, with a field from the eight. Prompt `docs/prompts/dataset1/mine_v1.md`. Output `out/terms_mined.jsonl` with `term_origin: mined`. Default 400 passages; `--dry-run` prints the estimate.
4. **`dataset1/queue.py`** (no LLM): merge both term files, normalise, deduplicate by stem (reuse the idea of Track A's shared-root dedup), apply reject patterns and the per-document cap, drop terms used by any run in `exclude_runs`, and pick the next N terms stratified by field. For each term attach one or two supporting passages, and for `distinguish` tasks a related second term from the same field and passage neighbourhood. Output `runs/<run>/queue.jsonl` and print a coverage table (terms per field and origin) before any paid call.
5. **`dataset1/generate.py --run <run> --terms N --max-spend X`**:
   - **Writer** (`writer_v1.md`, structured JSON via `llm.structured` and a Pydantic schema): per term, write tasks so that the run's task mix follows DESIGN.md shares (assign task types in `queue.py`, three or four per term). Each task has `task_type`, `user` and `assistant` text, plus `term2_kk` for `distinguish`. The prompt includes: the term, its definition if any, the passage(s), the style guide §2 subsection(s) for the field, the five task types with one short Kazakh example each that you write yourself (not from the benchmark), and the rules above.
   - **Code checks** (`checks.py`): schema and task type; term present; length (user ≤ 220 words with passage, ≤ 80 without; assistant 1 to 4 sentences, ≤ 120 words); no copied run over 25 words; no lettered options; dataset2 `style.py` errors. Failed tasks go to `rejected.jsonl` with the reason; no critic call is paid for them.
   - **Lenient critic** (`critic_v1.md`, `critic` model): one call per term, judging all its tasks against the passage. Verdict per task: `accept` or `reject` with one code from `NOT_SUPPORTED` (the passage does not support the answer), `WRONG_ANSWER`, `WRONG_TERM` (term misused, or an invented abbreviation), `BROKEN` (unreadable or not Kazakh). The prompt says plainly that style, stiffness, ease and a better possible wording are **not** reasons to reject, and that typos in the source passage are not task errors.
   - Write `runs/<run>/examples.jsonl` in the DESIGN.md record format (`split` set later), `rejected.jsonl`, `llm_calls.jsonl` and `summary.md` (spend, calls, accepted per task type and field, rejection codes, mean words per example, estimated tokens).
6. **`dataset1/leak_check.py --run <run>`** (no LLM): the three checks in DESIGN.md §4. Verbatim 8-grams against Track A items (question, context, options) and Track B items and templates; 13-gram share against blocklisted documents (reuse `overlap/overlap.py` normalisation); char 6-gram Jaccard against each Track A item (question + options; and separately the context when the example shows a passage); term overlap with Track A `key_terms_kk` by stem, reported only. Threshold from `config.yaml`, default 0.30 until calibrated. Writes `runs/<run>/leak.md` and marks flagged examples; `--calibrate` prints the score distribution for the calibration set below.
7. **Tests** in `datasets/tests/test_dataset1.py`: term patterns, dedup and caps, queue stratification and `exclude_runs`, code checks, leak-check normalisation and scores, and a full `generate.py` run with `MockClient` (no network) that checks the output records and the spend stop.

### Run the pilot

From `datasets/`:

```bash
uv sync
uv run pytest
uv run python dataset1/terms.py
uv run python dataset1/mine_terms.py --run mine-01 --dry-run
uv run python dataset1/mine_terms.py --run mine-01 --max-spend 3
uv run python dataset1/queue.py --run pilot-01 --terms 50
uv run python dataset1/generate.py --run pilot-01 --terms 50 --dry-run
uv run python dataset1/generate.py --run pilot-01 --terms 50 --max-spend 2
uv run python dataset1/leak_check.py --run pilot-01
```

**Leak threshold calibration.** Write by hand Kazakh rewordings of 10 Track A items spread over the eight fields (same meaning, new sentences), save them as `dataset1/calibration/track_a_rewordings.jsonl` (committed; they are short and only for calibration), and run `leak_check.py --calibrate` on them and on the pilot examples. Report both score ranges and propose a threshold between them. Don't change the threshold without the user's approval.

### Stop and report

After the pilot, stop. Do not start `batch-01`. Write `dataset1/review/pilot-01.md` with:

- counts: legal terms, mined terms, after dedup and caps, per field and origin; pilot terms per field;
- tasks written, rejected by code checks (by reason) and by the critic (by code), accepted per task type and field;
- spend: mining, writer, critic, total, cost per term, and the projection for 1,150 terms;
- the leak check result and the calibration ranges with a proposed threshold;
- 15 accepted examples (3 per task type) and 5 rejected ones with their reasons, quoted in full;
- your own reading of 30 accepted examples against their passages: how many are grounded, correct and natural Kazakh, and the problems you see;
- prompt changes you propose before `batch-01`.

Commit the code, prompts, config, tests, calibration file and review note on `claude/project-thread-p0pluz` with a clear message, and push. Do not commit anything from `out/` or `runs/`.
