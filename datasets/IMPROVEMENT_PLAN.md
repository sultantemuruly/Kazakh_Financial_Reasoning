# Dataset improvement plan (v2)

Written 2026-12-27, after the first fine-tuned model was tested on the benchmark, and revised after a review the same day (target, method focus, new test set, optional multiple-choice). It is meant to be enough to continue the work without any other context.

**Decision:** improve both datasets, fine-tune again, then test again. The first version (v1) of the data, adapter and results is kept unchanged.

**Status (2026-12-31):** the v2 calculator `steps` are now converted for **77 of 77 trainable** dataset2 templates (48 previous + 29 new from the review-gated `v2_steps_graph` pipeline; 8 of the 85 held out on purpose and still unconverted) and built into gitignored `dataset2/out/v2/` (2,306 rows: 2,152 train, 154 dev; `LEFT_OUT` unchanged at 4 train ties; details in [dataset2/report_v2.md](dataset2/report_v2.md)). Step 7 is **not** fully done: contrasting question wordings and the ~120 fresh held-out dev questions are still pending. The new 100-question test is frozen. Both small tests are done: the calculator helps raw Qwen (test 1), and training teaches the trained question types very well but makes untrained types worse (test 2). Start with [Next actions](#next-actions).

**Read [V2_CHANGES.md](V2_CHANGES.md) too:** changes approved on 2026-12-28. Where the two files differ, that one applies.

## In short

| What we saw | Cause | What to change |
|---|---|---|
| Terms (Track A) improved by about 9 points, but the model picks answer A too often | dataset1 has no multiple-choice examples (likely cause) | Keep dataset1. The 4-order test already cancels the preference; multiple-choice examples are optional |
| Calculations (Track B) did not improve: the method is often right, the arithmetic wrong | dataset2 solutions jump to results that code computed, so the model learned to guess them | Let a calculator fill in the results, and aim the new data at the method |
| New mistakes: VAT included or not, profit or loss sign, slips in simple sums | Too little contrast in the templates, several operations in one step | Contrasting examples, one operation per step |

## Background

The project adapts language models to financial reasoning in Kazakh. The benchmark is frozen: Track A has 145 multiple-choice questions on terms, Track B has 250 calculation questions. See [CLAUDE.md](../CLAUDE.md) for the project rules and [PLAN.md](PLAN.md) for how training data is kept apart from the benchmark.

| Item | v1 |
|---|---|
| Model | Qwen3-8B, 4-bit, LoRA r=16, alpha 32, learning rate 1e-4, thinking off |
| Adapter | A2 (dataset1 + dataset2), 592 steps = one pass over 4,735 examples |
| dataset1 (terms) | 2,477 examples: 2,355 train, 122 dev |
| dataset2 (calculations) | 2,550 examples from 85 templates: 2,380 train, 170 dev |
| Training | [`training/train_t4.ipynb`](../training/train_t4.ipynb), run `t4_qwen_run1` |
| Test | [`eval/eval_t4.ipynb`](../eval/eval_t4.ipynb), test `qwen_eval1` |

Data hashes are in [dataset1/report.md](dataset1/report.md) and [dataset2/report.md](dataset2/report.md). Checkpoints, adapters and saved answers are on the project owner's Google Drive, in `kazakh_financial_reasoning/runs/` and `evals/`.

## The target

A calculator may help raw Qwen almost as much as the tuned model, so beating the old 40% would prove little about the data. Fixed before any v2 data is built:

- **Main comparison:** v2 with the calculator against **raw Qwen with the same calculator**, on Track B.
- **Success:** the 95% interval of the paired difference is above 0.
- **If not:** report that the calculator raises the score (if it does) and that training on this data adds no measurable gain on calculations. Do not switch to another comparison afterwards.
- **What to expect:** if all arithmetic were perfect, raw would reach roughly 76% and v1 roughly 83% (estimate, see below). With 250 questions a gap of that size may not be clear, so the new data has to improve the method, not only the arithmetic.

## Results of v1

Raw is Qwen without the adapter, tuned is with it. Same prompts and settings for both.

| Test | Raw | Tuned | Tuned minus raw (95% interval) |
|---|---|---|---|
| Track A | 89 of 145 (61.4%) | 100 of 145 (69.0%) | +7.6 (+0.0 to +15.2), p = 0.09 |
| Track A, options in 4 orders | 61.9% | 70.7% | **+8.8 (+3.6 to +14.0)** |
| Track B | 100 of 250 (40.0%) | 101 of 250 (40.4%) | +0.4 (-5.2 to +6.0), p = 1 |

| Track B by difficulty | Questions | Raw | Tuned |
|---|---|---|---|
| Easy | 79 | 57% | 71% |
| Medium | 102 | 32% | 29% |
| Hard | 69 | 32% | 22% |

### Track A: a real but not firm gain

- In the 4-order test every question is asked with the correct answer at A, B, C and D once, so preferring one letter does not help. The gain stayed. This test was added after seeing the first result, and the paper should say so.
- Tuned picks A 36% of the time (raw 23%, no preference would be about 25%).
- The gain is larger where dataset1 taught the term: +17 points (+8 to +28) on the 46 questions whose key term is in its train split, +5 (-1 to +11) on the other 99. The second could be chance.
- Questions never right in any order fell from 32 to 15. Right in at least 3 of 4 orders rose from 84 to 96. Right in all 4 barely moved: 67 to 69.

### Track B: method often right, arithmetic wrong

- In 14 random wrong answers of the tuned model, about 10 had the right method. A larger check agrees: of its 149 wrong answers, **about 70% are arithmetic and 30% method**. Redoing the written sums exactly fixed about 40; of the other 105, 32 were read and 20 had the right method. The reading was done by one LLM reviewer, so this is an estimate.
- The same check on raw Qwen gives a similar picture (30 answers read), plus 11 cut-off answers. This is where the 76% and 83% above come from.
- Question types that usually need powers, such as (1 + i)^n: raw 8 of 98, tuned 3 of 98. All other types: raw 92 of 152, tuned 98 of 152.
- v1 teaches lines like `(1 + 0,01375)^36 ≈ 1,6350`. Code computed that number. A model cannot work it out in one step, so it learned to write a plausible number.
- Tuned answers are less than half as long as raw ones (median about 400 characters against 975), so they show less working.
- Part of the gain on easy questions is only better rounding.
- No scoring errors were found in the near misses that were checked. Raw had 11 cut-off answers, tuned had none.

### What the dev sets told us

- The dataset2 dev loss fell to 0.043 and looked excellent, but it did not predict Track B. Its examples come from the same templates as the training data, and most of their text is easy to predict.
- Solving dev questions was a better signal: 9 of 24 correct (38%) at step 592, close to the 40% on Track B. **Use solved dev questions, not the loss, to judge v2.**

## Rules for this work

1. **Do not change the benchmark**, and do not open its questions or the saved benchmark answers while writing data. Only the leak checks may read them. This file describes the mistakes in general terms on purpose.
2. **Choose everything on dev data.** Run the benchmark once per finished model. Do not try several versions on it and keep the best.
3. **Be open about it:** benchmark results prompted these changes, so v2 is not a blind test. The paper must report v1 and say this, and report the [new test set](#new-calculation-test-set) next to the benchmark.
4. **Keep v1.** Write v2 to new paths (`out/v2/`) and leave the v1 files, hashes and reports as they are. Do not delete `dataset1/runs/`: it is gitignored, was paid for, and exists only on the owner's computer.
5. **Change the data only.** Keep the training settings of v1, otherwise we cannot tell what helped.
6. Code computes every number. Kazakh text follows the [style guide](../docs/kazakh_style_guide.md). Prompts are saved in `docs/prompts/`.
7. **Ask the project owner first** before paid LLM calls (every run needs a spend cap), before generating the full v2 data, and before opening a pull request. The owner runs all training and tests on Colab: do not start them.

## dataset1 v2: multiple-choice examples are optional

Keep all current examples. They are what improved Track A.

**Default: leave multiple-choice examples out.** The 4-order test already cancels the preference for A, and Track A is multiple choice too, so adding them makes it harder to tell learning the terms from learning the format. More terms would probably help more. If terms are added, choose them from the clean corpus only, never by looking at the benchmark or at which questions were wrong.

If the owner wants them anyway, the paper must say that dataset1 v2 also trains the format. In that case, **add** about 400 multiple-choice examples to train (proposed: under 10% of all training data) and about 40 to dev:

- Build them with code from approved `name_term` examples: the question asks for a term, the correct option is `term_kk`, and the three wrong options are other terms from the same `field`. There are 499 such examples in train. No LLM is needed for this step.
- Spread the correct letter evenly over A, B, C and D, overall and within each field, with a fixed seed.
- Make sure only one option is right. Never use terms from the same `terms.same_concept` group or stem key as wrong options, and check a sample by reading. A critic LLM is possible, but it is paid.
- Do not let length give the answer away: the correct option should not usually be the longest or shortest.
- Vary the instruction wording. Do not copy the benchmark prompt in [evaluation.md](../docs/prompts/evaluation.md). End with a line `Жауабы: <letter>`.
- Keep the split by concept: a train term must not be the correct answer in dev.
- Run `dataset1/leak_check.py` on the new examples, options included.

**Done when:** letters are 25% each (within one example), the leak check flags nothing, tests pass, and a sample of 50 has been read with no question that has two right answers.

## dataset2 v2: calculator, method and clearer steps

The calculator takes care of the arithmetic, so what training can still add is the **method**: choosing the right formula, inputs and signs. Section 3 is therefore as important as section 1.

### 1. Calculator (the main change)

The solution contains the calculation, and code fills in the result. Proposed format:

```
3-қадам. Айлық төлем: <calc>2850000*0.01375/(1-1.01375^-36)</calc> = 100902.4903 ≈ 100 902,49 теңге.
```

The model still has to choose the formula and the numbers. That is the financial reasoning we want to test.

- **Inside the tag:** plain numbers with a decimal point and no spaces between digits, `+ - * / ^` and brackets. No variable names.
- **Result:** show enough digits (proposed: 10 significant) for later steps to stay accurate. Answers can be above 100 million tenge and must be right to the whole tenge.
- **One evaluator** in one file, used by the generator, the training checks and the test notebook. It parses the expression itself. Never use Python's `eval` on model output. Limit the length and the size of powers, and return a clear error for bad input.
- **Training:** the model must not learn to guess results. Set the labels of the inserted result to -100 (ignored by the loss), as already done for the question, in `encode()` in `train_t4.ipynb`.
- **Answering:** generate until `</calc>`, compute, insert the result, continue. The inserted text must have the same tokens as in training.
- **IRR** cannot be written as one plain calculation. Decided on 2026-12-28: a function `irr(...)` in the calculator, with IRR questions reported separately.

### 2. Clearer steps

- One operation or one formula per step. Split long chains such as `a − b + c − d`.
- Write numbers into the formula. v1 often shows only symbols, such as `P × i / (1 − (1 + i)^(−n))`.
- Do simple sums with the calculator too.
- Make the final number easy to write. In small test 2 the model sometimes grouped the digits wrongly (`3 685 24` for 368 524). Proposed: write the final answer without spaces between digits.

### 3. Contrasting examples (method)

- **VAT included or not.** In v1, `vat_payable_period`, `vat_supply_chain` and `vat_excess_carry_forward` give every amount without VAT. Only the price templates (`vat_inside_gross_price`, `retail_price_markup_vat`) mention prices that include it. Add wordings for both cases, with a first step that says which case it is.
- **Profit or loss.** First calculate the difference, then state profit or loss from its sign. Small test 2 stated it **before** the calculation, and the model then guessed it wrong. `asset_disposal_result` is already half losses (14 of 28), so more examples alone are unlikely to fix this.
- **Loan types:** annuity and equal-principal loans. Use pairs that differ only in that detail.
- **Compounding periods:** monthly, quarterly and yearly, also in pairs.

New wordings must be written fresh and pass the leak check against Track B (threshold 0.30, no shared 8-word sequences).

### 4. A dev set that measures more

Keep the 170 v1 dev questions for comparison. Also hold out a few whole templates (proposed: 8 of 85, over different areas and difficulties) that never appear in training. They show whether the model can handle a question type it has not seen.

**Done when:** recomputing every `<calc>` gives the shown result and the final answer for all examples; `style.py`, `leak_check.py` and `pytest` pass; the longest example fits the 1,536-token training limit; and about 30 examples have been read.

## New calculation test set

Track B has shaped this plan, so it is no longer a blind test for v2. Write a second, smaller test **before** building the v2 data:

- About 100 questions of **new types**, found neither in Track B nor in dataset2. Code computes every answer, as in Track B.
- Keep it outside `benchmark/`, which does not change (proposed: `eval/calc_test/`). Freeze it with a SHA-256 before the v2 data is written.
- Its question types must not be added to dataset2 v2. Run the leak check in both directions: against Track B and against dataset2.
- Whoever writes it, or the v2 data, must not have the saved benchmark answers open. The review of 2026-12-27 read them, so neither should be written in that session.
- Run it once per finished model: raw and v2 with the calculator, and v1 as it is. Report it next to Track B. With 100 questions only a large difference will be clear.

The held-out dev templates above are a different thing: they are for choosing, this set is for the final result.

## Testing v2 fairly

- **Both models get the calculator**, with the same instructions and worked examples. Raw Qwen has never seen the format, so also report how often each model uses the tag correctly.
- The main result is v2 against raw, both with the calculator (see [The target](#the-target)).
- **Without the calculator is a side result.** Results inside the solutions are masked in training, so v2 never learns to write them and its score may drop sharply. Define the run in advance: the same prompt, nothing is inserted after `</calc>`, and the model continues by itself. Do not read a drop as lost skill.
- Report Track A in the normal order and in 4 orders.
- Use a new `EVAL_NAME`. A test refuses to continue if its settings change, and v1 answers must stay as they are.

**Before the benchmark, check on dev** that v2 beats v1 and raw on solved dataset2 questions, and that it uses the tag correctly almost every time. Here too, raw gets the calculator. If multiple-choice examples were added, also check that it does not prefer one letter. If one of these fails, fix the data first.

## Small tests before building v2

The calculator idea is the largest change and rests on a small sample, so it is tested first. Code: [`experiments/calculator/`](../experiments/calculator/). Test 1 ran a 4-bit Qwen3-8B on an Apple Silicon Mac with MLX (new runs go to Colab), on dataset2 **dev** questions only. The 4-bit format differs from the Colab one, so compare these scores only with each other.

1. **Does a calculator help raw Qwen?** No training. Three versions: the normal prompt, the calculator prompt with the calculator on, and the same prompt with it off (control). Go ahead if the calculator version beats **both** the normal prompt and the calculator-off version by about 10 points or more. Comparing with only one would mix the effect of the calculator with that of the longer prompt. The score with the calculator is also the baseline for small test 2. For v2, measure raw with the calculator again on Colab. If not, read the answers first: wrong method, or wrong use of the calculator?
2. **Can the model learn the format?** Only if test 1 works. Convert about 10 templates, train 100 to 200 steps, and check on dev: correct use of the calculator, and questions solved compared with raw with the calculator.

**Setup of small test 2** (fixed on 2026-12-27, before training). Code: `test2_data.py` (data) and `test2_t4.ipynb` (Colab). `test2.py` is the earlier version for the Mac.

- Ten question types, 40 new examples each, 100 steps of 4. LoRA settings and learning rate as v1. The inserted results are masked. Types were chosen partly because raw Qwen fails them with the calculator, so their v1 dev questions alone would flatter the tuned model: 60 **fresh** questions of these types are asked to both models.
- The 150 dev questions of the other 75 types show whether anything carries over to types that were not trained.
- Both models get the same prompt, worked examples included. In training one prompt in four has them, to save time.
- **Passed if** the tuned model (1) uses the tag in at least 98% of answers with under 1% of calculations rejected (raw: about 2.5%), (2) beats raw on the fresh questions with the 95% interval above 0, and (3) loses no more than 5 points on the types that were not trained.
- **Stopped on 2026-12-27, no result.** Training on the Mac was too slow (step 35 of 100 after 41 minutes). The step 25 checkpoint answered 12 of the 60 fresh questions (9 right), raw none. The test starts again on Colab with the full 100 steps, the same data, questions and rules. Raw has to answer everything again there, because the 4-bit format differs.
- A gain only on trained types means that v2 has to cover many types.

### Result of small test 1 (2026-12-27)

Raw Qwen3-8B (MLX, 4-bit), all 170 dataset2 dev questions:

| Version | Right | Easy (42) | Medium (86) | Hard (42) |
|---|---|---|---|---|
| Calculator on | **84 (49.4%)** | 29 | 46 | 9 |
| Normal prompt | 51 (30.0%) | 23 | 24 | 4 |
| Calculator prompt, calculator off | 37 (21.8%) | 18 | 16 | 3 |

- Calculator on minus normal prompt: **+19.4 points** (95% interval +10.6 to +28.2). Minus calculator off: **+27.6** (+20.6 to +34.7). Intervals resample whole templates, because questions from one template are alike. Both pass the 10-point rule, so **test 2 can go ahead**.
- The control may be a little too low: its prompt tells the model not to calculate by itself. The comparison with the normal prompt does not have this problem.
- With the calculator off, the results the model wrote itself were within 0.1% for 355 of 442 calculations without powers, but only 14 of 91 with powers.
- Raw Qwen used the tag in 169 of 170 answers. 16 of about 640 calculations were rejected, mostly because an equation or variable names were inside the tag.
- Of 16 wrong calculator answers read by one LLM reviewer, 14 used a wrong method and 2 only rounded wrongly. This supports aiming the new data at the method.
- During the run, the calculator rejected expressions that end with a space. This was fixed and the two affected questions were answered again; both stayed wrong.

### Result of small test 2 (2026-12-28)

Qwen3-8B on a Colab T4, 100 steps (32 minutes), loss from 0.64 to 0.001. Both models had the calculator and the same prompt.

| Questions | Raw | Tuned | Tuned minus raw (95% interval) |
|---|---|---|---|
| 60 fresh, the 10 trained types | 20 (33.3%) | **53 (88.3%)** | **+55.0** (+26.7 to +76.7) |
| 150 dev, the 75 untrained types | **84 (56.0%)** | 69 (46.0%) | **-10.0** (-19.3 to -0.7) |

| Rule | Result |
|---|---|
| 1. Tag in at least 98% of answers, under 1% of calculations rejected | Passed: 209 of 210 answers, 7 of 814 calculations (0.86%) |
| 2. Better than raw on the trained types | Passed |
| 3. Loses no more than 5 points on untrained types | **Failed**: lost 10 points (12 questions gained, 27 lost) |

**The test as a whole did not pass**, because all three rules were required.

- **The format works.** Raw had 42 of 637 calculations rejected on the untrained types, tuned 7 of 539.
- **The method can be taught** for types that are in the training data. Seven of ten types went to 6 of 6.
- **It does not carry over.** The tuned model often puts trained recipes on other questions, for example the formula for monthly savings on a single deposit, or gives a ratio as a percentage.
- Of the 7 fresh mistakes, 3 have the wrong sign (`asset_disposal_result`, raw 6 of 6, tuned 3 of 6), 3 have wrongly grouped digits, and 1 a wrong calculation.
- Limits: 10 types only and a very low final loss, so the drop may be smaller with many types. This was not tested. The fresh questions share templates with the training data, so 88% is not a forecast for Track B.

**What it means for v2:** cover all types rather than a few, and judge v2 on the held-out templates against raw with the calculator. A good score on trained types alone proves little.

## Next actions

In this order. Tick them off here as they are finished.

- [x] Train v1 and test it on the benchmark (Qwen)
- [x] Check Track A with options in 4 orders
- [x] Set the target: v2 must beat raw Qwen with the same calculator
- [x] 1. Run small test 1: calculator on 49.4%, normal prompt 30.0%, calculator off 21.8% ([details](#result-of-small-test-1-2026-12-27))
- [x] 2. Run small test 2 on Colab: trained types 33.3% to 88.3%, untrained types 56.0% to 46.0%, so rule 3 failed ([details](#result-of-small-test-2-2026-12-28))
- [x] 3. Owner decided the calculator format, IRR, multiple-choice examples and held-out templates ([decisions](#decisions-and-open-questions))
- [x] 4. Finish the calculator evaluator and its tests: `dataset2/calculator.py`
- [x] 5. Write and freeze the [new calculation test set](#new-calculation-test-set): 100 questions, frozen on 2026-12-28 in commit 37de081
- [x] 6. Convert 3 templates (one loan, one VAT, one ratio) and show the owner about 10 examples
- [ ] 7. After approval, convert all 85 templates, add the contrasting wordings and the held-out dev templates
- [x] 8. Dataset1 multiple-choice examples: left out (decided 2026-12-28)
- [ ] 9. Run all checks, write the v2 reports with counts and SHA-256
- [ ] 10. Update `train_t4.ipynb`: v2 paths, `EXPECTED` row counts and hashes, masked results, a new `RUN_NAME`, a dev check that solves questions with the calculator. Extend `check_train_t4.py`
- [ ] 11. Update `eval_t4.ipynb`: calculator for both models, the new test set, a new `EVAL_NAME`. Extend `check_eval_t4.py` and `docs/prompts/evaluation.md`
- [ ] 12. Owner copies the v2 files to Drive and trains Qwen
- [ ] 13. Compare on dev, then run the benchmark and the new test set once
- [ ] 14. Do the same with KazLLM (`MODEL_KEY = "kazllm"`), on v2 only. It has not been trained yet

## Decisions and open questions

| Question | Answer | Status |
|---|---|---|
| Calculator format | `<calc>...</calc>` as above | Decided 2026-12-28 |
| IRR questions | Add `irr(...)` to the calculator, and report IRR separately because the tool does most of the work | Decided 2026-12-28 |
| Multiple-choice examples in dataset1 | Leave out | Decided 2026-12-28 |
| Question types for the new test set | 20 types, 5 questions each: [v2_types.yaml](v2_types.yaml) | Decided 2026-12-28 |
| Held-out templates | 8 of 85, never used in training: [v2_types.yaml](v2_types.yaml) | Decided 2026-12-28 |
| Adapters A1 (terms only) and A3 (calculations only) | Decide after the v2 result for A2 | Open |

## Practical notes

- Work continues on branch `training-t4-notebook` (draft pull request #7).
- **Never `git add training/train_t4.ipynb` as it is.** The local copy has outputs that contain dataset text. Commit a copy without those outputs and leave the local file alone.
- The same goes for `experiments/calculator/test2_t4.ipynb`: the local copy holds the outputs of small test 2.
- Do not regenerate `eval/eval_t4.ipynb` from scratch: it holds the outputs of the v1 test.
- Checks on a normal computer, no GPU needed: `uv run training/check_train_t4.py` and `uv run eval/check_eval_t4.py`. Data commands are in [README.md](README.md).
- `dataset2/DESIGN.md` and `dataset1/DESIGN.md` describe v1. Add a v2 section to each when it is built.
