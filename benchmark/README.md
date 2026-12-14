# How the benchmark was built

This folder holds a Kazakh-only benchmark for financial reasoning. It has two tracks:

- **Track A**: 145 four-option multiple-choice questions that you can only answer if you know a Kazakh financial term.
- **Track B**: 250 calculation problems (ratios, loans, NPV, VAT, depreciation, pensions and more) whose answers are computed by code.

It was frozen on 2026-12-14, before any model was fine-tuned, and its job is to compare LoRA adapters with their base model (see the [project README](../README.md)). This page tells the story of how it was made and why it was made that way. For field lists, scoring and checksums, see [DATASET_CARD.md](DATASET_CARD.md).

## The ground rules

A few rules shaped every later decision:

1. **Kazakh only.** Every item is written in Kazakh. English editions of the sources were used only to check meanings and figures. No English or Russian text was translated into an item, because translated questions test translationese, not Kazakh financial language.
2. **No single model decides.** In Track A the writer and the critics come from different model families. In Track B no model writes a number at all.
3. **Grounded and traceable.** Each Track A item points to the passage it came from. Each Track B answer can be recomputed from the question text.
4. **Frozen and kept apart from training.** Every document used for an item is on a blocklist, so the training corpus can exclude it.
5. **Everything is published.** Prompts, seeds, source URLs and every curation round are in the repository.

One shared rulebook, the [Kazakh style guide](../docs/kazakh_style_guide.md), covers all Kazakh text: preferred terms (§2), grammar and suffixes after numbers (§3), how rates, timing and rounding must be stated (§5), what makes an item hard (§6), and the QA checklist (§8). The same §8 rules were pasted into the generator and critic prompts and used by every human and model reviewer, so all of them judged items the same way.

## 1. Choosing the sources

We needed real, current Kazakh financial text. Most Kazakh financial publishing is either a translation of Russian or not published in Kazakh at all, so the source research looked for documents that are:

- **Actually written and published in Kazakh**, with clean text that extracts well from PDF. Some obvious candidates, such as Kaspi's reports and AIFC documents, have no Kazakh edition and were left out.
- **Published in English too, where possible.** A parallel English edition lets the pipeline and reviewers check that a Kazakh term means what we think it means.
- **Authoritative and current.** Audited annual reports, central bank and regulator publications from 2023 to 2026, which use 2026 tax rules and current terms.
- **Safe to quote briefly.** Official state texts are not copyrighted in Kazakhstan; corporate reports may be quoted in short passages with attribution. That is why raw files and extracted text are never committed, and items keep only a short evidence quote.
- **Spread across fields**: banking, capital markets, monetary policy, pensions, insurance, housing finance and corporate reporting.

[sources/sources.yaml](sources/sources.yaml) lists the 19 documents that passed, with a provenance note for each, and [sources/download.py](sources/download.py) fetches them from their exact URLs. [extract/extract.py](extract/extract.py) turns them into passages and tables and links each Kazakh section to its English counterpart ([extract/README.md](extract/README.md)).

Not every source went into the benchmark. Track A drew on a pool of ten: annual reports of Halyk Bank, Otbasy Bank, KazTransOil, ENPF and KASE, KASE's Q2 2026 results, two National Bank monetary policy reports and two ARDFM insurance publications. The Tax Code, KMG, KEGOC, KDIF and Samruk-Kazyna were deliberately held back for the training corpus. Track B's real-data items use four of the same reports (Halyk, Otbasy, KazTransOil, ENPF). All of them are on [sources/benchmark_blocklist.yaml](sources/benchmark_blocklist.yaml).

## 2. Track A: an agent pipeline with critics

Track A asks whether a model knows Kazakh financial terms well enough to use them. Writing 150 good questions of this kind by hand was not realistic in the time available, and a single LLM writing and grading its own questions would bake its blind spots into the benchmark. So we built a small multi-agent pipeline in LangGraph. The full design is in [track_a/DESIGN.md](track_a/DESIGN.md) and the code in [track_a/](track_a/README.md).

**How an item is made.**

1. **Find concepts first.** A cheap model reads sampled passages and proposes finance concepts, each with a verbatim quote. Code throws away any quote that is not really in the passage, removes repeats, and fills a queue balanced by field and question type, with no source above about 20%.
2. **Write.** A writer model (Gemini 3.1 Pro) drafts one question per concept, in one of three forms: tell apart two often-confused terms (`near_synonyms`), pick the instrument or ratio that fits a short situation (`pick_instrument`), or explain what a term means in a short cited excerpt (`interpret_in_context`).
3. **Check in code.** Code verifies the quote, the options and the Kazakh script, flags a key that repeats a word from the question or is noticeably longer than the other options, and then shuffles the answer letters with a fixed seed.
4. **Critique.** Two critics from other model families (Claude Haiku 5.5 and GPT-6.1 Terra) each first answer the question blind, then review it with the key. They never see each other or the writer's identity.
5. **Accept, revise or give up.** An item is accepted only if both critics found the key on their own and neither reported an error. Otherwise the writer gets the issues and tries again, up to three attempts.

**What the critics test.** Each item has to pass four tests, defined once in style guide §8:

- **Accuracy**: the finance is right and the key is supported by the source.
- **Natural Kazakh**: established terms, correct grammar, nothing that reads as translated.
- **One defensible answer**: an expert could not argue for a second option.
- **Not answerable from everyday Kazakh**: a fluent speaker with no finance knowledge cannot get the key from word roots, literal meanings, option length or elimination. This was the hardest test to pass and the one most rounds of fixes were about.

**Tuning before the real runs.** Early pilots showed that the first, cheapest critics were far too lenient, while a stronger reference critic (Claude Sonnet 5.5) was in places too strict. We moved all accept/reject rules into the single style-guide block, replaced the critics, dropped a question type that common sense could answer ("does X go up or down?"), and added code checks for the leaks we kept seeing. Every prompt version is kept in [docs/prompts/track_a/](../docs/prompts/track_a/).

**From pipeline output to the final set.** The runs that fed the final set (the last three pilots, two main batches and two small top-ups) put about 200 concepts through the pipeline. The whole Track A effort, pilots included, cost about $33 in API calls. A coding agent then read every accepted item against §8, whatever the critics had said, fixed or dropped weak ones, and filled thin fields. Of the 145 frozen items, 54 are as the pipeline wrote them, 88 were revised by hand, and 3 were built by hand from a verbatim source sentence. Every round, with before and after text for each change, is logged in [track_a/final/CURATION.md](track_a/final/CURATION.md).

## 3. Track B: templates and code

Track B asks whether a model can carry out a financial calculation stated in Kazakh. Here correctness matters more than variety of wording, so no model writes a question or a number. The build instruction is [docs/prompts/track_b_build.md](../docs/prompts/track_b_build.md) and the code is described in [track_b/README.md](track_b/README.md).

- **Templates.** 45 hand-written Kazakh templates across seven topics: banking, loans, corporate finance, tax, depreciation, pensions and personal finance. Each has two or three wordings, at least one of which describes the quantity instead of naming it, so a model cannot just pattern-match the term.
- **Numbers and answers.** Code samples realistic values (tenge amounts, rates near the National Bank base rate, 2026 Tax Code rates such as 16% VAT), checks the constraints, and a solver computes the answer at full precision and rounds once, half-up. Every question states its unit and rounding, and every item stores its worked steps.
- **Difficulty from finance, not language.** Easy items need one formula; hard items need an intermediate quantity first (for example, tax before ROE, or the remaining balance before refinancing).
- **Real-data items.** 22 candidates use figures from the annual reports, each checked against the rendered PDF page. They ask for a ratio the report does not print, so a model cannot answer from a memorised report.

This produced 322 candidates (300 from templates, 22 from real data). Two independent recomputations confirmed every answer: one when the build was reviewed, and [track_b/verify.py](track_b/verify.py), which reads the numbers back out of the question text and shares no code with the solvers (322 of 322 match).

**Selecting 250.** An independent audit ([track_b_audit.md](../docs/archive/audits/track_b_audit.md)) found no wrong answers but 8 major problems: one real-data item whose answer was printed in its report, a farm taxed at the wrong rate, an oven priced like a factory line, equipment resold above cost, and an ambiguous wording. Those items and one sibling were dropped. Then [track_b/select.py](track_b/select.py) capped each template at 5 to 8 items so no formula dominates, keeping the most varied ones by a seeded diversity rule. The rules and every decision are in [track_b/SELECTION.md](track_b/SELECTION.md). Dropped candidates stay in `items.jsonl` with their reason.

## 4. Independent checks

Before the freeze, reviewers that had not written the items checked them:

- **Track A audit** by a separate Claude Opus 5.5 session: mostly found calque terms whose word parts gave the key away. 10 items fixed, 6 dropped.
- **GPT-6 terminology review** of Track A: checked terms against Kazakhstan's regulatory usage. 21 items changed, and a `requires_local_knowledge` flag added for items that need current Kazakhstan practice.
- **Blind reviews** of the 27 items changed in that round, by Opus and by GPT-6, with keys hidden. Every key matched. The items that a non-expert could still guess were fixed or dropped, which took Track A from 150 to 145.
- **Track B audit and recompute** by a separate Claude Opus 5.5 session, described above.
- **GPT-6 release check**, a final go/no-go pass over both tracks and the docs. It changed no question or answer; it fixed metadata (the `split` field, the real-data PDF checks) and the scoring instructions in the dataset card.

[AUDITS.md](AUDITS.md) summarises each report and what it changed; the reports themselves are in [docs/archive/audits/](../docs/archive/audits/).

## 5. Human review

Model reviewers cannot be the last word on whether Kazakh reads naturally. As the last step, Sultan and a second reviewer read every item in both tracks by hand. They found the items good and changed nothing, so the frozen files stand as they are.

## 6. What you get

| | Track A | Track B |
|---|---|---|
| File | [track_a/final/items.jsonl](track_a/final/items.jsonl) | [track_b/items.jsonl](track_b/items.jsonl), rows with `selection == "keep"` |
| Items | 145 | 250 (229 template, 21 real-data) |
| Format | 4 options, one key, letters balanced | free numeric answer with stated unit, rounding and tolerance |
| Mix | `near_synonyms` 74, `pick_instrument` 43, `interpret_in_context` 28; eight fields, each 10% to 15% | banking 50, corporate 50, tax 35, pensions 31, loans 30, personal finance 28, depreciation 26; easy 79, medium 102, hard 69 |
| Flag | 10 items `requires_local_knowledge` | |

**Using it.** Show the model only the question fields (`question_kk`, `context_kk` when present and the lettered `options_kk` for Track A; `question` for Track B). Every other field contains the answer, a hint or curation notes. Score Track A by the single letter given, Track B by parsing the final number and comparing it with `answer_numeric` within `tolerance`, and report accuracy with a 95% confidence interval per track. The exact rules are in the [dataset card's evaluation section](DATASET_CARD.md#evaluation).

Keep the documents in [sources/benchmark_blocklist.yaml](sources/benchmark_blocklist.yaml) out of any training data.

## Limitations

- Track A items were written by models and curated mostly by a coding agent; the human review came last and did not edit them. A few items may still be guessable from everyday Kazakh.
- Kazakh financial terminology is not fully settled. Track A follows the terms used in our sources, and another correct term may exist.
- Track B tests standard formulas and Kazakhstan's 2026 tax rules, not judgement calls.

## Rebuilding

From this folder:

```bash
uv sync
uv run python sources/download.py      # fetch the source documents
uv run python extract/extract.py       # passages, tables, kk-en alignment
uv run python track_b/generate.py      # 322 Track B candidates (seed 20261209)
uv run python track_b/select.py --n 6 --n-easy 5 --n-hard 8 \
    --extra roe_from_income_statement pension_real_value asset_sale_result --write
uv run python track_b/verify.py --kept # independent recompute
uv run pytest
```

Track A depends on paid model calls, so it cannot be regenerated byte for byte. Its frozen items, prompts and the curation log are the record.
