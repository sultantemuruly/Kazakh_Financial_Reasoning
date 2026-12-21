# dataset1 report

Written by `build.py` from the reviewed runs (`runs/`, gitignored). The outputs `out/dataset1.jsonl`, `out/train.jsonl` and `out/dev.jsonl` are gitignored and rebuilt with the command below.

## Build

| Item | Value |
|---|---|
| Command | `uv run python dataset1/build.py` (from `datasets/`) |
| Seed | 20261218 (split: `seeded(seed, "split", field)`) |
| Versions | Python 3.13.3, uv 0.7.3 (Homebrew 2025-05-07) |
| Code commit | `512b3d01367e0696d3bcf48d7603e38dc68e825e` |
| Runs | pilot-01, batch-01, batch-02, batch-03 |
| Examples | **2,515**: 2,393 train, 122 dev |
| Terms | 908 (860 train, 48 dev) |
| SHA-256 (first 16 hex) | `dataset1.jsonl` 631d0f808746b8ae, `train.jsonl` 9b0a8c10b680d173, `dev.jsonl` f7d6018ee5de2b62 |
| `pytest` | 233 passed, 5 warnings in 10.83s |
| Re-judged | pilot-01 with critic_v2: 166 clean examples judged, 3 rejected and dropped (`runs/pilot-01/rejudge-critic_v2/verdicts.jsonl`, `rejudge.py`) |

## Counts per run

| run | accepted | leak-flagged | clean | re-judge rejects | cross-run duplicates | dropped by hand | final |
|---|---:|---:|---:|---:|---:|---:|---:|
| pilot-01 | 169 | 3 | 166 | 3 | 0 | 0 | 163 |
| batch-01 | 658 | 45 | 613 | 0 | 0 | 0 | 613 |
| batch-02 | 822 | 42 | 780 | 0 | 0 | 0 | 780 |
| batch-03 | 961 | 1 | 960 | 0 | 0 | 1 | 959 |
| **total** | 2610 | 91 | 2519 | 3 | 0 | 1 | **2515** |

Dropped by the re-judge (`build.rejudge`; the critic's code and reason):
- `d1.law_securities_market.p00010.791e73.t3.explain_in_context` (explain_in_context): WRONG_ANSWER (critic_v2). The answer claims that these securities confirm the issuer's specific obligations, but the excerpt only says they certify holders' rights and does not say this.
- `d1.law_securities_market.p00010.791e73.t4.define` (define): NOT_SUPPORTED (critic_v2). The answer adds that these securities must be issued in large volumes for mass sale and includes depositary receipts, neither of which is stated in the excerpts or the legal definition.
- `d1.tax_code_2026.p00013.d2858a.t3.passage_question` (passage_question): WRONG_ANSWER (critic_v2). The answer says the excerpt establishes a mandatory special tax on mineral raw material, but excerpt 1 is only the definitions and never mentions any tax; that tax appears only in excerpt 2, which the user did not see.

Cross-run duplicates dropped: none (the earlier example is kept when there is one).

Dropped by hand (`build.drop_ids`):
- `d1.air_astana_fs_h1_2026.p00023.2b477b.t1.distinguish`: borderline leak score (Jaccard 0.2098 with A.halyk_ar_2023.kk.p00322.c1, threshold 0.21): same concept as that Track A item; dropped by the user's decision of 2026-12-21

The fresh leak check agrees with every run's stored flag.

## Fields (target 8% to 25% each)

| field | all | share | train | train share | dev | dev share | in target (train) |
|---|---:|---:|---:|---:|---:|---:|---|
| banking | 347 | 13.80% | 330 | 13.79% | 17 | 13.93% | yes |
| insurance | 230 | 9.15% | 219 | 9.15% | 11 | 9.02% | yes |
| capital_markets | 351 | 13.96% | 334 | 13.96% | 17 | 13.93% | yes |
| monetary_macro | 348 | 13.84% | 331 | 13.83% | 17 | 13.93% | yes |
| public_finance_tax | 335 | 13.32% | 319 | 13.33% | 16 | 13.11% | yes |
| pensions_social | 202 | 8.03% | 192 | 8.02% | 10 | 8.20% | yes |
| accounting_ifrs | 353 | 14.04% | 336 | 14.04% | 17 | 13.93% | yes |
| corporate_finance_risk | 349 | 13.88% | 332 | 13.87% | 17 | 13.93% | yes |

## Task types

| task type | examples | share | target |
|---|---:|---:|---:|
| distinguish | 802 | 31.9% | 30% |
| name_term | 527 | 21.0% | 20% |
| explain_in_context | 582 | 23.1% | 25% |
| passage_question | 337 | 13.4% | 15% |
| define | 267 | 10.6% | 10% |

Question forms (share within the task type; pilot-01's writer_v1 had no forms, shown as «none»):

| task type | form | examples | share in type | target |
|---|---|---:|---:|---:|
| distinguish | situation | 378 | 47.1% | 50% |
| distinguish | difference | 191 | 23.8% | 25% |
| distinguish | contrast | 183 | 22.8% | 25% |
| distinguish | none | 50 | 6.2% | |
| name_term | what_called | 124 | 23.5% | 25% |
| name_term | scenario | 124 | 23.5% | 25% |
| name_term | name_it | 123 | 23.3% | 25% |
| name_term | which_term | 124 | 23.5% | 25% |
| name_term | none | 32 | 6.1% | |
| explain_in_context | means | 141 | 24.2% | 25% |
| explain_in_context | sense | 131 | 22.5% | 25% |
| explain_in_context | explain | 135 | 23.2% | 25% |
| explain_in_context | role | 134 | 23.0% | 25% |
| explain_in_context | none | 41 | 7.0% | |
| passage_question | why | 129 | 38.3% | 40% |
| passage_question | consequence | 92 | 27.3% | 30% |
| passage_question | relation | 92 | 27.3% | 30% |
| passage_question | none | 24 | 7.1% | |
| define | what_is | 62 | 23.2% | 25% |
| define | simple | 63 | 23.6% | 25% |
| define | understand | 62 | 23.2% | 25% |
| define | purpose | 64 | 24.0% | 25% |
| define | none | 16 | 6.0% | |

Term origin: legal_definition 307 terms, 836 examples; mined 601 terms, 1679 examples.

## Critic pass rates and code rejects

Pass rate = tasks the critic accepted / tasks it judged (tasks that failed the code checks never reach it). Counted from each run's `examples.jsonl` and `rejected.jsonl`, before the leak filter. A re-judge row counts the run's clean examples (after the leak filter) that the later critic judged again.

| run | prompts | judged | critic rejects | pass rate | code rejects |
|---|---|---:|---:|---:|---:|
| pilot-01 | writer_v1 / critic_v1 | 169 | 0 | 100.0% | 6 |
| pilot-01 re-judge | writer_v1 / critic_v2 | 166 | 3 | 98.2% | |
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

Every accepted example of the runs (2,610) was checked again against the frozen benchmark with `leak_check.py`; 91 were flagged and left out. Reasons (an example can have more than one):

| reason | examples |
|---|---:|
| excerpt lacks the term | 83 |
| excerpt names an excluded organisation | 6 |
| question + answer Jaccard with a Track A item | 2 |
| word 8-gram shared with a benchmark item | 1 |

Over the 2,515 final examples: char 6-gram Jaccard of question + answer against Track A question + options (threshold 0.21): median 0.063, 95th percentile 0.113, max 0.199. Excerpt against Track A context (919 examples with an excerpt): median 0.036, max 0.089. Largest 13-gram share in a blocklisted document: 0.021 (flag at 0.10).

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

59 of 908 dataset1 terms name a Track A `key_terms_kk` entry (same stem or the same content roots); 50 of 145 Track A items have a matching term. Terms are shared on purpose (A1 teaches terminology); the leak check above guards the wording.

## Size

| split | examples | mean words per example | training tokens (chars / 3) |
|---|---:|---:|---:|
| all | 2,515 | 105.4 | 719,635 |
| train | 2,393 | 105.8 | 686,923 |
| dev | 122 | 98.2 | 32,712 |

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
| effort-low | test run, not in dataset1 | 20 | $0.1849 |
| effort-med | test run, not in dataset1 | 20 | $0.2175 |
| **total** | | 2585 | **$19.75** |

## Size match with dataset2 (for the record)

A1 trains on dataset1, A3 on dataset2. The counts were matched; tokens were not.

| | dataset1 train | dataset2 train | dataset1 dev | dataset2 dev |
|---|---:|---:|---:|---:|
| examples | 2,393 | 2,380 | 122 | 170 |
| mean words per example | 105.8 | 120.9 | 98.2 | 120.8 |
| training tokens (chars / 3) | 686,923 | 605,990 | 32,712 | 43,230 |

Words and characters are counted over the user and assistant turns of `messages` in both datasets.
