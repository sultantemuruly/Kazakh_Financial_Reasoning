# Kazakh Financial Reasoning

Does fine-tuning on Kazakh financial terminology improve an LLM's financial reasoning in Kazakh? This repository builds a Kazakh-only benchmark and uses it to compare LoRA fine-tunes of the same base model.

**Status:** work in progress (benchmark construction).

## Benchmark

- **Track A**: term-dependent questions grounded in real Kazakh financial documents (annual reports, National Bank publications, the Tax Code).
- **Track B**: multi-step calculations (ROE, loan payments, NPV, VAT, depreciation, ...) generated from templates, with every answer computed in Python.

All items are written in Kazakh. English versions of sources are used only to check facts and terms. Wording follows [docs/kazakh_style_guide.md](docs/kazakh_style_guide.md), and every item is reviewed by a native speaker before the benchmark is frozen.

## Models

| Version | Training data |
|---|---|
| A0 | base model, no fine-tuning |
| A1 | Kazakh financial terminology |
| A2 | terminology + worked reasoning examples |
| A3 | worked reasoning examples only |

## Repository

| Path | Contents |
|---|---|
| [`benchmark/sources/`](benchmark/sources/README.md) | Source list, downloader and manifest |
| [`benchmark/extract/`](benchmark/extract/README.md) | Text, table and kk-to-en alignment extraction |
| [`docs/`](docs/) | Kazakh style guide and generation prompts |
| `training/`, `eval/` | Fine-tuning and evaluation (coming) |

Each folder is a separate [uv](https://docs.astral.sh/uv/) project. To rebuild the source data:

```bash
cd benchmark
uv sync
uv run python sources/download.py
uv run python extract/extract.py
```

Source documents and extracted text are not redistributed. The scripts rebuild them from the URLs in `benchmark/sources/sources.yaml`.
