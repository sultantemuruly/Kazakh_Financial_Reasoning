# Changes to the v2 plan

Written 2026-12-28, after a review of small tests 1 and 2, and approved by the project owner. Read [IMPROVEMENT_PLAN.md](IMPROVEMENT_PLAN.md) first: it holds the results, the rules and the order of steps. **Where the two files differ, this one applies.**

| # | Change | Affects step in "Next actions" |
|---|---|---|
| 1 | Fix a rounding bug in the calculator | 4 |
| 2 | Choose the 8 held-out types by whole families, easy ones included | before 6 |
| 3 | Add deposit pairs and "ratio or percentage" pairs; keep simple questions short | 6 and 7 |
| 4 | Compare a halfway and a final version of v2 | 12 and 13 |
| 5 | Stop rule for the held-out types | 13 |
| 6 | What mixed final results mean | 13 |

## Why: where small test 2 lost points

The 150 questions of types that were not trained, both models with the calculator:

| Difficulty | Questions | Raw right | Tuned right |
|---|---|---|---|
| Easy | 42 | 34 | 22 |
| Medium | 76 | 44 | 40 |
| Hard | 32 | 6 | 7 |

Most of the loss is on easy questions, and none of the 10 trained types was easy. Typical mistakes: a ratio multiplied by 100 and given as a percentage, and the monthly-savings formula used for a single deposit. v2 trains easy types too, so the loss may be smaller, but this has not been tested.

## 1. Calculator: no tiny leftovers

`822-476.8-244.4-100.8` gives `-0.000000000000014` instead of `0`, and the model copied such a number into its answer. This is ordinary floating-point noise.

- Fix it where numbers are added or subtracted: if the result is smaller than 1e-14 of the largest number in the whole sum, make it 0 (changed on 2026-12-28 from 1e-12 of the larger of two numbers, which missed `1234567.89-1234567-0.89`). Do not round all small results, because a real one such as `1/10^13` must stay.
- Test both cases, and that the example above shows `0`.
- In `irr(...)` a comma separates the amounts, so a decimal comma there silently changes the question (`irr(-100,5, 60)` is read as three amounts). Training data must use a decimal point. Add a test that the generator never writes a decimal comma inside `<calc>`.
- Make the v2 calculator a **new file** (proposed: `datasets/dataset2/calculator.py`), starting from `experiments/calculator/calculator.py`. Leave `experiments/calculator/` as it is: it belongs to finished tests, and `check_test2_t4.py` requires its calculator to match the copy in the notebook.

## 2. The 8 held-out types

They must be unfamiliar to the model, so a new name is not enough.

- **Whole families.** If a held-out type uses the same formula as a trained one, it is not held out. For example, 3-year NPV is familiar if 4-year NPV is trained, and the quick ratio is close to the current ratio. Hold out all relatives together or choose another type.
- **At least 3 easy types**, and the 8 spread over different areas.
- Choose from templates without a `track_b_family` in dataset2, so that the training data still covers the Track B types as v1 did. This uses only the existing tags. Do not open benchmark questions for it.
- Do not look at how raw or tuned Qwen scored on each type when choosing.
- The approved list is in [v2_types.yaml](v2_types.yaml).
- Fix the list, with a one-line reason for each type, **before** any v2 data is built. The owner approves it.
- Write **about 15 fresh questions per type** (about 120 in total) with code, as for the fresh questions of test 2. Two questions per type are too few.

## 3. More contrasting examples

In addition to section 3 of the plan:

- **Single deposit or monthly deposits.** Pairs with the same goal, rate and term that differ only in how the money is paid in. The first step says which case it is. In test 2 the tuned model used the monthly formula on both single-deposit questions; raw Qwen got both right.
- **Ratio or percentage.** Some results are plain numbers (current ratio, debt to equity, interest coverage), others are percentages (ROE, margins). The solution says which one the question asks for, and multiplies by 100 only for percentages.
- **Simple questions stay simple.** If one calculation answers the question, the solution has one step. Do not add steps to make solutions look alike.

A pair must not include a held-out type. The leak check against Track B applies to all new wordings.

## 4. Halfway and final version

In test 2 the training loss fell from 0.64 to 0.001, a sign that the model memorized the solutions. More training may therefore make v2 worse on other questions.

- Keep the saved checkpoint nearest to half of the steps, and the final one. Compare only these two.
- Ask both the dev questions of the trained types and the held-out questions, with the calculator.
- **Choose** the version with the higher average of the two scores (trained types, held-out types). If they are equal, take the final one.
- Run the benchmark and the new test set on the chosen version only.

The training settings stay as in v1, with one possible exception, the length limit:

**Before training, measure the token lengths with the real calculator prompt included** (added on 2026-12-28). The checks made while the templates are converted count only the question and the solution. No row may be cut off: if the longest one does not fit, raise the 1,536-token limit.

## 5. Stop rule for the held-out types

Compare the chosen version with raw Qwen on the held-out questions, both with the calculator:

| v2 minus raw | What to do |
|---|---|
| Equal or better | Continue |
| Up to 10 points worse | Read the wrong answers, report what went wrong, and let the owner decide |
| More than 10 points worse | Stop. Do not run the benchmark; fix the data first |

Why not stop at any loss: with 8 types the difference can be off by about 20 points either way, even with many questions per type, because types differ a lot. If v2 were exactly as good as raw, "stop if worse" would stop it about half the time. For the same reason, a pass here is not proof that v2 handles new types. Report the difference with its interval, resampling whole types.

This replaces the earlier idea of stopping whenever v2 is worse than raw. The other dev checks in the plan stay.

## 6. What the final results will mean

239 of the 250 Track B questions use a formula type that is also in the training data. A gain on Track B alone therefore does not show financial reasoning in general. Decided before any v2 result is known ("better" means that the 95% interval of v2 minus raw, both with the calculator, is above 0):

| Track B | New 100-question test | What the paper says |
|---|---|---|
| Better | Better | Training helps, also on question types it did not cover |
| Better | No clear difference | v2 learned the trained types; no evidence that it carries over |
| Better | Worse | v2 learned the trained types at the cost of others |
| Not better | Any | The target was missed: the calculator may help, but training on this data adds no measurable gain on Track B |

With 100 questions, only a large difference will be clear on the new test, so "no clear difference" is not proof of no effect.

## Who writes what

The new 100-question test and the v2 data must be written in sessions that have **not** read the saved benchmark answers. This rules out the sessions that analysed the v1 results. Freeze the new test before the v2 data is built.

The new test was frozen on 2026-12-28: 100 questions, SHA-256 of `eval/calc_test/items.jsonl` `6acaa1febf9e3f6b3a556e15c6244dcf2c89e606e809e12cd6a8f5527a9715a0`.

**The session that builds the v2 data must not open `eval/calc_test/`** (decided by the project owner on 2026-12-28). It must be a different session from the one that wrote the new test.

- Do not read, search or print any file in that folder, and do not run its tests or `build.py`: both can print questions.
- Only the leak-check script may read the test. Run it without `--show`; it then prints ids, types and scores, never a question:
  `uv run --project datasets python eval/calc_test/check_leaks.py --rows <v2 file>.jsonl`
- If it flags something, reword the v2 text, not the test. If you cannot find the cause without seeing the question, ask the project owner.
- If the session has opened the folder by accident, say so and stop.
