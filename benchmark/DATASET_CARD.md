# Dataset card: Kazakh Financial Reasoning benchmark

A Kazakh-only benchmark for financial reasoning, in two tracks. It was frozen on 2026-12-14, before
any model was fine-tuned on Kazakh financial data, and it is used to compare LoRA adapters against
their base model.

## Summary

| | Track A: term-dependent understanding | Track B: single- and multi-step calculation |
|---|---|---|
| File | `track_a/final/items.jsonl` | `track_b/items.jsonl`, rows with `selection == "keep"` |
| Items | 145 | 250 (of 322 candidates; the dropped rows stay in the file with a reason) |
| Format | 4-option multiple choice, one key | Free numeric answer with a stated rounding and tolerance |
| Answers | Written by the pipeline, checked by critics and reviewers | Computed in Python (`solvers.py`) and recomputed independently (`verify.py`) |
| Frozen at | `f31ac5c` | `4660f10` |
| Language | Kazakh (Cyrillic) | Kazakh (Cyrillic) |

All items are test data (`split == "test"` in both files). There is no training split, by design.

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

Calculation word problems, generated from 45 templates in `track_b/templates_kk.yaml`. Some are
single-formula ratios (ROA, ROE, current ratio and similar); the rest take two or more steps (loan
schedules, NPV and IRR, VAT chains, tax then ROE, depreciation). 21 of the 250 use figures from real
annual reports (`track_b/real_data.yaml`). Every one of those figures was checked against the
rendered PDF page on 2026-12-14 (`pdf_checked`), so their `needs_manual_check` is `false`.

- **Topics:** banking 50, corporate 50, tax 35, pensions 31, loans 30, personal_finance 28,
  depreciation 26.
- **Difficulty:** easy 79, medium 102, hard 69.
- **Main fields:** `id`, `question`, `answer`, `answer_numeric`, `unit`, `round`, `tolerance`,
  `solution_steps`, `template_id`, `topic`, `difficulty`, `params`, `seed`, `source`.

Rates follow the 2026 Tax Code (VAT 16%, CIT 20%, 25% for second-tier banks, IIT 10%), amounts are
in tenge, and interest rates sit near the current National Bank base rate. Selection rules are in
`track_b/SELECTION.md`.

## Evaluation

Show the model only the prompt fields. Every other field holds the answer, a hint to it, or
curation notes.

| | Shown to the model | Hidden (never put in the prompt) |
|---|---|---|
| Track A | `question_kk`; `context_kk` when it is not empty (17 items); `options_kk` as lettered options A–D | `answer`, `key_terms_kk`, `source`, `provenance`, `critic_warnings`, `critic_scores`, `validation_warnings`, `review`, `change_note`, `original_id`, `status`, `source_run` |
| Track B | `question` (it already states the unit and the rounding) | `answer`, `answer_numeric`, `solution_steps`, `params`, `template_id`, `source`, `table`, `warnings`, `selection_reason` |

Filter Track B to `selection == "keep"` (equivalently `split == "test"`): the file also holds the
72 dropped candidates.

**Scoring, Track A.** Take the single letter A, B, C or D that the model gives as its answer. An
answer with no letter, or with more than one, is wrong. Report accuracy.

**Scoring, Track B.** Take the model's final number and parse it like this:

1. Remove thousands separators: spaces, no-break spaces (U+00A0, U+202F) and apostrophes.
2. Read a comma as the decimal separator, as Kazakh writes it (`21,6`). A dot is accepted as well.
3. Accept a minus sign written as `-` or `−` (U+2212).
4. Ignore the unit text (`%`, `теңге`, `млн теңге`, `жыл`). Do not rescale: the question fixes the
   unit, so `21,6%` is 21.6, not 0.216.

The answer is correct if `|parsed − answer_numeric| ≤ tolerance` (boundary included; compare with a
1e-9 margin for floating point). `tolerance` is half a unit of the last required digit, so either
neighbour of an exact half is accepted. Report accuracy.

For both tracks, report a 95% confidence interval (Wilson or bootstrap). With 145 and 250 items, a
single track's interval is about ±8 and ±6 points at 50% accuracy.

## Quality control

Independent audits and external reviews are summarised in [AUDITS.md](AUDITS.md). All Kazakh text
follows `docs/kazakh_style_guide.md`. Two Track A items (#144, #145) were written by hand in the
last round and had no model review (see AUDITS.md). After the freeze, two human reviewers read
every item in both tracks, these two included, and changed nothing.

## Contamination

The documents used to build the benchmark are listed in `sources/benchmark_blocklist.yaml` and
must be excluded from any training corpus (document-level split plus an n-gram overlap check).

## Limitations

- Track A items were written, critiqued and curated mostly by LLMs; the human review that followed
  changed no item. Some items may still be answerable from everyday Kazakh without
  finance knowledge (see AUDITS.md).
- Terminology follows the sources used. Where Kazakh financial usage is not settled, another
  correct term may exist.
- Track B covers standard formulas and Kazakhstan's 2026 tax rules. It does not test judgement
  calls or regulation beyond those rules.

## Checksums

SHA-256 of the release files. The items were frozen at the commits in the summary table; the only
later change is metadata (`split` on Track A, `needs_manual_check` on Track B's real-data items,
2026-12-14).

```
c7c858829ea12124def59e774f7102f53ec8454fc84a3d92c720b9087c1bb4fe  track_a/final/items.jsonl
4b563fa573f4d64affe7c1a214523faaea355b50cb0c23f7bbeee515179bbcb4  track_b/items.jsonl
```

## License

Items are CC BY 4.0, code is MIT. Quoted source excerpts remain their publishers' property. See
[LICENSE-DATA.md](LICENSE-DATA.md).
