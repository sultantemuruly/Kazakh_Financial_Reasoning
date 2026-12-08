# Extract

Turns the downloaded sources (`../sources/raw/`) into passages, tables and kk-to-en section links for the Kazakh financial reasoning benchmark.

The benchmark is Kazakh only. English files are extracted **as reference only**, so later generator and critic models can check Kazakh facts and terms against the English version. No question is ever written from English text.

The script makes no LLM calls and uses no network. It is deterministic: rerunning it on the same raw files gives identical output.

## Run

From `benchmark/`:

```bash
uv sync
uv run python extract/extract.py                    # extract + align + report
uv run python extract/extract.py extract --only kase_ar_2025 nbk_mpr_2026_08   # re-extract some sources, keep the rest
uv run python extract/extract.py align              # rebuild alignment only (no re-extraction)
uv run python extract/extract.py report             # rebuild out/report.md only
```

`--jobs N` sets the number of parallel workers (default 4). A full run takes about 10 minutes. The Tax Code (1,117 pages) and table detection take most of the time.

## Output

| path | what | in git |
|---|---|---|
| `out/<id>/<lang>.md` | readable text, with `<!-- page N -->` markers, `##` headings and table placeholders | no |
| `out/<id>/<lang>.tables/p<page>_t<n>.csv` | one CSV per table | no |
| `out/documents.json` | per-file statistics, used by `align` and `report` | no |
| `out/report.md` | quality report | **yes** |
| `passages.jsonl` | one row per passage | no |
| `tables.jsonl` | one row per table (an index of the CSVs) | no |
| `alignment.jsonl` | kk-to-en section links (IDs only, no text) | **yes** |

The text outputs are gitignored because they contain the full text of reports that only allow short quotes (`quote_with_citation`). Committing them would republish those reports. Anyone can rebuild them from `sources.yaml`, `download.py` and this script.

### passages.jsonl

| field | meaning |
|---|---|
| `passage_id` | `<id>.<lang>.p00001`, numbered in reading order |
| `source_id`, `lang`, `topic`, `license` | from `sources.yaml` (the per-file license wins) |
| `section_id` | `<id>.<lang>.s0001`, the section the passage belongs to |
| `section_title` | the heading text. Consecutive headings with no text between them are joined with ` — `, e.g. `1-тарау. … — 1-бап. …` |
| `page_start`, `page_end` | 1-based physical PDF pages. The HTML page counts as page 1. `null` for the English Tax Code, a .docx with no pages |
| `text` | paragraphs separated by a blank line |
| `char_count` | `len(text)` |
| `en_ref` | for kk passages: the English `section_id`s aligned to the passage's section, or `null` |

### tables.jsonl

`table_id`, `source_id`, `lang`, `page`, `caption` (the nearest heading before the table), `csv_path`, `n_rows`, `n_cols`. The .docx tables are named `doc_t<n>`.

### alignment.jsonl

`kk_section_id`, `en_section_id`, `method`, `confidence`. Only sources with both kk and en are aligned.

- `heading_match`: the same numbering on both sides, such as `15-бап` and `Article 15`, `3-тарау` and `Chapter 3`, or `2.1` and `2.1`. Confidence 0.95, or 0.8 for plain outline numbers. It's lower when a number repeats.
- `page_range`: the kk section's pages are mapped onto the English document. The mapping is piecewise-linear between heading matches, or scaled by page count when there are none. Up to 3 overlapping English sections are linked. Confidence is at most 0.6, scaled by the overlap and by how similar the two page counts are. These links are approximate: they point to the right area of the English report, not to an exact translation.
- `manual`: from an optional `manual_alignment.yaml`, a list of `{kk_section_id, en_section_id}`. It replaces the automatic links of those kk sections. Section IDs only stay stable while the extraction rules stay unchanged.

## Processing rules

- **PDF** (PyMuPDF): text is read line by line with font size and weight. Rotated text, such as chart axes, is skipped. Lines inside detected tables go to the table, not the running text.
- **Plain-text fallback**: some exports, such as the KASE PowerPoint deck, have characters with zero-width boxes that the detailed mode drops. When it reads under 70% of the words that plain-text mode reads, the page is read as plain-text blocks instead. Those pages get no headings. The report lists them.
- **Image-only pages** (under 40 words, images present, no table) have no text layer, for example the scanned financial statements in KMG kk pp. 125–174. They are **not OCR'd**, and the report lists them as missing.
- **Headings**: a line that is larger than the body font, all caps, or bold, and that starts like a heading. That means it isn't lowercase, isn't mostly digits, and a leading number must look like numbering, such as `2.`, `1.1` or `15-бап`. Following lines in the same style, including a lowercase wrap, join the heading. A run that is long, reads as a full sentence, or flows into lowercase body text is treated as an emphasised paragraph instead.
- **Paragraphs** start at indentation, list markers, vertical gaps or font changes. A paragraph continues across columns and pages while it is mid-sentence, and its page range covers every page it touches.
- **Hyphenation**: a line-end hyphen before a lowercase letter is removed, e.g. `сақтан-дырудағы` → `сақтандырудағы`. It is kept when the hyphenated word, or another compound with the same first part, appears elsewhere in the document, so `бейрезидент-банктерінің` survives.
- **Headers, footers, side tabs and page numbers** are removed:
  - lines in the top or bottom 10% or the side 8% of the page whose text, with digits masked, repeats on at least 10% of pages (min 3). Each `|`-separated part also counts.
  - short lines that repeat at the same position on at least 10% of pages, such as Kaztransoil's chapter menu.
  - page-number-only lines in the edge bands, including spread pairs like `91 90`.
- **Noise**: paragraphs with no letters, or with 6+ tokens under 30% letters (chart labels, axis values), are dropped and counted. Control characters and private-use glyphs are removed. An Arabic `ن` used as a bullet glyph becomes `•`.
- **HTML** (gov.kz): only the `<h1>` and the `div.inner-html` article body are kept. Menus and page chrome are dropped. The page counts as page 1.
- **DOCX**: paragraphs and tables are read from `word/document.xml`. All-bold short paragraphs are headings.
- **Passages**: split on headings first, then into chunks of about 150–400 words at paragraph boundaries. A paragraph over 400 words is cut at sentence ends, never mid-sentence. A short last chunk is merged into the previous one. Passages under 8 words are dropped and counted in `documents.json`.
- **Kazakh normalisation** (kk only): Unicode NFC. Inside words that mix Latin and Cyrillic, look-alike letters (`i/і a e o p c x y/у Y/Ү h/һ H K M T B`) are converted to the word's main script. That is Cyrillic, unless the word has more Latin-only letters than Cyrillic-only ones, so `Нalyk` → `Halyk` but `шiлдедегi` → `шілдедегі`. Pure-script words such as `KASE` are untouched. The number of replacements per file is in the report.
- **Tables**: `page.find_tables()` with the default line-based strategy.
  - Tables under 2 rows or 2 columns are skipped.
  - Text-box layouts and mostly empty grids are skipped: under 40% filled cells, or long text cells.
  - A row where every filled cell stacks the same number of values is split back into separate rows.
  - Cell text is kept as printed, and numbers are not converted.
  - Tables without ruling lines are not detected and stay in the running text.
  - The caption is the last heading on the same page, or `null`.

### Known limits

- Scanned pages are missing (see the image-only list in the report).
- Some Tax Code rate tables lose their rates column, for example kk p. 756. The rates end up in the running text.
- Annual-report headings are heuristic. Roughly 10–25% of section titles are chart labels or emphasised text rather than real headings.
- `page_range` alignment links point to the right area of the English report, not to an exact translation.

## Quality report

`out/report.md` lists the following per file:

- pages, sections, passages, words and tables
- normalisation fixes and removed header and footer lines
- for kk, the share of passages where under half the letters are Cyrillic (a sign of an extraction error, an English section or chart noise)
- how many kk sections are aligned

It also shows 3 random kk passages, chosen with a fixed seed, for eyeballing.
