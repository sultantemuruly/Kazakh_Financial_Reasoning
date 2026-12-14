# Dataset card: Kazakh Financial Reasoning benchmark

A Kazakh-only benchmark for financial reasoning, in two tracks. It was frozen on 2026-12-14, before
any model was fine-tuned on Kazakh financial data, and it is used to compare LoRA adapters against
their base model.

## Summary

| | Track A: term-dependent understanding | Track B: multi-step calculation |
|---|---|---|
| File | `track_a/final/items.jsonl` | `track_b/items.jsonl`, rows with `selection == "keep"` |
| Items | 145 | 250 (of 322 candidates; the dropped rows stay in the file with a reason) |
| Format | 4-option multiple choice, one key | Free numeric answer with a stated rounding and tolerance |
| Answers | Written by the pipeline, checked by critics and reviewers | Computed in Python (`solvers.py`) and recomputed independently (`verify.py`) |
| Frozen at | `f31ac5c` | `4660f10` |
| Language | Kazakh (Cyrillic) | Kazakh (Cyrillic) |

All items are a test split. There is no training split, by design.

## Track A

Questions that need a Kazakh financial term to answer, grounded in passages from real Kazakh sources
(annual reports of Halyk, KazTransOil, KASE, ENPF and Otbasy bank, National Bank monetary policy
reports, and ARDFM insurance publications).

- **Subtypes:** `near_synonyms` 74, `pick_instrument` 43, `interpret_in_context` 28.
- **Fields:** accounting_ifrs 21, capital_markets 21, corporate_finance_risk 19, insurance 18,
  banking 17, public_finance_tax 17, monetary_macro 17, pensions_social 15.
- **Keys:** balanced across letters (A 37, B 36, C 36, D 36), seeded shuffle.
- **`requires_local_knowledge`:** 10 items need current Kazakhstan practice, not only the term.
- **Main fields:** `id`, `question_kk`, `context_kk` (short source excerpt, may be empty),
  `options_kk`, `answer`, `key_terms_kk`, `field`, `subtype`, `source` (document and passage), plus
  provenance and review metadata.

Built by an LLM pipeline (generate, critique, validate, revise; see `track_a/DESIGN.md`) with
versioned prompts in `docs/prompts/track_a/`, then curated by hand. Every round is logged in
`track_a/final/CURATION.md`.

## Track B

Word problems with several calculation steps, generated from 45 templates in `track_b/templates_kk.yaml`.
21 of the 250 use figures from real annual reports (`track_b/real_data.yaml`).

- **Topics:** banking 50, corporate 50, tax 35, pensions 31, loans 30, personal_finance 28,
  depreciation 26.
- **Difficulty:** easy 79, medium 102, hard 69.
- **Main fields:** `id`, `question`, `answer`, `answer_numeric`, `unit`, `round`, `tolerance`,
  `solution_steps`, `template_id`, `topic`, `difficulty`, `params`, `seed`, `source`.

Rates follow the 2026 Tax Code (VAT 16%, CIT 20%, 25% for second-tier banks, IIT 10%), amounts are
in tenge, and interest rates sit near the current National Bank base rate. Selection rules are in
`track_b/SELECTION.md`.

## Quality control

Independent audits and external reviews are summarised in [AUDITS.md](AUDITS.md). All Kazakh text
follows `docs/kazakh_style_guide.md`. A native-speaker review of Track A was pending at freeze.

## Contamination

The documents used to build the benchmark are listed in `sources/benchmark_blocklist.yaml` and
must be excluded from any training corpus (document-level split plus an n-gram overlap check).

## Limitations

- Track A items were written, critiqued and curated mostly by LLMs, and the native-speaker review
  was not finished at freeze. Some items may still be answerable from everyday Kazakh without
  finance knowledge (see AUDITS.md).
- Terminology follows the sources used. Where Kazakh financial usage is not settled, another
  correct term may exist.
- Track B covers standard formulas and Kazakhstan's 2026 tax rules. It does not test judgement
  calls or regulation beyond those rules.

## License

Items are CC BY 4.0, code is MIT. Quoted source excerpts remain their publishers' property. See
[LICENSE-DATA.md](LICENSE-DATA.md).
