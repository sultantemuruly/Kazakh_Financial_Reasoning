# dataset1 design: terminology instruction data

This file records how dataset1, the terminology data for adapters A1 and A2 (see [../PLAN.md](../PLAN.md)), is built. The approach was agreed on 2026-12-16 and the details on 2026-12-18. Nothing has been generated or trained yet.

## Approach

dataset1 is **instruction data generated from the clean training pool**: each example is a Kazakh instruction and a short Kazakh answer about a financial term, grounded in a passage that uses the term. The adapters are trained on it with supervised fine-tuning (SFT).

I considered two ways to teach terminology:

| Option | What the model sees | Decision |
|---|---|---|
| (a) Continued pretraining | The raw passages, as plain text | Not chosen |
| (b) Instruction tuning on synthetic tasks | Tasks built from the passages: tell two terms apart, name the term, explain it in context, define it | **Chosen** |

Option (b) fits a LoRA adapter trained on a few thousand examples and matches how a fine-tuned assistant is used. It follows work that turns domain text into reading-comprehension and instruction tasks:

- Cheng, Huang and Wei, *Adapting Large Language Models via Reading Comprehension* (AdaptLLM), ICLR 2024. It includes a finance domain.
- Cheng et al., *Instruction Pre-Training: Language Models are Supervised Multitask Learners*, EMNLP 2024.
- Wang et al., *Self-Instruct: Aligning Language Models with Self-Generated Instructions*, ACL 2023.

## A fair test

The aim is for A1 and A2 to score higher than the base model, and the data is built to give them the best chance that a fair test allows. Data shaped by the benchmark items would only show that the model saw the test, so:

- **No benchmark material.** Terms, passages and wording come only from the clean pool. Overlap with Track A terms is measured and reported, never used to choose terms.
- **Same skills, different items.** Track A tests three skills: telling near-synonyms apart (74 of 145 items), picking the right term or instrument for a situation (43) and interpreting a term in context (28). The task types below train these skills, with shares that follow that weighting. This is the rule dataset2 used for its `seen` templates.
- **Same fields.** dataset1 uses Track A's eight fields, each with a minimum share.
- **No format advantage.** Track A is four-option multiple choice. dataset2 has no lettered options, so dataset1 has none either: "name the term" is an open answer. All adapters get the same evaluation prompt.
- **Matched size.** The same number of examples as dataset2, so A1 and A3 differ in what they teach, not in volume. Planned at about 3,400 each; the final sizes are 2,477 (dataset1, after the audit fixes of 2026-12-21; 2,518 before the pilot-01 re-judge and 2,515 before the audit) and 2,550 (dataset2, cut from 40 to 30 fills per template on 2026-12-21). The report also gives token counts, which are not matched.
- **Tuning without the benchmark.** Training choices (epochs, learning rate, mix) are made on a dev probe of about 100 term questions built from the clean pool. Each adapter is scored on the benchmark once, at the end.

## Input

`datasets/quality/passages.jsonl`: the training pool after the blocklist guard, the benchmark overlap check and the quality filter. As of 2026-12-16 it holds 8,913 passages (about 1.58M words) from 47 documents: the 2026 Tax Code, the Social Code, 11 financial laws, and annual reports and financial statements dated 2021 to 2026. See [../README.md](../README.md).

## Fields

The eight fields of Track A. Each should get 8% to 25% of the examples. The 8% minimum is a target, not forced (decision after pilot-01): monetary_macro, insurance and pensions_social have few sources in the pool, and each review reports the actual shares instead of padding them with weak terms.

| field | Main sources in the pool |
|---|---|
| `banking` | banking, collection, credit bureau, microfinance and payments laws; BCC, Jusan, Eurasian Bank, VTB, ACB, KHC reports |
| `insurance` | insurance activity and deposit insurance laws; Eurasia Insurance; KDIF |
| `capital_markets` | securities market and investment fund laws; issuer reports |
| `monetary_macro` | NBK law, NBK annual report, financial stability report |
| `public_finance_tax` | 2026 Tax Code |
| `pensions_social` | Social Code |
| `accounting_ifrs` | accounting law; financial statement notes (KEGOC, KMG, Air Astana, Kazakhtelecom, Samruk-Kazyna, Baiterek) |
| `corporate_finance_risk` | risk, capital and financing sections of the annual reports |

## Pipeline

Generation runs in **batches, the way Track A was built**: each batch is a named run (`pilot-01`, `batch-01`, `batch-02`, …) with its own spend cap and a coverage table printed first. No term is repeated from an earlier run. After each batch a coding agent reviews it, the prompts are fixed if needed, and then the next batch runs. Runs stay on the machine that ran them (gitignored).

### 1. Term list

- **Legal definitions (no LLM).** `terms.py` reads the definition articles of the laws, the Tax Code and the Social Code: numbered items in «негізгі ұғымдар» articles («1) X – …;») and sentences of the form «X деп … түсініледі». Each term keeps its official definition, its passage id and a field taken from its source document.
- **Report terms (cheap LLM).** `mine_terms.py` reads a sample of report passages and lists the financial terms each one uses, with a field. This fills the fields that laws cover thinly (`accounting_ifrs`, `corporate_finance_risk`, `monetary_macro`). `--sources` limits a run to chosen documents, and each run skips passages an earlier `mine-*` run already mined, so a targeted run draws new passages (added for mine-02, before batch-02).
- Terms are deduplicated by shared stem and by the same-concept groups in `config.yaml` (one concept in other words, after batch-02), filtered with reject patterns (document titles, committee and regulation names), and capped so no source document gives more than 20% of the terms.

Frequent-noun-phrase counting, in the 2026-12-16 draft, is dropped: Kazakh suffixes split one term into many surface forms, and without a lemmatiser the counts are noisy.

### 2. Tasks

Each example is one user turn and one assistant turn. Answers are one to four sentences of prose, with no step format.

| task_type | Track A skill | Passage in the prompt | Share |
|---|---|---|---:|
| `distinguish` | near-synonyms | no | 30% |
| `name_term` | pick the instrument | no | 20% |
| `explain_in_context` | interpret in context | yes | 25% |
| `passage_question` | interpret in context | yes | 15% |
| `define` | base knowledge | no | 10% |

Each task also gets a question form (for example a situation, a plain «what is the difference» or a «can X be called Y» question for distinguish), assigned by `term_queue.py` by weight so that no wording dominates; half the distinguish tasks describe a situation and ask which of two terms fits it. The writer chooses the second term itself, one a learner would really confuse with the first (added after pilot-01, `writer_v2`). Three tasks per term.

Closed-book answers still come from the passage the writer saw. A passage shown in a prompt is cut to at most about 150 words around the term, because many sources allow only short quotes.

### 3. Checks

1. **Writer** (strong model, structured JSON): every answer follows from the given passages; no facts they do not support; short quotes only; figures, dates and names as the source gives them; Kazakh per [docs/kazakh_style_guide.md](../../docs/kazakh_style_guide.md).
2. **Code checks** before the critic: valid JSON and task types, the term appears, length limits, at most 25 consecutive words copied from the passage, the automatic checks of dataset2's `style.py`.
3. **Lenient critic** (cheap model): rejects only clear errors, meaning an answer the passage does not support, a wrong answer or a wrong term. For tasks that show the excerpt it checks every claim against the excerpt: whose asset or liability, who pays and who receives, the direction of a change (`critic_v2`, after pilot-01). Style, wording and "too easy" are not reasons to reject. Rejected tasks are dropped, not rewritten.
4. **Batch review by a coding agent**, separate from the pipeline: the code checks again over every example and a reading of a stratified sample against its passages. Notes go in `docs/archive/dataset1_reviews/<run>.md`.
5. **Dedup**: exact and near-duplicate examples (char 6-gram Jaccard ≥ 0.6 between two dataset1 examples) are removed.
6. **Leak check** against the benchmark (below).
7. **LLM language review** of a final sample, as for dataset2. Public docs say "reviewed by an LLM".

### 4. Leak check

1. **Verbatim n-grams**, normalised as in `overlap/overlap.py`: any word 8-gram shared with a Track A item (question, context, options) or a Track B item or template drops the example, and so does having 10% or more of its 13-grams in a blocklisted document.
2. **Reworded copies**: char 6-gram Jaccard against every Track A item, as in dataset2's `leak_check.py`. The threshold was calibrated on the pilot from hand Kazakh rewordings of 10 Track A items (`calibration/track_a_rewordings.jsonl`, 0.223 to 0.458) and the pilot's examples (at most 0.199): **0.21**, approved after pilot-01 and rechecked on each batch. Flagged examples are dropped.
3. **Term overlap, reported only**: how many dataset1 terms match a Track A `key_terms_kk` entry by stem, and how many Track A items have a matching term, so results can be compared on items with and without one.

4. **Excluded organisations**: an example whose excerpt names Otbasy Bank, Halyk Bank, KazTransOil or ENPF (config `excluded_names`; the Social Code's own definitions excepted) is flagged and dropped, and `term_queue.py` never shows such a passage (added after batch-01).

5. **Excerpt without the term**: an example whose excerpt does not contain the whole term (every word) is flagged and dropped. `excerpt()` cuts around a sentence with the whole term, and `term_queue.py` drops a term whose own passage has none (added after batch-02, where half-matches gave mis-cut excerpts).

A score under the threshold is not proof of zero leakage, and the report says so.

## Size, split and cost

- About 1,150 terms, three tasks per term after the critic, **about 3,400 examples** (the plan; after batch-02 the target became about 2,500, and the final build has 2,477: see Final statistics), with 5% held back as a dev set for watching training loss. The split is by concept: a term, its same-stem names and its `terms.same_concept` group share a split (after the audit; before it, by term).
- A pilot of 50 terms (about 150 to 200 examples), then about six batches of 150 to 200 terms.
- Estimated cost: $20 to $30 in total including the pilot and the OpenRouter card fee, from Track A's measured $0.065 per concept. The pilot gives the real figure.
- Models (Track A's setup, checked on OpenRouter before the pilot): writer `google/gemini-3.1-pro-preview` (Flex), critic `anthropic/claude-haiku-5.5`, miner `deepseek/deepseek-v4.1-flash`.

## Record format

dataset2's field names where they apply, so training code reads both the same way:

```json
{"id": "d1.law_banks_2026.p00042.t1.distinguish",
 "messages": [{"role": "user", "content": "..."}, {"role": "assistant", "content": "..."}],
 "task_type": "distinguish", "with_passage": false,
 "term_kk": "...", "term2_kk": "...", "term_origin": "legal_definition",
 "field": "banking", "source_id": "law_banks_2026", "passage_id": "law_banks_2026.kk.p00042",
 "run": "batch-01", "split": "train", "writer_model": "...", "critic_model": "...",
 "critic_verdict": "accept", "prompt_versions": {"writer": "writer_v1", "critic": "critic_v1"}}
```

## Outputs

- `datasets/dataset1/`: the scripts, `config.yaml`, review notes per batch and a committed `report.md` with counts per run, task type and field, critic pass rates, the leak check and the term overlap.
- Generated examples and runs are gitignored, like the rest of the extracted data.
- Every prompt used to mine terms, write or judge examples is saved under [`docs/prompts/dataset1/`](../../docs/prompts/) with a version header.

## Final statistics (2026-12-21)

Built with `uv run python dataset1/build.py` from `datasets/` (seed 20261218; Python 3.13, uv 0.7), after the user's decisions of 2026-12-21: no top-up batch, the borderline example dropped by hand, batch-03 added to `exclude_runs`, pilot-01 re-judged with critic_v2, and the audit fixes applied. [report.md](report.md) has the full tables.

Re-judge (2026-12-21): pilot-01 was the only run judged by critic_v1, which passed all its tasks, and its writer_v1 let answers rest on excerpt 2, which the user never sees. `rejudge.py` judged its 166 clean examples again with critic_v2 (same critic model, same layout as later runs; $0.04), and the build drops the 3 it rejected (`build.rejudge` in config.yaml; ids and codes in report.md). Nothing was rewritten. The kept pilot-01 examples record `prompt_versions.critic` as `critic_v1+critic_v2`. The final build went from 2,518 to 2,515 examples.

Audit fixes (2026-12-21): the pre-training audit ([audit/AUDIT.md](audit/AUDIT.md)) found 13 problem examples and one concept in both train and dev. By the user's decision:

- the 13 problems and 6 earlier review findings are in `build.drop_ids` with their reasons. 16 are dropped by hand; the leak check below already leaves out the other 3.
- `build.py` splits by concept unit, seeded and stratified by field. `same_concept` gained the dollarization, reserve-asset and reserve-requirement groups.
- `leak_check`'s «excerpt lacks the term» now requires the whole term as a phrase. It flags 22 examples that the old check passed.

The final build went from 2,515 to 2,477 examples, and dev was redrawn by concept unit.

| Item | Value |
|---|---|
| Runs | pilot-01, batch-01, batch-02, batch-03 (2,610 accepted examples) |
| Left out | 113 leak-flagged (105 excerpt lacks the term, 22 of them since the whole-phrase check; 6 excluded organisation; 2 Jaccard; 1 shared 8-gram); 3 pilot-01 examples rejected by the critic_v2 re-judge (2 WRONG_ANSWER, 1 NOT_SUPPORTED); 0 cross-run duplicates; 17 dropped by hand (the borderline Jaccard 0.2098 example and 16 of the audit's 19 ids; its other 3 are among the leak-flagged) |
| Examples | **2,477**: 2,355 train, 122 dev (4.9%), 907 terms (858 train, 49 dev); split by concept unit (no concept in both splits), stratified by field |
| By field (train) | accounting_ifrs 14.10%, capital_markets 13.97%, monetary_macro 13.97%, banking 13.84%, corporate_finance_risk 13.84%, public_finance_tax 13.08%, insurance 9.04%, pensions_social 8.15%: all within 8% to 25% |
| By task type | distinguish 799, explain_in_context 563, name_term 526, passage_question 322, define 267 |
| Term origin | 307 legal definitions (823 examples), 600 mined terms (1,654 examples) |
| SHA-256 (first 16 hex) | `dataset1.jsonl` 149086dd3edbbb6b, `train.jsonl` ae095e6a4ec73ba3, `dev.jsonl` 0f4831ce45b8a26f; two builds give byte-identical files |
| Leak check | 0 of 2,477 flagged; char 6-gram Jaccard median 0.064, 95th percentile 0.113, max 0.199 (threshold 0.21) |
| Term overlap with Track A | 59 of 907 terms; 50 of 145 Track A items (reported only) |
| Size | mean 104.5 words per train example; about 668k training tokens in train (chars / 3) |
| Spend | $20.05 on OpenRouter across all runs (dataset1 runs $19.17, pilot-01 re-judge $0.04, mining $0.14, audit screen $0.30, test runs $0.40) |
| `pytest` | 283 passed |

Matched size: dataset2 was cut from 40 to 30 fills per template on 2026-12-21, to 2,550 examples (2,380 train, 170 dev), so A1 and A3 train on about the same number of examples (2,393 and 2,380). dataset2's examples are longer (120.9 against 105.8 words), but its train set has fewer tokens (606k against 687k), because its words are shorter: about 6.3 characters per word (numbers, units, step labels) against 8.1 in dataset1. Tokens were not matched.

A score under the leak threshold is not proof of zero leakage.

