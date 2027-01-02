# Training data

Code and documentation for dataset1 (terminology) and dataset2 (worked reasoning). [PLAN.md](PLAN.md) records the approach and how the data stays separate from the frozen benchmark. [IMPROVEMENT_PLAN.md](IMPROVEMENT_PLAN.md) has the results of the first fine-tuning and the next steps for both datasets.

## Pipeline

From `datasets/`:

```bash
uv sync
uv run python sources/download.py   # 1. guard against benchmark material, then fetch sources/raw/
uv run python extract/extract.py    # 2. passages.jsonl, tables.jsonl, out/<id>/kk.md, out/report.md
uv run python overlap/overlap.py    # 3. overlap/passages.clean.jsonl, dropped.jsonl, report.md
uv run python quality/quality.py    # 4. quality/passages.jsonl, dropped.jsonl, report.md
uv run pytest
```

| Step | Folder | Notes |
|---|---|---|
| 1. Sources | [sources/](sources/) | `sources.yaml`, the guard and the downloader. See its README and RESEARCH.md. |
| 2. Extract | `extract/` | Runs [`benchmark/extract/extract.py`](../benchmark/extract/extract.py) on this folder: same PDF and HTML readers, cleaning, 150–400-word passages and table CSVs. Laws come as adilet JSON; the benchmark extractor's `parse_adilet_json` reads them and drops amendment and editor's notes. No kk-to-en alignment, since the pool is Kazakh only. |
| 3. Overlap | `overlap/` | Checks `extract/passages.jsonl` plus the five clean documents the benchmark already extracted (Tax Code, KMG AR 2024, KEGOC FS 2024, KDIF AR and FS 2023). Drops passages that share an 8-word sequence with any benchmark item (Track A final items, all Track B items, Track B wording templates), or whose 13-word sequences are at least 10% shared with a blocklisted benchmark document. Numbers are masked before comparing. Needs the benchmark's own `benchmark/extract/passages.jsonl` (run the benchmark extract first). Thresholds are options: `--item-n`, `--doc-n`, `--doc-share`. |
| 4. Quality | `quality/` | Reads `overlap/passages.clean.jsonl`. First fixes characters left by broken PDF fonts (Latin ə for ә, one document's Ɛ and ¬, bullet glyphs). Then drops passages under 30 words unless they are complete text (8+ words of full sentences, starting like a sentence, not ending in a colon), and passages with at least half of their words in paragraphs or bullet items that do not end like a sentence or list item (broken bullet lists, table rows read as text, headers). Text cut at a page break is rejoined before the check. The report shows counts and character fixes per source, what other thresholds would drop, and short samples of dropped and kept-short passages. Thresholds are options: `--min-words`, `--fragment-share`. |

Only `extract/out/report.md`, `overlap/report.md` and `quality/report.md` are committed. Extracted text, tables and jsonl files are gitignored, like the benchmark's, because most sources allow only short quotes.

Later steps that use passages (term list, dataset1) read `quality/passages.jsonl`, never `extract/passages.jsonl` or `overlap/passages.clean.jsonl`.

## dataset1

[dataset1/](dataset1/) builds terminology instruction data from `quality/passages.jsonl`: legal definitions (`terms.py`) and LLM-mined report terms (`mine_terms.py`) feed a per-run term queue (`term_queue.py`); `generate.py` writes tasks with an LLM, checks them in code and with a lenient critic; `leak_check.py` compares every example with the benchmark. Runs are batches (`pilot-01`, `batch-01`, …) with their own spend cap, kept in `dataset1/runs/` (gitignored); each is reviewed in `docs/archive/dataset1_reviews/<run>.md`. See [dataset1/DESIGN.md](dataset1/DESIGN.md). Prompts are in [`docs/prompts/dataset1/`](../docs/prompts/dataset1/).

## dataset2

[dataset2/](dataset2/) does not read the passage pool. It renders 85 code-built templates (2,550 examples: 30 fills each, cut from 40 on 2026-12-21 to match dataset1's size) whose numbers are sampled and whose answers and steps are computed in Python. The Kazakh wording was drafted by Claude and reviewed by an LLM. See [dataset2/DESIGN.md](dataset2/DESIGN.md) for the design and the build status, and [dataset2/report.md](dataset2/report.md) for counts and the Track B leak check.

```bash
uv run python dataset2/generate.py      # dataset2/out/*.jsonl (gitignored)
uv run python dataset2/style.py         # style guide §8 checks
uv run python dataset2/leak_check.py    # against benchmark/track_b; writes dataset2/report.md
```

Pages that are only images get no text, and there is no OCR step. Most of them are covers, dividers and scanned auditor's reports. The largest loss is `bcc_ar_2024` (98 of 168 pages); the same bank's 2022 and 2023 reports and its 2024 financial statements are in the pool.
