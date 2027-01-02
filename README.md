# Kazakh Financial Reasoning

Does fine-tuning on Kazakh financial terminology improve an LLM's financial reasoning in Kazakh? This repository builds a Kazakh-only benchmark and uses it to compare LoRA fine-tunes of the same base model.

**Status:** benchmark frozen on 2026-12-14 (145 Track A and 250 Track B items). Fine-tuning and evaluation are in progress.

## Benchmark

- **Track A**: term-dependent questions grounded in real Kazakh financial documents (annual reports, National Bank publications, the Tax Code).
- **Track B**: single- and multi-step calculations (ROE, loan payments, NPV, VAT, depreciation, ...) generated from templates, with every answer computed in Python.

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
| [`benchmark/DATASET_CARD.md`](benchmark/DATASET_CARD.md) | What is in the benchmark, how it was built, limitations |
| [`benchmark/track_a/`](benchmark/track_a/README.md) | Track A pipeline; frozen items in `final/items.jsonl` with `CURATION.md` |
| [`benchmark/track_b/`](benchmark/track_b/README.md) | Track B templates, solvers and verifier; items in `items.jsonl` with `SELECTION.md` |
| [`benchmark/AUDITS.md`](benchmark/AUDITS.md) | Summary of the independent audits and reviews |
| [`benchmark/sources/`](benchmark/sources/README.md) | Source list, downloader, manifest and benchmark blocklist |
| [`benchmark/extract/`](benchmark/extract/README.md) | Text, table and kk-to-en alignment extraction |
| [`docs/`](docs/) | Kazakh style guide, versioned generation and critique prompts, archived reports |
| [`datasets/`](datasets/README.md) | The two training datasets (terminology and worked reasoning): pipeline, design, audits and plan |
| `training/`, `eval/` | Colab notebooks for fine-tuning and for testing raw against fine-tuned models on the benchmark |

Each folder is a separate [uv](https://docs.astral.sh/uv/) project. To rebuild the source data:

```bash
cd benchmark
uv sync
uv run python sources/download.py
uv run python extract/extract.py
```

Source documents and extracted text are not redistributed. The scripts rebuild them from the URLs in `benchmark/sources/sources.yaml`.

## License

Code: MIT ([LICENSE](LICENSE)). Benchmark items, style guide and prompts: CC BY 4.0 ([benchmark/LICENSE-DATA.md](benchmark/LICENSE-DATA.md)).
