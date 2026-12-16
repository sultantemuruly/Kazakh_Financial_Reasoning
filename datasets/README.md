# Training data

Code and documentation for dataset1 (terminology) and dataset2 (worked reasoning). [PLAN.md](PLAN.md) records the approach and how the data stays separate from the frozen benchmark.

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
| 4. Quality | `quality/` | Reads `overlap/passages.clean.jsonl` and drops passages under 30 words, or with at least half of their words in paragraphs that do not end like a sentence or list item (broken bullet lists, table rows read as text, headers). The report shows counts per source, what other thresholds would drop, and short samples. Thresholds are options: `--min-words`, `--fragment-share`. |

Only `extract/out/report.md`, `overlap/report.md` and `quality/report.md` are committed. Extracted text, tables and jsonl files are gitignored, like the benchmark's, because most sources allow only short quotes.

Later steps (term list, dataset1 and dataset2 examples) read `quality/passages.jsonl`, never `extract/passages.jsonl` or `overlap/passages.clean.jsonl`.

Pages that are only images get no text, and there is no OCR step. Most of them are covers, dividers and scanned auditor's reports. The largest loss is `bcc_ar_2024` (98 of 168 pages); the same bank's 2022 and 2023 reports and its 2024 financial statements are in the pool.
