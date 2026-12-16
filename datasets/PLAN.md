# Training data plan

This folder holds the code and documentation for the two training datasets used to build the LoRA adapters. It is separate from [`benchmark/`](../benchmark/), which was frozen on 2026-12-14 and does not change. No adapter has been trained yet; this file records how I plan to build the data.

## Datasets and adapters

| Name | Contents |
|---|---|
| **dataset1** | Financial terminology: terms, definitions and passages that use them in context |
| **dataset2** | Worked reasoning: calculation problems with step-by-step solutions |

| Adapter | Training data |
|---|---|
| A0 | none (base model) |
| A1 | dataset1 |
| A2 | dataset1 + dataset2 |
| A3 | dataset2 |

Both datasets are written in Kazakh and follow [docs/kazakh_style_guide.md](../docs/kazakh_style_guide.md).

## Separation from the benchmark

The point of the comparison is to measure what the training data teaches, so the data is built without looking at the benchmark.

- **Document blocklist.** No document listed in [`benchmark/sources/benchmark_blocklist.yaml`](../benchmark/sources/benchmark_blocklist.yaml) is used. That file lists every document behind a benchmark item, and [`benchmark/track_a/tests/test_final_blocklist.py`](../benchmark/track_a/tests/test_final_blocklist.py) fails if a frozen Track A source is missing from it.
- **No other years of benchmark companies.** Reports from other years of Otbasy Bank, Halyk Bank, KazTransOil and ENPF are not used, because their names, line items and wording would repeat test material. Other years of issuers that the benchmark never used are fine.
- **Overlap check.** Every new document and every generated example is checked for n-gram overlap against all benchmark items (Track A and Track B) before it is used. Anything above the threshold is dropped.

## Source pool

One source search feeds both datasets, and the result is a training pool kept separate from the benchmark.

Clean documents already downloaded and extracted (no benchmark item uses them), about 374k words in total:

| source_id | Document | Words |
|---|---|---|
| `tax_code_2026` | Tax Code of the Republic of Kazakhstan (2026) | ~268k |
| `kmg_ar_2024` | KazMunayGas annual report 2024 | ~69k |
| `kegoc_fs_2024` | KEGOC financial statements 2024 | ~14k |
| `kdif_fs_2023` | Kazakhstan Deposit Insurance Fund financial statements 2023 | ~12k |
| `kdif_ar_2023` | Kazakhstan Deposit Insurance Fund annual report 2023 | ~11k |

The search adds new issuers and documents: other KASE issuers, banks, insurers and quasi-state companies, regulator explainers (ARDFM, National Bank of Kazakhstan) and laws on adilet.zan.kz. Each new document is listed in [`sources/sources.yaml`](sources/sources.yaml) with its date, passes the blocklist guard before download and the overlap check before use. [`sources/RESEARCH.md`](sources/RESEARCH.md) records how the candidates were checked.

## dataset1: terminology

1. **Extract terms only from the clean pool.** The term list comes from the Tax Code and the other clean documents. It is never built from benchmark concepts or items, because picking training terms with the test set in view would inflate A1's score.
2. **Check coverage.** Group the terms by area (tax, banking, insurance, pensions, securities, corporate reporting) and see which areas are thin. The source search then targets those gaps.
3. **Build examples** from the terms and the passages that use them: instruction tasks generated from the passages and checked for grounding. [dataset1/DESIGN.md](dataset1/DESIGN.md) records the agreed design.
4. **Measure and report term overlap afterwards.** Some terms will also appear in the benchmark. That is expected, since it is the effect being measured. The overlap is reported, and the n-gram check makes sure no benchmark sentence or item text leaks in.

## dataset2: worked reasoning

1. **Write templates fresh.** dataset2's templates are not derived from Track B's. Sharing formula types is fine, because that is the skill being tested. Sharing surface text is a leak. So the templates use:
   - new question framings and scenarios (household loans, deposits, SME tax, corporate statements),
   - different sentence structure,
   - companies and figures from the clean pool, with new number ranges,
   - formula variants Track B does not use, for example solving for the rate or the term instead of the payment.
2. **An LLM drafts the wording, code computes every answer**, the same rule as Track B. No numeric answer is written by hand or taken from an LLM.
3. **Similarity check against Track B.** An automated n-gram and similarity check compares every generated example with every Track B template and item, and near-duplicates are dropped.

Every prompt used to generate or judge data is saved under [`docs/prompts/`](../docs/prompts/).

## Order of work

1. Source search for new clean documents.
2. Term list from the clean pool, then the coverage check.
3. dataset2 template writing and generation can start in parallel with steps 1 and 2.
4. Overlap checks on both datasets, then the term-overlap report.
