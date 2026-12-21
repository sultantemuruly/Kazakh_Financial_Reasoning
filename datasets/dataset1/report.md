# dataset1 report

Written by `build.py` from the reviewed runs (`runs/`, gitignored). The outputs `out/dataset1.jsonl`, `out/train.jsonl` and `out/dev.jsonl` are gitignored and rebuilt with the command below.

## Build

| Item | Value |
|---|---|
| Command | `uv run python dataset1/build.py` (from `datasets/`) |
| Seed | 20261218 (split: `seeded(seed, "split", field)`, by concept unit) |
| Versions | Python 3.13.3, uv 0.7.3 (Homebrew 2025-05-07) |
| Code commit | `0205248d59a0a0f4d2bbdbf3177b434264904475` |
| Runs | pilot-01, batch-01, batch-02, batch-03 |
| Examples | **2,477**: 2,355 train, 122 dev |
| Terms | 907 (858 train, 49 dev) |
| SHA-256 (first 16 hex) | `dataset1.jsonl` 149086dd3edbbb6b, `train.jsonl` ae095e6a4ec73ba3, `dev.jsonl` 0f4831ce45b8a26f |
| `pytest` | 283 passed, 5 warnings in 13.20s |
| Re-judged | pilot-01 with critic_v2: 164 clean examples judged, 3 rejected and dropped (`runs/pilot-01/rejudge-critic_v2/verdicts.jsonl`, `rejudge.py`) |

## Counts per run

| run | accepted | leak-flagged | clean | re-judge rejects | cross-run duplicates | dropped by hand | final |
|---|---:|---:|---:|---:|---:|---:|---:|
| pilot-01 | 169 | 5 | 164 | 3 | 0 | 2 | 159 |
| batch-01 | 658 | 51 | 607 | 0 | 0 | 7 | 600 |
| batch-02 | 822 | 51 | 771 | 0 | 0 | 3 | 768 |
| batch-03 | 961 | 6 | 955 | 0 | 0 | 5 | 950 |
| **total** | 2610 | 113 | 2497 | 3 | 0 | 17 | **2477** |

Dropped by the re-judge (`build.rejudge`; the critic's code and reason):
- `d1.law_securities_market.p00010.791e73.t3.explain_in_context` (explain_in_context): WRONG_ANSWER (critic_v2). The answer claims that these securities confirm the issuer's specific obligations, but the excerpt only says they certify holders' rights and does not say this.
- `d1.law_securities_market.p00010.791e73.t4.define` (define): NOT_SUPPORTED (critic_v2). The answer adds that these securities must be issued in large volumes for mass sale and includes depositary receipts, neither of which is stated in the excerpts or the legal definition.
- `d1.tax_code_2026.p00013.d2858a.t3.passage_question` (passage_question): WRONG_ANSWER (critic_v2). The answer says the excerpt establishes a mandatory special tax on mineral raw material, but excerpt 1 is only the definitions and never mentions any tax; that tax appears only in excerpt 2, which the user did not see.

Cross-run duplicates dropped: none (the earlier example is kept when there is one).

Dropped by hand (`build.drop_ids`):
- `d1.tax_code_2026.p00422.18d277.t2.name_term`: unsupported detail: the owner «нақты құрылтайшы ретінде танылады» (docs/archive/dataset1_reviews/pilot-01.md); dropped by the user's decision of 2026-12-21
- `d1.air_astana_fs_h1_2026.p00046.f95b74.t3.explain_in_context`: misreads кепілдік салымдар as collateral received from counterparties (docs/archive/dataset1_reviews/pilot-01.md); dropped by the user's decision of 2026-12-21
- `d1.law_securities_market.p00003.332b98.t3.explain_in_context`: critical: «дилерлік бағалар» appears only in excerpt 2, which the user does not see (C6, dataset1 audit, audit/AUDIT.md); dropped by the user's decision of 2026-12-21
- `d1.law_securities_market.p00006.8edcf6.t3.passage_question`: major: claims the text requires leverage to be set at issue; the excerpt only defines it (M4, dataset1 audit, audit/AUDIT.md); dropped by the user's decision of 2026-12-21
- `d1.eurasia_insurance_fs_2025.p00068.3f9fc7.t3.passage_question`: critical: contradicts the excerpt (it says profit was kept in capital; the excerpt says dividends of 29,935,830 thousand tenge were paid) (C4, dataset1 audit, audit/AUDIT.md); dropped by the user's decision of 2026-12-21
- `d1.kdif_ar_2024.p00067.d944a6.t3.passage_question`: major: the special reserve and «кепілді өтемді шұғыл» come from excerpt 2, which the user does not see (M6, dataset1 audit, audit/AUDIT.md); dropped by the user's decision of 2026-12-21
- `d1.air_astana_fs_h1_2026.p00009.247729.t1.distinguish`: calls a depositary receipt a derivative (docs/archive/dataset1_reviews/batch-01.md S03); dropped by the user's decision of 2026-12-21
- `d1.eurasia_insurance_fs_2025.p00008.b65b62.t3.passage_question`: critical: excerpt 1 is only statement titles; the question's content comes from excerpt 2 (C3, dataset1 audit, audit/AUDIT.md); dropped by the user's decision of 2026-12-21
- `d1.law_securities_market.p00002.bc3a09.t2.passage_question`: critical: the buyer bank and pledge register appear only in excerpt 2, which the user does not see (C5, dataset1 audit, audit/AUDIT.md); dropped by the user's decision of 2026-12-21
- `d1.kdif_ar_2023.p00056.088f30.t1.distinguish`: neither excerpt uses the first term (docs/archive/dataset1_reviews/batch-02.md S04); dropped by the user's decision of 2026-12-21
- `d1.eurasia_insurance_fs_2025.p00022.4a30ca.t3.passage_question`: not grounded: presents an IFRS 17 choice as a necessity (docs/archive/dataset1_reviews/batch-02.md S19); dropped by the user's decision of 2026-12-21
- `d1.ardfm_ai_finance_2026.p00001.c93b0e.t3.explain_in_context`: major: narrows «модельдік тәуекел» to AI-specific risks (M3, dataset1 audit, audit/AUDIT.md); dropped by the user's decision of 2026-12-21
- `d1.air_astana_fs_h1_2026.p00023.2b477b.t1.distinguish`: borderline leak score (Jaccard 0.2098 with A.halyk_ar_2023.kk.p00322.c1, threshold 0.21): same concept as that Track A item; dropped by the user's decision of 2026-12-21
- `d1.nbk_fsr_2025.p00154.713806.t1.distinguish`: major: calls резервтік активтер mandatory reserves or state funds; contradicts the source and the other examples of the pair (M5, dataset1 audit, audit/AUDIT.md); dropped by the user's decision of 2026-12-21
- `d1.acb_fs_2025.p00140.c470be.t3.explain_in_context`: major: «әлдеқайда төмен болатын еді» is not supported by the excerpt (M2, dataset1 audit, audit/AUDIT.md); dropped by the user's decision of 2026-12-21
- `d1.tax_code_2026.p00273.b011b1.t2.passage_question`: blurs кіріс and пайда («пайда өсімі») (docs/archive/dataset1_reviews/batch-03.md S21); dropped by the user's decision of 2026-12-21
- `d1.tax_code_2026.p00382.64012b.t3.explain_in_context`: critical: misuses the term (a subsoil-use contract called a document for transferring assets between companies) (C7, dataset1 audit, audit/AUDIT.md); dropped by the user's decision of 2026-12-21

Listed in `build.drop_ids` but already left out by an earlier step (the leak check, the re-judge or cross-run dedup):
- `d1.law_banks_2026.p00002.d7bc42.t3.explain_in_context`: major: excerpt 1 defines «банктің ірі қатысушысы», not the term; the answer admits it (M1, dataset1 audit, audit/AUDIT.md); dropped by the user's decision of 2026-12-21
- `d1.tax_code_2026.p00004.14aaba.t2.explain_in_context`: critical: the answer rests on excerpt 2 (credit bureau law), which the user does not see; excerpt 1 lacks the term (C1, dataset1 audit, audit/AUDIT.md); dropped by the user's decision of 2026-12-21
- `d1.tax_code_2026.p00004.14aaba.t3.passage_question`: critical: the question and answer rest on excerpt 2, which the user does not see; excerpt 1 lacks the term (C2, dataset1 audit, audit/AUDIT.md); dropped by the user's decision of 2026-12-21

The fresh leak check disagrees with a run's stored flag for these examples (the fresh check is used):

- `d1.law_banks_2026.p00002.d7bc42.t3.explain_in_context`: stored False, now True (excerpt lacks the term)
- `d1.kmg_ar_2024.p00255.b0b1b4.t3.explain_in_context`: stored False, now True (excerpt lacks the term)
- `d1.tax_code_2026.p00004.14aaba.t2.explain_in_context`: stored False, now True (excerpt lacks the term)
- `d1.tax_code_2026.p00004.14aaba.t3.passage_question`: stored False, now True (excerpt lacks the term)
- `d1.bcc_fs_2024.p00091.f1cd31.t3.passage_question`: stored False, now True (excerpt lacks the term)
- `d1.eurasia_insurance_fs_2025.p00021.f861aa.t3.explain_in_context`: stored False, now True (excerpt lacks the term)
- `d1.tax_code_2026.p00023.4c6c48.t2.explain_in_context`: stored False, now True (excerpt lacks the term)
- `d1.kdif_ar_2021.p00036.ef41be.t3.explain_in_context`: stored False, now True (excerpt lacks the term)
- `d1.kdif_ar_2022.p00012.bff1b5.t3.explain_in_context`: stored False, now True (excerpt lacks the term)
- `d1.kegoc_fs_2024.p00108.ceb203.t2.explain_in_context`: stored False, now True (excerpt lacks the term)
- `d1.kegoc_fs_2024.p00108.ceb203.t3.passage_question`: stored False, now True (excerpt lacks the term)
- `d1.eurasia_insurance_fs_2024.p00014.12060c.t3.explain_in_context`: stored False, now True (excerpt lacks the term)
- `d1.kazakhtelecom_ar_2022.p00078.b1a9a9.t2.explain_in_context`: stored False, now True (excerpt lacks the term)
- `d1.kazakhtelecom_ar_2022.p00078.b1a9a9.t3.passage_question`: stored False, now True (excerpt lacks the term)
- `d1.bcc_fs_2024.p00075.749888.t2.passage_question`: stored False, now True (excerpt lacks the term)
- `d1.law_securities_market.p00010.f03136.t2.passage_question`: stored False, now True (excerpt lacks the term)
- `d1.eurasia_insurance_fs_2024.p00060.3ee6f2.t3.explain_in_context`: stored False, now True (excerpt lacks the term)
- `d1.kmg_ar_2023.p00639.4303f7.t2.explain_in_context`: stored False, now True (excerpt lacks the term)
- `d1.kmg_ar_2023.p00639.4303f7.t3.passage_question`: stored False, now True (excerpt lacks the term)
- `d1.tax_code_2026.p00023.2c5be2.t2.explain_in_context`: stored False, now True (excerpt lacks the term)
- `d1.tax_code_2026.p00023.2c5be2.t3.passage_question`: stored False, now True (excerpt lacks the term)
- `d1.nbk_fsr_2025.p00043.756187.t3.explain_in_context`: stored False, now True (excerpt lacks the term)

## Fields (target 8% to 25% each)

| field | all | share | train | train share | dev | dev share | in target (train) |
|---|---:|---:|---:|---:|---:|---:|---|
| banking | 343 | 13.85% | 326 | 13.84% | 17 | 13.93% | yes |
| insurance | 224 | 9.04% | 213 | 9.04% | 11 | 9.02% | yes |
| capital_markets | 346 | 13.97% | 329 | 13.97% | 17 | 13.93% | yes |
| monetary_macro | 346 | 13.97% | 329 | 13.97% | 17 | 13.93% | yes |
| public_finance_tax | 324 | 13.08% | 308 | 13.08% | 16 | 13.11% | yes |
| pensions_social | 202 | 8.16% | 192 | 8.15% | 10 | 8.20% | yes |
| accounting_ifrs | 349 | 14.09% | 332 | 14.10% | 17 | 13.93% | yes |
| corporate_finance_risk | 343 | 13.85% | 326 | 13.84% | 17 | 13.93% | yes |

## Task types

| task type | examples | share | target |
|---|---:|---:|---:|
| distinguish | 799 | 32.3% | 30% |
| name_term | 526 | 21.2% | 20% |
| explain_in_context | 563 | 22.7% | 25% |
| passage_question | 322 | 13.0% | 15% |
| define | 267 | 10.8% | 10% |

Question forms (share within the task type; pilot-01's writer_v1 had no forms, shown as «none»):

| task type | form | examples | share in type | target |
|---|---|---:|---:|---:|
| distinguish | situation | 377 | 47.2% | 50% |
| distinguish | difference | 191 | 23.9% | 25% |
| distinguish | contrast | 181 | 22.7% | 25% |
| distinguish | none | 50 | 6.3% | |
| name_term | what_called | 124 | 23.6% | 25% |
| name_term | scenario | 124 | 23.6% | 25% |
| name_term | name_it | 123 | 23.4% | 25% |
| name_term | which_term | 124 | 23.6% | 25% |
| name_term | none | 31 | 5.9% | |
| explain_in_context | means | 139 | 24.7% | 25% |
| explain_in_context | sense | 122 | 21.7% | 25% |
| explain_in_context | explain | 133 | 23.6% | 25% |
| explain_in_context | role | 131 | 23.3% | 25% |
| explain_in_context | none | 38 | 6.7% | |
| passage_question | why | 121 | 37.6% | 40% |
| passage_question | consequence | 88 | 27.3% | 30% |
| passage_question | relation | 89 | 27.6% | 30% |
| passage_question | none | 24 | 7.5% | |
| define | what_is | 62 | 23.2% | 25% |
| define | simple | 63 | 23.6% | 25% |
| define | understand | 62 | 23.2% | 25% |
| define | purpose | 64 | 24.0% | 25% |
| define | none | 16 | 6.0% | |

Term origin: legal_definition 307 terms, 823 examples; mined 600 terms, 1654 examples.

## Critic pass rates and code rejects

Pass rate = tasks the critic accepted / tasks it judged (tasks that failed the code checks never reach it). Counted from each run's `examples.jsonl` and `rejected.jsonl`, before the leak filter. A re-judge row counts the run's clean examples (after the leak filter) that the later critic judged again.

| run | prompts | judged | critic rejects | pass rate | code rejects |
|---|---|---:|---:|---:|---:|
| pilot-01 | writer_v1 / critic_v1 | 169 | 0 | 100.0% | 6 |
| pilot-01 re-judge | writer_v1 / critic_v2 | 164 | 3 | 98.2% | |
| batch-01 | writer_v2 / critic_v2 | 681 | 23 | 96.6% | 15 |
| batch-02 | writer_v3 / critic_v2 | 867 | 45 | 94.8% | 12 |
| batch-03 | writer_v3 / critic_v2 | 996 | 35 | 96.5% | 9 |

| task type | judged | critic rejects | pass rate |
|---|---:|---:|---:|
| distinguish | 814 | 9 | 98.9% |
| name_term | 527 | 0 | 100.0% |
| explain_in_context | 689 | 56 | 91.9% |
| passage_question | 411 | 35 | 91.5% |
| define | 272 | 3 | 98.9% |

Code-check reject reasons (all runs):

| reason | count |
|---|---:|
| name_term: the question contains the term | 26 |
| term not in the task | 5 |
| distinguish: term not in the question | 5 |
| distinguish: second term not in the question | 5 |
| answer has N sentences (allowed N-N) | 1 |

## Leak check (merged set)

Every accepted example of the runs (2,610) was checked again against the frozen benchmark with `leak_check.py`; 113 were flagged and left out. Reasons (an example can have more than one):

| reason | examples |
|---|---:|
| excerpt lacks the term | 105 |
| excerpt names an excluded organisation | 6 |
| question + answer Jaccard with a Track A item | 2 |
| word 8-gram shared with a benchmark item | 1 |

Over the 2,477 final examples: char 6-gram Jaccard of question + answer against Track A question + options (threshold 0.21): median 0.064, 95th percentile 0.113, max 0.199. Excerpt against Track A context (885 examples with an excerpt): median 0.036, max 0.089. Largest 13-gram share in a blocklisted document: 0.021 (flag at 0.10).

| id | Jaccard | closest Track A item |
|---|---:|---|
| `d1.eurasia_insurance_fs_2025.p00054.eb9874.t1.distinguish` | 0.1993 | `A.halyk_ar_2023.kk.p00269.c8` |
| `d1.jusan_fs_2024.p00194.285f33.t2.name_term` | 0.1986 | `A.kaztransoil_ar_2023.kk.p00589.c1` |
| `d1.eurasia_insurance_fs_2024.p00049.33106c.t2.name_term` | 0.1943 | `A.halyk_ar_2023.kk.p00322.c1` |
| `d1.eurasia_insurance_fs_2024.p00049.33106c.t3.passage_question` | 0.1942 | `A.halyk_ar_2023.kk.p00322.c1` |
| `d1.vtb_kz_fs_2024.p00067.4f178b.t2.name_term` | 0.1938 | `A.kaztransoil_ar_2023.kk.p00572.c1` |

Threshold calibration: 10 hand rewordings of Track A items (`calibration/track_a_rewordings.jsonl`) score 0.223 to 0.458 against their own item; the final examples score at most 0.199. The midpoint of the gap is 0.21; the threshold in use stays 0.21 (calibrated on pilot-01 and approved 2026-12-19).

**A score under the threshold is not proof of zero leakage**; it only means that no example was close enough to a benchmark item to be flagged.

## Term overlap with Track A (reported only)

59 of 907 dataset1 terms name a Track A `key_terms_kk` entry (same stem or the same content roots); 50 of 145 Track A items have a matching term. Terms are shared on purpose (A1 teaches terminology); the leak check above guards the wording.

## Size

| split | examples | mean words per example | training tokens (chars / 3) |
|---|---:|---:|---:|
| all | 2,477 | 104.3 | 700,961 |
| train | 2,355 | 104.5 | 668,268 |
| dev | 122 | 99.9 | 32,693 |

## Prompt versions and models

| run | writer | critic | writer reasoning |
|---|---|---|---|
| pilot-01 | writer_v1 | critic_v1+critic_v2 | {"effort": "medium"} |
| batch-01 | writer_v2 | critic_v2 | {"effort": "medium"} |
| batch-02 | writer_v3 | critic_v2 | {"effort": "medium"} |
| batch-03 | writer_v3 | critic_v2 | {"effort": "medium"} |

Models: writer `google/gemini-3.1-pro-preview`, critic `anthropic/claude-haiku-5.5`. The miner (`mine_v1`) used `deepseek/deepseek-v4.1-flash`. pilot-01's records predate the `writer_reasoning` field; its value is taken from the run's logged writer requests.

## Spend

OpenRouter's usage.cost summed over each run's paid calls (`llm_calls.jsonl`).

| run | kind | paid calls | spend |
|---|---|---:|---:|
| pilot-01 | in dataset1 | 100 | $1.0024 |
| pilot-01/rejudge-critic_v2 | re-judge of pilot-01 | 50 | $0.0409 |
| batch-01 | in dataset1 | 464 | $4.9283 |
| batch-02 | in dataset1 | 586 | $6.4210 |
| batch-03 | in dataset1 | 670 | $6.8175 |
| mine-01 | term mining | 400 | $0.0800 |
| mine-02 | term mining | 150 | $0.0328 |
| mine-03 | term mining | 125 | $0.0279 |
| audit-screen-01 | audit screen (audit/), not in dataset1 | 908 | $0.2992 |
| effort-low | test run, not in dataset1 | 20 | $0.1849 |
| effort-med | test run, not in dataset1 | 20 | $0.2175 |
| **total** | | 3493 | **$20.05** |

## Size match with dataset2 (for the record)

A1 trains on dataset1, A3 on dataset2. The counts were matched; tokens were not.

| | dataset1 train | dataset2 train | dataset1 dev | dataset2 dev |
|---|---:|---:|---:|---:|
| examples | 2,355 | 2,380 | 122 | 170 |
| mean words per example | 104.5 | 120.9 | 99.9 | 120.8 |
| training tokens (chars / 3) | 668,268 | 605,990 | 32,693 | 43,230 |

Words and characters are counted over the user and assistant turns of `messages` in both datasets.
