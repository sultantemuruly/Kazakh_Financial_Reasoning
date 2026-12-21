# dataset1 audit before training

This audit checks the final dataset1 for critical and major problems. It only reports them and proposes fixes. No example, prompt, threshold or build output was changed, nothing was dropped and nothing was rebuilt.

## Data checked

| | |
|---|---|
| file | `dataset1/out/dataset1.jsonl`, as `build.py` wrote it after the pilot-01 re-judge and rebuild |
| SHA-256 | `631d0f808746b8ae5131db52f3e98e64ec0f74bac9316cac4863ee284ae8e047`, the same as in `report.md` |
| records | 2,515 (2,393 train, 122 dev), 908 terms, runs pilot-01, batch-01, batch-02, batch-03 |
| date | 2026-12-21, branch `claude/project-thread-p0pluz` at 0f4795b |

Tools:
- `audit.py`: step 1 code checks, `show` and the seeded reading lists.
- `screen.py`: the step 2 LLM screen.
- Prompt: `docs/prompts/dataset1/audit_v1.md`.
- Tests: `tests/test_dataset1_audit.py`.

`audit/flags.jsonl`, `audit/reading.json` and `runs/audit-screen-01/` are local output and are not committed.

## Step 1: code checks (no LLM, no network)

`uv run python dataset1/audit/audit.py` took 36 s and wrote 285 flags.

| check | flags | records | what the flags turned out to be |
|---|---:|---:|---|
| schema | 0 | 0 | Keys, types, roles, task fields, id format and term_kk all agree with each other. For every excerpt task, the excerpt shown is exactly the queue's excerpt 1. |
| cut | 0 | 0 | No empty or cut text and no unbalanced «». |
| script | 0 | 0 | No mixed Cyrillic and Latin words and no Russian function words. 35 question-answer pairs contain Latin-only tokens (RASK, KPI, ESG, P&A, ISIN, QR-, CASK). These are minor, terms as the sources write them. |
| sentences | 0 | 0 | Every answer has 1 to 4 sentences. |
| excerpt | 22 | 22 | Excerpt tasks where the term's words never appear together in the shown excerpt. 3 are real problems (listed below). The other 19 are inflected or split phrasings of a term that is present, or minor. |
| split | 1 | 1 | **A real critical problem.** A same_concept group spans train and dev (see C8). |
| dup | 0 | 0 | No exact duplicates. No pair reaches char 6-gram Jaccard 0.45, let alone 0.60. |
| excluded | 60 | 46 | All 60 hits are Social Code text (18 in answers, 32 in excerpts, 10 in questions), so all are exempt. None names an excluded organisation outside the Social Code. |
| leak | 0 | 0 | Highest Jaccard 0.1993 against `A.halyk_ar_2023.kk.p00269.c8`, highest 13-gram document share 0.0209. Both are under the thresholds (0.21 and 0.10). |
| number | 12 | 12 | All 12 are harmless: arithmetic on the question's own figures, textbook figures (1 bps = 0.01%, 25% for a major transaction), or a number written as words in the definition. |
| consistency | 190 | 185 | These are reading lists, not findings: 57 distinguish pairs that appear twice (114 examples) and 19 terms with 4 or more examples, all from pilot-01. |

Dev share per field is 4.8–5.0%. The check also turned up two known weaknesses:
- `leak_check`'s "excerpt lacks the term" test passes an excerpt when the term's words appear anywhere in it, even far apart. The 3 excerpt-task problems below all passed that test.
- The `same_concept` groups miss several spelling variants.

## Step 2: LLM screen

Model `deepseek/deepseek-v4.1-flash` with prompt `audit_v1`, one call per term, cap $1.00. The key had $4.065 left before the run.

- Dry run estimate: $0.53. A 6-term trial cost $0.0021.
- Full run: 908 calls covering 2,515 examples, **$0.2992 spent**.
- Verdicts: 2,381 ok, 132 flags (25 critical, 107 major) and 2 errors ("no verdict": `d1.jusan_fs_2024.p00057.325cb1.t2.name_term` and `.t3.passage_question`; both were read and are fine).
- All 134 non-ok verdicts were read against the definition and every excerpt. **10 were confirmed** (7 critical, 3 major), a precision of 7.6%.
- Most false positives are correct textbook statements: reinsurance, IFRS 17, IAS 23/28, SPO, NBK FX sales, бірыңғай төлем vs бірыңғай жиынтық төлем, and "controlled person >50%" as the definition says. The rest are minor overstatements.
- The screen missed 3 of the 13 confirmed example problems: the law_banks excerpt case, the резервтік активтер contradiction and the kdif_ar_2024 excerpt-2 case.

## Step 3: reading

| list | size | result |
|---|---:|---|
| every step 1 flag (number, excerpt, split) and step 2 non-ok verdict | 34 + 134 | the problems below |
| all examples of the 57 repeated distinguish pairs | 114 | no contradictions; the two examples of each pair agree |
| 40 seeded terms with 4+ examples (19 by term_id, 21 more counting their appearances as second term) | 179 | 1 contradiction (M5) |
| seeded stratified sample: examples in no earlier review, not flagged in step 1 or 2, outside the term groups; 18–19 per field, pilot-01 and excerpt tasks weighted ×2 | 150 | 1 major (M6) |

The sample covered every field at 18 or 19 examples, with 60 from batch-03, 54 from batch-02, 26 from batch-01 and 10 from pilot-01. By task type it had 49 explain_in_context, 40 distinguish, 28 passage_question, 19 name_term and 14 define.

## Confirmed problems

All 13 examples are in train. "Excerpt 1" is the excerpt the user sees; the writer saw every excerpt.

| # | id | sev. | task | field | run | problem and evidence |
|---|---|---|---|---|---|---|
| C1 | `d1.tax_code_2026.p00004.14aaba.t2.explain_in_context` | critical | explain_in_context | public_finance_tax | batch-01 | Term «жеке тұлға». Excerpt 1 holds Tax Code definitions and never uses the term. The answer explains it with «кредиттік тарих субъектісі» and «ақпарат берушілер», which come from excerpt 2 (the credit bureau law). |
| C2 | `d1.tax_code_2026.p00004.14aaba.t3.passage_question` | critical | passage_question | public_finance_tax | batch-01 | Same term and excerpt. The question and answer rest on excerpt 2, which the user never sees. |
| C3 | `d1.eurasia_insurance_fs_2025.p00008.b65b62.t3.passage_question` | critical | passage_question | accounting_ifrs | batch-01 | Excerpt 1 is only a list of statement titles. The question's «негізгі құралдар… алынып тасталды» comes from excerpt 2. |
| C4 | `d1.eurasia_insurance_fs_2025.p00068.3f9fc7.t3.passage_question` | critical | passage_question | accounting_ifrs | batch-01 | Contradicts the excerpt. Excerpt 1 says dividends of 29,935,830 thousand tenge were declared and paid. The question and answer say the bank «таза табысын… капиталда қалдыруды жөн көрген». |
| C5 | `d1.law_securities_market.p00002.bc3a09.t2.passage_question` | critical | passage_question | capital_markets | batch-01 | The buyer bank and the pledge register in the question and answer appear only in excerpt 2. |
| C6 | `d1.law_securities_market.p00003.332b98.t3.explain_in_context` | critical | explain_in_context | capital_markets | batch-01 | The question asks about «дилерлік бағалар» "in this excerpt", and the answer explains their use for fair value. Both appear only in excerpt 2. |
| C7 | `d1.tax_code_2026.p00382.64012b.t3.explain_in_context` | critical | explain_in_context | public_finance_tax | batch-03 | Misuses the term. «өндіру басталғанға дейінгі шығыстары бар келісімшарт» is defined as a subsoil-use contract with pre-production costs. The answer calls it «активтер мен шығыстарды бір компаниядан екіншісіне беруге негіз болатын заңды құжат». |
| C8 | concept «кепілдік берілген өтем» (see below) | critical | — | insurance | batch-01/02 | **One concept in both train and dev.** Dev has term `kdif_ar_2021.p00010.1f73b8` «кепілдік берілген өтем» (3 examples). Train has `kdif_ar_2021.p00026.6f76f6` «кепілді өтем», `kdif_ar_2021.p00031.d04631` «кепілдік берілген өтемді төлеу» and `kdif_ar_2025.p00036.5690bf` «депозиторларға кепілдік берілген өтем». The batch-03 review (§9) said no concept spans both splits; that was wrong. |
| M1 | `d1.law_banks_2026.p00002.d7bc42.t3.explain_in_context` | major | explain_in_context | banking | pilot-01 | Term «банк холдингі». Excerpt 1 defines «банктің ірі қатысушысы». The answer admits it: «Мәтінде тікелей банк холдингі емес…». The answer does not explain the term from the excerpt. |
| M2 | `d1.acb_fs_2025.p00140.c470be.t3.explain_in_context` | major | explain_in_context | accounting_ifrs | batch-03 | «…әлдеқайда төмен болатын еді» is unsupported. The excerpt gives only the cost-model amount (51.266 million) and no comparison. |
| M3 | `d1.ardfm_ai_finance_2026.p00001.c93b0e.t3.explain_in_context` | major | explain_in_context | corporate_finance_risk | batch-02 | Defines «модельдік тәуекел» as AI-specific risks. In the excerpt and in general use it is the risk from any model. |
| M4 | `d1.law_securities_market.p00006.8edcf6.t3.passage_question` | major | passage_question | capital_markets | batch-01 | The question claims the text says leverage must be set when securities are issued. The excerpt only defines «левередж». |
| M5 | `d1.nbk_fsr_2025.p00154.713806.t1.distinguish` | major | distinguish | banking | batch-03 | Contradicts other examples on the same pair. It says резервтік активтер are «Орталық банкте сақталуға тиіс міндетті резервтер немесе мемлекеттік қорлар» that a bank cannot use freely. `nbk_fsr_2025.p00153.9a110c` (dev) and `.99da8d` (train) define them, as the source does, as the bank's actual correspondent-account and cash balances, above the required level. Nothing in this example's excerpts mentions резервтік активтер. |
| M6 | `d1.kdif_ar_2024.p00067.d944a6.t3.passage_question` | major | passage_question | insurance | batch-01 | The question says «Мәтінде айтылғандай… арнайы резерв жеткілікті деңгейде сақталса». Excerpt 1 (a survey on awareness) has neither the special reserve nor «кепілді өтемді шұғыл» from the answer. Both come from excerpt 2 (`kdif_ar_2025.kk.p00058`). |

**More cross-split synonyms (part of C8; the same root cause):**
- dev «депозиттерді долларландыру» (`nbk_ar_2025.p00019.30b250`, 2 examples) vs train «депозиттердің долларлануы» (`kdif_ar_2021.p00023.119057`).
- dev «долларлану деңгейі» (`kdif_ar_2021.p00023.b92e30`, 3 examples) vs train «долларландыру деңгейі» (`kdif_ar_2022.p00010.21a0da`) and «берешекті долларландыру деңгейі». The dev and train distinguish examples ask nearly the same question against «валюта бағамы».
- dev «резервтік активтер» (`nbk_fsr_2025.p00153.9a110c`, 2 examples) vs train «халықаралық резервтік активтер». These are near-synonyms in the NBK sources.

**Known from earlier reviews, not counted again here:**

| review | id | still in the file? |
|---|---|---|
| pilot | `d1.air_astana_fs_h1_2026.p00046.f95b74.t3.explain_in_context` (кепілдік салымдар misread) | yes |
| pilot | `d1.tax_code_2026.p00422.18d277.t2.name_term` | yes |
| batch-01 S03 | `d1.air_astana_fs_h1_2026.p00009.247729.t1.distinguish` (calls a GDR a derivative) | yes |
| batch-01 S14 | `d1.nbk_ar_2025.p00031.d1d6fa.t2.explain_in_context` | no (dropped earlier) |
| batch-02 S04 | `d1.kdif_ar_2023.p00056.088f30.t1.distinguish` | yes |
| batch-02 S19 | `d1.eurasia_insurance_fs_2025.p00022.4a30ca.t3.passage_question` | yes |
| batch-03 S21 | `d1.tax_code_2026.p00273.b011b1.t2.passage_question` | yes |

## Rate in the sample

The sample had **1 critical-or-major problem in 150** (M6). That is 0.67%, with a Wilson 95% CI of 0.12% to 3.68%.

The sample was drawn from the 2,089 examples that no earlier review read, that neither step flagged, and that are outside the term groups. Projected to that pool, this is about 14 problem examples (CI 2 to 77). The weights favour the riskier pilot-01 and excerpt tasks, so this estimate is if anything high.

Adding the 12 confirmed outside the pool and the 6 known ones gives an estimate of roughly **30 problem examples in the whole set (about 1.2%)**. The 95% upper bound is about 95 (3.8%).

## Patterns

1. **The answer rests on excerpt 2 (batch-01).** 6 of the 13 problem examples (C1–C3, C5, C6, M6) are batch-01 excerpt tasks whose question or answer uses facts from an excerpt the user never sees. Two more batch-01 excerpt tasks state things excerpt 1 contradicts (C4) or does not say (M4). batch-01 ran writer_v2, before writer_v3 added the excerpt-1-only rule. batch-01 has 212 excerpt tasks (174 terms), and 8 problems were found among them, so a few more are likely among the ones not read.
2. **The excerpt does not contain the term.** C1, C2 and M1 passed `leak_check` because it looks for each word of the term anywhere in the excerpt. A phrase-window test (`audit.term_phrase_in`) catches them.
3. **Spelling variants split across train and dev.** The `same_concept` groups list some synonyms but not «-ландыру» vs «-лану» or the «кепілді / кепілдік берілген» variants. The build splits by term_id within a group, so variants missing from a group can land in different splits.
4. **The two-term contrast drifts.** M5 is the only contradiction in 293 consistency-read examples. The 57 repeated pairs are consistent.
5. Outside batch-01 the sample is clean: none of the 124 sampled examples from pilot-01, batch-02 and batch-03 had a problem. The problems found outside batch-01 (C7, M1–M3, M5) came from the flagged and term lists, not from the sample.

## Proposed fixes (not applied)

**drop_ids** (add to `config.yaml` `build.drop_ids` with these reasons, then rebuild):

| ids | reason |
|---|---|
| C1, C2, C3, C5, C6, M6 | the answer rests on excerpt 2, which the user does not see |
| C4 | contradicts the excerpt (dividends were paid) |
| C7 | misuses the term |
| M1 | the excerpt does not contain the term |
| M2, M4 | claims the excerpt does not support |
| M3 | wrong scope of the term |
| M5 | contradicts the source and the other examples of the pair |
| the 6 known ids still in the file | already judged wrong in the reviews |

**Split (C8):** do one of the following.
- (a) Extend `same_concept` with the variant groups below, and make build.py's split assign whole groups, so all of a group's terms share a split.
- (b) As a minimal fix, move the 4 dev terms listed above to train: 10 examples.

The variant groups to add:
- «кепілдік берілген өтем / кепілді өтем / кепілдік берілген өтемді төлеу / депозиторларға кепілдік берілген өтем»
- «депозиттердің долларлануы / депозиттерді долларландыру»
- «долларлану деңгейі / долларландыру деңгейі / берешекті долларландыру деңгейі»
- «резервтік активтер / халықаралық резервтік активтер»

**Pipeline changes:**
- In `leak_check`, require the term as a phrase: its words within the word count + 2 tokens, as `term_phrase_in` does.
- Add a writer-side or critic-side check that an excerpt task's answer uses only excerpt 1. writer_v3 already asks for this; a critic_v3 line would enforce it.
- If a re-judge is wanted, a targeted re-judge of batch-01's 212 excerpt tasks (174 calls) with that rule would cost about $0.06 with the miner model, at the screen's measured $0.00033 a call.

**Effect on totals and shares:**

| | total | train | dev | pensions_social train | insurance train | dev share per field |
|---|---:|---:|---:|---:|---:|---|
| now | 2,515 | 2,393 | 122 | 8.02% | 9.15% | 4.8–5.0% |
| drop 13 | 2,502 | 2,380 | 122 | 8.07% | 9.16% | 4.8–5.0% |
| drop 13 + 6 known | 2,496 | 2,374 | 122 | 8.09% | 9.10% | 4.8–5.0% |
| … + move 4 dev terms to train (b) | 2,496 | 2,384 | 112 | 8.05% | 9.19% | insurance 3.5%, monetary_macro 3.4%, banking 4.4%, others 4.8–5.0% |

No problem example is in pensions_social, so the drops raise its share a little (8.02% → 8.09%) and it stays above 8%. With option (b), dev for insurance and monetary_macro falls to about 3.5%. Option (a) refills dev from other groups and keeps it near 5%. No field crosses 8% in any case. accounting_ifrs, which loses 3, stays at 14.0%.

## Applied (2026-12-21, the user's decision)

- All 19 ids (C1–C7, M1–M6 and the 6 known ids) are in `build.drop_ids`, each with its reason.
- `build.py` now splits by concept unit: terms with one stem key or in one `terms.same_concept` group share a split. The split is seeded and stratified by field. `same_concept` gained the dollarization and reserve-asset groups, and «резервтік талаптар / ең төмен резервтік талаптар». A stem sweep of the rebuilt file found that last pair crossing the split.
- `leak_check`'s «excerpt lacks the term» now requires the whole term as a phrase (`common.term_phrase_in`). It flags 22 examples: C1, C2 and M1, plus the 19 other step 1 excerpt flags that this report had called minor. The build leaves all 22 out.
- The rebuild has 2,477 examples (2,355 train, 122 dev). `report.md` and DESIGN.md "Final statistics" have the details.

## Needed outside my files

`.gitignore` should get the line `datasets/dataset1/audit/reading.json`, a local output that was left unstaged. `flags.jsonl` is already ignored by `datasets/**/*.jsonl`.

## Not checked

The following were not checked:
- style and wording;
- the minor Latin-token count;
- the 1,939 examples that are in the sample pool but were not drawn;
- whether textbook statements are current law beyond what the definitions say.
