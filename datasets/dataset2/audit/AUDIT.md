# dataset2 audit before training (2026-12-21)

A check, not a rewrite: templates, solvers, wording and outputs were not changed. It looked for critical and major problems only, as defined in the brief. The audit code is in this folder (`recompute.py`, `audit.py`), and its tests are in `../../tests/test_dataset2_audit.py`.

## Result in brief

- **Critical: none.** All 2,550 answers match an independent recompute exactly. Every step re-evaluates within its display rounding. Every input in the question equals the stored `params`. The tax and pension constants agree with the 2026 Tax Code and the Social Code. The Track B leak check flags nothing.
- **Major: 2 templates, 60 examples.** In `break_even_units` and `target_profit_units`, the sampled prices and volumes don't fit the scenarios in the wording. Examples: a «шағын цех» (small workshop) with 980 million tenge of fixed costs a month, and a restaurant selling 16,710 set lunches a month at 65,500 tenge each. The arithmetic is right; the scenarios are not realistic. The fixes are proposed below and not applied.
- Minor points (listed, not counted as findings): 7 display ties, and 4 notes at the end.

## Data checked

| Item | Value |
|---|---|
| Build | `uv run python dataset2/generate.py` in a separate worktree of `claude/project-thread-p0pluz` at 0f4795b (30 fills, seed 20261218) |
| SHA-256 | `dataset2.jsonl` b56a95ec1bdadc2d…, `train.jsonl` 41fc2305493b8d89…, `dev.jsonl` fd681719c2fb5c35…: **all three match** "Final statistics" in DESIGN.md |
| Records | 2,550 (2,380 train, 170 dev), 85 templates × 30 fills, 2 dev fills per template |
| 40-fill set for comparison | `generate.py --fills 40` (scratch folder) reproduces `dataset2.jsonl` 6d79af336199c865, as DESIGN.md says |
| Date | 2026-12-21 |
| Tests | `uv run pytest`: 253 passed (229 existing + 24 new) |

## Step 1: independent recompute (`recompute.py`)

`recompute.py` doesn't import `solvers.py`, `generate.py` or `numfmt.py`. It has one formula per template, written from the finance definition and the rule the question states. Where a simulation is the more independent check, it uses one. Loan terms (months to repay, balance after k payments, schedule after a prepayment), pension and deposit balances, and declining-balance depreciation are computed month by month or year by year, not by the closed forms the solvers use. IRR is found by its own bisection. Tax and pension rates are written in the file from the law (`LAW`), not read from `solvers.py`. Inputs are read from each record's `params`. For every placeholder in the record's wording, the shown value must appear in the question as stored. Law constants must appear in the question too, and date text must agree with its day and month params. Answers are rounded half up as the question says and compared with `answer`.

| | Result |
|---|---|
| Templates covered | 85 of 85 |
| Answers matched exactly after rounding | **2,550 of 2,550** |
| Within tolerance but rounding differently | 0 |
| Mismatches | 0 |
| `params` ≠ the numbers printed in the question | 0 |
| `loan_prepay_interest_saved`: simulated schedule length ≠ `m2` stated in the question | 0 of 30 |

A check of the check: perturbing one shown input in 365 records (every 7th) and the stored answer by 3 × tolerance was caught every time. The tests also pin textbook values: IRR (equal flows 23.375%, single flow 10%), annuity payment (2,224.44), annuity solved for n (41 and 60 months), balance after k payments against the PV of the remaining payments, bond price (927.90, and par when coupon = yield), progressive IIT at and above 8,500 MRP, the dividend cap below, at and above 230,000 MRP, Gordon, exact Fisher, payback, SYD and declining balance.

No template rule is ambiguous from its question alone. Each template's rule is fixed by its question (capitalisation, day count, timing, averaging, tax base, rounding of the monthly payment). Step 3 also read every wording of 39 more templates for these words (see below).

## Step 2: consistency checks (`audit.py`)

| Check | Flagged | After reading |
|---|---|---|
| Layout of the solution | 0 | |
| Every number in «Берілгені» is in the question | 0 | Labels (ordinals like «1–3-жылдардың», «1 АЕК =», «1 доллар =», «жылына 12 рет» restating «ай сайын», «мерзімі – 1 жыл» for «бір жылға») are excluded by rule in `label_free()`. Before that rule, 417 lines in 15 templates were flagged; all were such labels. |
| «Жауабы» = `answer_text`, and `answer_text` formats `answer` | 0 | |
| Last step's value rounds to the answer | 7 | All 7 are display ties, minor (M1 below). `net_to_gross_salary` ends with a check step; there the gross step must round to the answer and the check must give back the net. Both hold for all 30. |
| Step arithmetic «a op b = c / ≈ c» | 0 | 10,380 equations found; the 7,620 that are pure arithmetic (numbers, + − × /, powers, %, ln) were re-evaluated. The tolerance is the first-order error from the shown rounding of each operand plus half a unit of the shown result. Steps shown as lists were checked separately: `irr_flows` NPV at the two bracketing rates (and their signs), the `discounted_payback` PV and cumulative lists, and the `simple_payback` cumulative list. 0 off. |
| Rounding sentence matches `round` (or is absent for whole-number answers) | 0 | |
| The question fixes the answer's unit (§3.6) | 0 | |
| Sampled variables inside the declared ranges | 0 | |
| Realism | 3 | All 3 are `cash_conversion_cycle` answers of −15, −19 and −44 days. A negative cycle (payables days above inventory plus receivables days) is realistic, so not a finding. The other realism conditions flag nothing: no negative shown amount; no answer outside its band; discounted and simple payback always within 5 years (and ≥ 2); every loan payment above the first month's interest; DPS ≤ EPS; required return above growth; units ≤ total output; years within the useful life. The checks are coded per template; the break-even scale problem (F1) was found by reading, not by these checks. |
| Tolerance = half a unit of the last digit | 0 | |
| Exact duplicate questions | 0 | |
| Same question in train and dev | 0 | |
| Dev = 2 per template, 30 fills per template | holds for all 85 | |
| Constants | 0 conflicts | `solvers.py` (read as text) = law = what each question states, for VAT 16, CIT 20 and banks 25, IIT 10/15 with 8,500 MRP, dividends 5/15 with 230,000 MRP, simplified 4, property 1.5, pensions 10 and 3.5. Every question whose wording has a rate placeholder prints the law value. No wording hard-codes a rate. The one literal, «× 16 / 116» in `vat_inside_gross_price`, is consistent with 16%. |
| Track B leak check (`leak_check.py --no-report`) | 0 | «No example flagged (2550 questions and 2550 solutions checked)». `report.md` was not rewritten. |

## Step 3: reading

- **Every flagged example:** the 7 display ties and the 3 negative cycles (above).
- **One fill per template outside the 40-fill set.** 645 of the 2,550 questions are new against the 40-fill set, but they come from only 42 templates (the dev draw changed those templates' random stream). The other 43 templates' 30 fills are all in the 40-fill set. So I read one seeded new fill for each of the 42, and one seeded fill (already audited at 40 fills) for each of the 43: 85 examples. They were the question, steps and answer, read in full. Apart from the scale of `break_even_units` (D2-00802) and `target_profit_units` (D2-00837), there were no findings: answers, steps, units and the Kazakh were all right.
- **All three wordings of 20 seeded templates side by side:** `npv_flows_4y`, `annuity_monthly_payment`, `bond_price`, `profitability_index`, `eps_and_payout`, `short_loan_simple_interest`, `deposit_days_30_360`, `interest_coverage`, `mortgage_down_payment`, `nominal_to_effective_rate`, `annuity_overpayment`, `pension_contributions_sum`, `dividend_withholding`, `debt_to_equity_co`, `vat_supply_chain`, `gross_and_operating_margin`, `quick_ratio`, `npv_flows_5y`, `cash_conversion_cycle`, `cit_then_roe`. In each, the three wordings describe the same problem with the same conventions, and the Kazakh is understandable. Terms are used with their right meaning.
- **Beyond the brief:** a script listed the other 65 templates where a convention word (capitalisation, month or quarter, year end, 365/360, nominal, annuity, average, commission, simple interest, exact formula, uniform method, tax) is in some wordings but not others: 39 templates. I read all wordings of the 27 where such a difference could change the answer. Each states the rule its answer depends on, in other words. One harmless difference: `iit_progressive_annual` w2 drops «қоса алғанда» from the threshold. Every fill is above the threshold, so the answer can't depend on it.

The Kazakh was read by me, not by a native speaker; I found nothing hard to understand.

## Confirmed problems

| # | Template | Wording | Fills | Severity | Problem | Evidence |
|---|---|---|---|---|---|---|
| F1 | `break_even_units` | all 3; worst in w0 («Шағын цех қыш ыдыстар», a small pottery workshop) and w2 («Наубайхана … торт», a bakery's cakes) | 30 (dev: D2-00785, D2-00798) | **major** | Unrealistic scenario: fixed costs and break-even volumes far beyond the businesses named. Fixed costs per month are 13–980 million tenge (median 175 million), and the volume is 1,790–37,050 units a month (22 of 30 fills are over 10,000). | D2-00796 (w0): a small pottery workshop, pot at 49,900 tenge, fixed costs 979,972,500 tenge a month, 37,050 pots a month. D2-00783 (w2): a bakery, cake at 42,200 tenge, fixed costs 617,808,000 a month, 36,600 cakes a month. |
| F2 | `target_profit_units` | all 3; worst in w2 («Мейрамхана … кешенді түскі ас», a restaurant's set lunch) and w0 («Жиһаз шеберханасы … орындық», a furniture workshop's chairs) | 30 (dev: D2-00819, D2-00822) | **major** | Same problem. Set-lunch prices of 3,200–65,500 tenge (9 of 10 w2 fills are above 19,000). Up to 33,590 units a month. Profit targets up to 539 million tenge a month. | D2-00813 (w2): a restaurant, lunch at 65,500 tenge, 16,710 lunches a month, profit target 538,855,600 tenge a month. D2-00823 (w0): a furniture workshop, 31,840 chairs a month. |

The w1 wordings of both templates are neutral («Өнім бойынша айлық деректер», «Айлық жоспар»), so any scale is believable there. The problem is that the shared ranges serve all three wordings.

## Proposed fixes (not applied)

| # | Template | Change | Hashes | Counts |
|---|---|---|---|---|
| F1 | `break_even_units` | Narrow the ranges to the scale of a small business: `price` 1,000–25,000 (step 100), `q_t` 100–2,000 (step 10). Fixed costs then stay under about 33 million tenge a month. The wording, solver and checks (`ans == q_t`, integer by construction) stay. If larger firms are wanted, change w0 and w2 to a factory («керамика зауыты», «кондитер фабрикасы») instead. | change: `dataset2.jsonl`, `train.jsonl`, `dev.jsonl` (this template's 30 rows; other templates keep their own random streams) | unchanged: 30 fills, 2 dev |
| F2 | `target_profit_units` | Narrow `price` to 2,000–40,000, `q1` to 50–1,500 and `q2` to 20–1,000. Rewrite w2 to a product that fits that price range, for example a sewing workshop's jacket («тігін цехы … күртеше») instead of a set lunch. A set lunch only fits about 2,500–8,000 tenge, which can't share a range with w0's chairs. The solver and checks stay. | change: all three files (30 rows) | unchanged |
| M1 (optional, minor) | `refinance_saving`, `simple_payback` (2), `quick_ratio`, `pension_fv_monthly`, `present_value_goal`, `deposit_topup_midterm` | 7 records where the last step shows a value that is a tie at the answer's precision, such as «2 651 / 3 175 ≈ 0,8350» and then «Жауабы: 0,83» (true value 0.83496). The answer is right; the display rounding makes it look like round-half-down. Fix in `generate.py`: when a displayed final value is an exact tie at `round` digits but the true value is not, show 2 more decimals in that step. | change: 7 rows (D2-00359, D2-00747, D2-00750, D2-01101, D2-01958, D2-02128, D2-02265) | unchanged |

After F1–F2, `generate.py`, `style.py`, `leak_check.py` (it writes `report.md`) and `pytest` should be run again, and the Final statistics in DESIGN.md updated. `tests/test_dataset2_audit.py` pins the 7 display ties and 3 negative cycles, so those counts change with M1.

## Fixes applied (2026-12-21, after Sultan's decision)

F1, F2 and M1 were applied. F2 uses tighter ranges than proposed above (price 10 000–50 000, `q1` 40–500, `q2` 20–400), because a chair or jacket at 2 000 tenge is not realistic either. Wording 2 of `target_profit_units` is now a sewing workshop's winter jacket. M1 is `tie_safe_digits()` in `generate.py`. 67 rows changed (60 + 7), and no other row. New SHA-256: `dataset2.jsonl` 4e0587b371658d82…, `train.jsonl` 4a0ca9ca901a3c58…, `dev.jsonl` dcd111c56067a384… (in full in `../report.md`). After the fixes: `recompute.py` 2,550 of 2,550 match; `audit.py` flags 0 last-step ties and the same 3 negative cycles; leak check 0 flagged. The minor notes below were left as they are.

## Minor notes (not findings)

- `deposit_required_rate` w0 and `inflation_required_nominal` w0 ask for the rate «кемінде» (at least) and round half up. The rounded rate can be a hair below the true minimum. The grader's tolerance accepts the exact value, so no answer is wrong.
- `eps_and_payout` samples net profit up to 862 billion tenge (median 325 billion; 11 of 30 fills are above 500 billion) for a generic «акционерлік қоғам». Only a few Kazakh companies earn that much. This is unusual but not impossible, so it is left at minor. Narrowing `eps_t` or `shares` would fix it.
- `real_rate` w1 and w2 don't say that a fall is given as a negative number (4 fills have a negative answer: 3 in w1, 1 in w2). w1 gives the formula, and w2 asks «нақты кірістілігі қанша пайыз?» without presupposing a sign, so the answer is still fixed.
- `iit_progressive_annual` always samples income above 8,500 MRP (34–100 million tenge a year), so no fill uses the 10% band alone. This is by design (`checks`).

## Not checked

The legal values were compared with `solvers.py` and the law as I know it, not re-read from the Tax Code and Social Code texts. Those are gitignored, and the brief kept me out of the main checkout. No native-speaker check was done. Of the 85 templates, 38 had their three wordings checked only by the keyword scan, not read in full.
