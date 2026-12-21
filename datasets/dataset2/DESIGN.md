# dataset2 design: worked reasoning templates

This file records how dataset2, the worked-reasoning data for adapters A2 and A3 (see [../PLAN.md](../PLAN.md)), is built. It was written as a proposal on 2026-12-17 and revised the same day to cover Track B's question types. The templates were built on 2026-12-18; [Build status](#build-status-2026-12-18) below records what was built and where it differs from the proposal. The Kazakh wording was drafted by Claude and reviewed by an LLM, not by a native speaker (see [Checks](#checks) §4 and [review/README.md](review/README.md)).

## Approach

dataset2 is built the way Track B was built, but from new templates: Python templates with sampled numbers, and code that computes every answer **and every intermediate step**. There is no LLM generation loop. Each example is a Kazakh question and a Kazakh step-by-step solution ending in the answer.

Rules that apply to every template:

- **Written fresh.** The templates are not copied or adapted from `benchmark/track_b/`. I read Track B only to list what to avoid. Sharing a formula type is allowed, because that is the skill being trained. Sharing surface text is a leak.
- **Kazakh only**, following [docs/kazakh_style_guide.md](../../docs/kazakh_style_guide.md): §2 terms, §3 grammar (no case suffix on a bare number), §5 precision (state annual, nominal, capitalisation, timing, tax rates), §5.5 rounding (round half up, final answer only) and the four fixed rounding sentences of §3.6.
- **Code computes everything.** No number in a question, step or answer is written by hand or taken from an LLM.
- **Real figures only from the clean pool** (`datasets/sources/sources.yaml`, for example KEGOC, KMG, BCC, KDIF, Baiterek, Air Astana, Kazakhtelecom, Eurasia Insurance), each with its document and page. No figures from Otbasy Bank, Halyk Bank, KazTransOil or ENPF in any year.
- **Current Kazakhstan values**: tenge, VAT 16% (2026 Tax Code), rates near the NBK base rate. Tax rates and thresholds are taken from the 2026 Tax Code in the clean pool and cited in the code, as Track B does.

## Proposed templates

85 templates in two groups, and every example carries a `skill` tag so results can be reported separately:

- **seen** (42 templates): the same question types as Track B (ROE, NIM, annuity payment, NPV, IRR, current ratio, VAT, CIT, depreciation, pensions and so on). This follows the usual split, as in GSM8K or MATH: training and test share skills, and only the items differ. Each template is written fresh, with its own scenario, sentence structure, companies and number ranges, and must pass the leak check.
- **new** (43 templates): question types Track B does not ask. 12 of them reuse a Track B formula but ask for a different unknown or add a step; these also carry `kind: variant` and `track_b_family`, so the analysis can group them either way.

## Group 1: seen skills (Track B question types, written fresh)

Real figures for the banking and company templates come from clean issuers (BCC, Jusan, Eurasian Bank, VTB Kazakhstan, ACB, KHC, KEGOC, KMG, Kazakhtelecom, Air Astana). Difficulty follows the matching Track B type.

| Area | Templates |
|---|---|
| Banking (6) | `bank_roe_avg_equity`, `bank_roa`, `bank_capital_adequacy`, `bank_loan_to_deposit`, `bank_nim`, `bank_profit_then_roe` (net profit from income lines, then ROE) |
| Loans (5) | `annuity_monthly_payment`, `annuity_overpayment` (total interest), `refinance_saving`, `differentiated_payment_month_k`, `nominal_to_effective_rate` |
| Investment and company ratios (9) | `npv_flows_3y`, `npv_flows_4y`, `npv_flows_5y`, `irr_flows`, `simple_payback`, `current_ratio_co`, `debt_to_equity_co`, `ebitda_margin_co`, `npv_from_revenue_costs` (cash flows derived first) |
| Taxes (7) | `vat_inside_gross_price`, `cit_from_taxable_income`, `vat_payable_period`, `salary_iit_after_pension`, `vat_supply_chain`, `cit_after_depreciation`, `cit_then_roe` |
| Depreciation (4) | `sl_annual_dep`, `db_dep_year_k`, `sl_book_value`, `asset_disposal_result` |
| Pensions (5) | `pension_contributions_sum`, `pension_balance_growth`, `pension_fv_monthly`, `pension_fv_with_balance`, `pension_real_value` |
| Personal finance (6) | `compound_growth`, `present_value_goal`, `compound_minus_simple`, `real_rate`, `deposit_purchasing_power`, `monthly_saving_for_goal` |

Pensions are covered with the contribution rates of the Social Code, which is in the clean pool. No ENPF report figures or ENPF wording are used, so the scenarios are a worker, an employer or a household planning savings, not the fund's results.

Seen-skill templates are the ones most likely to be flagged by the char 6-gram check, because the same quantities need some of the same nouns. To keep them apart from Track B they use other scenarios (for example a family, a farm or a regional company instead of a bank's annual figures), give inputs as a short list or table where Track B uses a sentence, and change the order of facts. A flagged wording is rewritten, never kept.

## Group 2: new skills

In the Kind column, "variant" means the formula family appears in Track B but the template asks a different unknown or adds a step, and "new" means Track B has no item of that kind. All of them are tagged `skill: new`.

### Loans (household and SME)

| id | Skill | Difficulty | Kind |
|---|---|---|---|
| `loan_affordable_principal` | Largest loan for a monthly payment the borrower can afford (annuity solved for the principal) | medium | variant |
| `loan_months_to_repay` | Number of full monthly payments needed at a fixed payment (annuity solved for n, integer by construction) | hard | variant |
| `loan_outstanding_after_k` | Unpaid principal after k annuity payments | hard | variant |
| `loan_prepay_interest_saved` | Interest saved by a partial early repayment that shortens the term | hard | new |
| `mortgage_down_payment` | Down payment from price and share, then the monthly annuity payment on the rest | hard | variant |
| `short_loan_simple_interest` | Interest on a short loan for a number of days (actual/365) | easy | new |

### Deposits and savings

| id | Skill | Difficulty | Kind |
|---|---|---|---|
| `deposit_topup_midterm` | Balance of a capitalised deposit with a top-up part-way through | hard | new |
| `deposit_days_30_360` | Interest for a number of days under a 30/360 convention | easy | new |
| `deposit_required_rate` | Annual rate needed to grow a sum to a goal in n years | medium | variant |
| `deposit_years_to_goal` | Whole years until a deposit reaches a goal (integer by construction) | medium | variant |
| `deposit_offer_compare` | Difference in tenge after one year between two offers with different capitalisation | medium | variant |
| `inflation_required_nominal` | Nominal rate needed to keep a target real return | easy | variant |
| `fx_round_trip_loss` | Loss from buying and later selling currency at exchange-office buy and sell rates | easy | new |

### Taxes (2026 Tax Code)

| id | Skill | Difficulty | Kind |
|---|---|---|---|
| `iit_progressive_annual` | Annual IIT with the 10% rate up to the threshold and the higher rate above it | medium | new |
| `net_to_gross_salary` | Gross salary that gives a target net salary after pension contributions and IIT | hard | variant |
| `simplified_regime_tax` | Tax under the simplified declaration regime from half-year income | easy | new |
| `retail_price_markup_vat` | Retail price from cost, markup and VAT | medium | new |
| `vat_excess_carry_forward` | VAT result when input VAT exceeds output VAT over two periods | hard | variant |
| `property_tax_avg_value` | Corporate property tax on the average annual book value after depreciation | hard | new |
| `dividend_withholding` | Net dividend to a shareholder after withholding tax (built as: the year's IIT on dividends with the 230,000 MRP cap, see Build status) | easy | new |

The exact rates and thresholds (IIT threshold and higher rate, simplified-regime rate, property tax rate, dividend rate, MRP for 2026) are read from the 2026 Tax Code before the template is built. A template is dropped if its rule is not clear in the code.

### Company analysis (figures from clean issuers)

| id | Skill | Difficulty | Kind |
|---|---|---|---|
| `gross_and_operating_margin` | Gross margin, then operating margin, from an income statement | medium | new |
| `quick_ratio` | Quick ratio (current assets less inventories, over current liabilities) | easy | new |
| `interest_coverage` | Operating profit over interest expense | easy | new |
| `receivable_days` | Average receivables, then days sales outstanding | medium | new |
| `cash_conversion_cycle` | Inventory days plus receivable days minus payable days | hard | new |
| `eps_and_payout` | Earnings per share, then the dividend payout ratio | medium | new |
| `pe_and_dividend_yield` | P/E and dividend yield from the share price | easy | new |
| `revenue_growth_pp` | Year-on-year revenue growth, and the change in margin in percentage points | medium | new |

### Investment decisions

| id | Skill | Difficulty | Kind |
|---|---|---|---|
| `break_even_units` | Break-even volume from price, variable cost and fixed costs (integer by construction) | medium | new |
| `target_profit_units` | Volume needed for a target profit | medium | new |
| `profitability_index` | PV of given cash flows over the investment | medium | variant |
| `discounted_payback` | Year in which discounted cash flows cover the investment | hard | variant |
| `wacc` | Weighted average cost of capital with the after-tax cost of debt | medium | new |
| `gordon_share_value` | Share value from next dividend, required return and growth | medium | new |

### Securities

| id | Skill | Difficulty | Kind |
|---|---|---|---|
| `bond_price` | Price of a coupon bond from its yield (annual coupons) | medium | new |
| `bond_current_yield` | Current yield from coupon and market price | easy | new |
| `bond_accrued_coupon` | Accrued coupon on a sale date between coupon dates (30/360) | medium | new |

### Depreciation

| id | Skill | Difficulty | Kind |
|---|---|---|---|
| `units_of_production_dep` | Depreciation for a year by units of output | medium | new |
| `sum_of_years_dep` | Depreciation in year k by the sum-of-years method | medium | new |

### Banking and insurance

| id | Skill | Difficulty | Kind |
|---|---|---|---|
| `cost_to_income` | Bank cost-to-income ratio from operating income lines | easy | new |
| `npl_and_coverage` | NPL share of the loan book, then provision coverage of NPLs | medium | new |
| `insurance_combined_ratio` | Loss ratio, expense ratio and combined ratio of an insurer | medium | new |

Pensions also get one new template if the Social Code rule is clear: `employer_pension_contribution`, the employer's contribution on a salary, then the total sent to the worker's account.

Difficulty mix of group 2: 11 easy, 21 medium, 10 hard (plus the pension one, easy), following §6 of the style guide (hard means two or more dependent steps).

## Counts

- 3 wordings per template, each describing exactly the same problem (§4 rule 1), with different scenarios and sentence order.
- 30 fills per template, so **2,550 examples** (1,260 seen and 1,290 new), about the same size as dataset1 (2,477 after the pilot-01 re-judge and the audit fixes). Planned as about 40 fills (3,400 examples); cut to 30 on 2026-12-21 to match dataset1's final size.
- Variables are sampled with constraints between them (§4 rule 3), for example the payment is always above the first month's interest, and break-even volumes are whole numbers.
- 2 fills per template are held back as a dev set for watching training loss (170 examples: 5% at the planned 40 fills, 6.7% at 30). The split is by fill, so every template appears in both parts.

## Worked-step format

The question is the user turn. The solution is the assistant turn, in three fixed parts:

1. **Берілгені:** the inputs, one per line, in the order the question gives them.
2. **Шешуі:** numbered steps «1-қадам.», «2-қадам.» … Each step names the quantity, gives the formula in words, substitutes the numbers and gives the result with its unit.
3. **Жауабы:** one line with the final answer, rounded as the question asks, with its unit.

Display rules: intermediate values are shown rounded (whole tenge for money, 4 decimals for factors, 2 for percentages) and marked with «≈» when rounded, but every step is computed at full precision, so the final answer is exact. The text of each step comes from a short per-template list of step phrases, filled by code from the solver's step values. Steps are not generated by an LLM.

Example, `deposit_topup_midterm`, hard (numbers computed by Python):

> Салымшы депозитке 2 000 000 теңге салды. Жылдық номиналды мөлшерлеме – 14%, сыйақы ай сайын капиталдандырылады. 6 айдан кейін ол шотқа тағы 500 000 теңге қосты. Салым ашылғаннан кейін 12 ай өткенде шоттағы сома қанша теңгені құрайды? Жауапты бүтін санға дейін дөңгелектеңіз.

> **Берілгені:**
> - бастапқы салым – 2 000 000 теңге;
> - жылдық номиналды мөлшерлеме – 14%, ай сайын капиталдандырылады;
> - 6 айдан кейінгі толықтыру – 500 000 теңге;
> - салым мерзімі – 12 ай.
>
> **Шешуі:**
> 1-қадам. Айлық мөлшерлеме: 14% / 12 ≈ 1,1667% (0,011667).
> 2-қадам. Алғашқы 6 айдан кейінгі сома: 2 000 000 × (1 + 0,011667)⁶ ≈ 2 144 147 теңге.
> 3-қадам. Толықтырудан кейінгі сома: 2 144 147 + 500 000 = 2 644 147 теңге.
> 4-қадам. Қалған 6 айдан кейінгі сома: 2 644 147 × (1 + 0,011667)⁶ ≈ 2 834 721 теңге.
>
> **Жауабы:** 2 834 721 теңге.

The Kazakh in this file is a draft. The built wording is in `templates_kk.yaml` and is reviewed by an LLM.

## Checks

Every template must pass all of these before it is used:

1. **Answer checks (code).** Tests recompute each solver with an independent formula or a known textbook value, render every template at the min, middle and max of its grid, and check that the steps add up to the final answer.
2. **Style checks (code).** The automatic checks of style guide §8: no Latin letters in Cyrillic words, no case suffix on a bare number, the rounding sentence matches `round`, the question ending matches the unit.
3. **Leak check against Track B**, as calibrated on 2026-12-17:
   - normalise the text: lowercase, strip punctuation, numbers to a placeholder, and remove the rounding sentence;
   - flag any word 8-gram shared with a Track B item, except 8-grams that occur in two or more Track B templates;
   - flag a char 6-gram Jaccard similarity of 0.30 or more with any Track B item or template.

   The check runs on the question and on the solution text, for several fills of each wording. Any flagged wording is rewritten and checked again. The report lists the highest score per template, with seen and new templates shown separately.
4. **Language review.** The wording is reviewed by an LLM for grammar, terms and naturalness, using a prompt saved under [`docs/prompts/`](../../docs/prompts/) with a version header. Fixes go back into the template file, and the checks above run again.

## Files

- `templates_kk.yaml`: all Kazakh wording, given lines and step phrases, with variable ranges, checks, difficulty, `skill`, `kind` and `track_b_family`, in one file for one-pass review.
- `solvers.py`: one function per template returning the answer and named step values. Tax and pension rates are module constants with the article they come from.
- `numfmt.py`: round half up (§5.5) and number formatting (§3.2).
- `generate.py`: fixed-seed rendering (seed 20261218, 30 fills per template, 2 of them dev) to `out/dataset2.jsonl`, `out/train.jsonl` and `out/dev.jsonl` (gitignored). Each record has `question`, `solution`, `messages` (user/assistant), `answer`, `answer_text`, `unit`, `round`, `tolerance`, `template_id`, `wording`, `fill`, `split`, `area`, `skill` (seen or new), `kind` (seen, new or variant), `track_b_family`, `difficulty`, `params`, `steps` and `source`.
- `style.py`: the automatic checks of style guide §8 (errors and warnings).
- `leak_check.py`: the Track B leak check; writes the committed `report.md` (counts per area and the highest score per template).
- `../tests/test_dataset2.py`: solver, rounding, rendering, style and leak-check tests.

Rebuild and check, from `datasets/`:

```bash
uv run python dataset2/generate.py      # out/dataset2.jsonl, train.jsonl, dev.jsonl
uv run python dataset2/style.py         # style errors fail, warnings are listed
uv run python dataset2/leak_check.py    # writes report.md; exits 1 if anything is flagged
uv run pytest tests/test_dataset2.py
```

## Build status (2026-12-18; trimmed 2026-12-21)

Built: all 85 templates (42 seen, 43 new, of which 12 variant), 3 wordings each, 2,550 examples (2,380 train, 170 dev) since 2026-12-21; 3,400 (3,230 train, 170 dev) before. Nothing was dropped. The leak check flags nothing; see [report.md](report.md) for the scores.

| Area | seen | new | total |
|---|---|---|---|
| banking_insurance | 6 | 3 | 9 |
| loans | 5 | 6 | 11 |
| investment | 6 | 6 | 12 |
| company | 3 | 8 | 11 |
| taxes | 7 | 7 | 14 |
| depreciation | 4 | 2 | 6 |
| pensions | 5 | 1 | 6 |
| personal_finance (deposits, savings, inflation, FX) | 6 | 7 | 13 |
| securities | 0 | 3 | 3 |
| **total** | **42** | **43** | **85** |

Difficulty: seen 11 easy, 20 medium, 11 hard; new 10 easy, 23 medium, 10 hard.

Where the build differs from the proposal:

- **No real issuer figures.** `real_data.yaml` was not built. Every number in every template is sampled, and no company, bank or fund is named. The company-analysis templates use sampled statements in realistic ranges. So there are no Otbasy Bank, Halyk Bank, KazTransOil or ENPF figures, nor any other issuer's.
- **MRP is stated in each question.** The 2026 tenge value of the АЕК is not in any clean source. `iit_progressive_annual` and `dividend_withholding` state the value to use in the question («АЕК-ті … теңге деп алыңыз»), sampled between 3,900 and 4,600 tenge, so every answer is self-contained whatever the official figure is. The thresholds and rates come from the Tax Code (Art. 363).
- **`dividend_withholding` applies the full dividend scale.** The proposal had a flat withholding rate; the built template asks for the year's IIT on dividends with the Art. 363 sub.3 scale: 5% up to 230,000 MRP inclusive and 15% on the excess. The template states the MRP, and the dividend amounts are sampled so that about half the fills cross the cap. It asks for the annual tax rather than the amount withheld at source, because dividends above the cap are declared by the individual (kk p. 549). It is `medium`, not `easy`. The id is kept for traceability.
- **`interest_coverage`** is tagged `new` as proposed, but Track B has an `interest_coverage` template (2 items). It keeps `skill: new` and records `track_b_family: interest_coverage`, so it can be moved to the seen group when results are reported.
- **`pe_and_dividend_yield`** is a chain (EPS, then price = P/E × EPS, then dividend yield), so it is `medium`, not `easy`.
- **`revenue_growth_pp`** asks only for the change in net margin in percentage points; the growth rate is not a separate answer.
- **Display.** A step shows «=» only when the value is exact at the decimals shown and every number shown before it in that sentence is exact; otherwise «≈». Before the single half-up rounding, float values are snapped to 9 decimals, so an exact tie such as 8,605% rounds to 8,61%. (`benchmark/track_b/numfmt.py` does not snap; the frozen benchmark was not changed.)
- **Social Code extract.** `datasets/extract/out/social_code/kk.md` stops at Art. 208, so the pension articles (249, 251) were read from the raw source `datasets/sources/raw/social_code/kk.json`. The extractor bug is not fixed here.

Where the build differs from the v1 build prompt ([`docs/prompts/dataset2_build.md`](../../docs/prompts/dataset2_build.md)). The build session received v2 of that prompt, a shorter restatement without v1's "Corrections to DESIGN.md", and these differences were then agreed:

- `employer_pension_contribution` is kept. v1 dropped it because the extracted Social Code text stops at Art. 208; the full text gives the 3.5% rate in Art. 251 p.1.
- `iit_progressive_annual` and `dividend_withholding` are enabled, with the MRP stated in each question, instead of waiting for a checked `MRP_2026` constant.
- No `real_data.yaml` (see above).
- The leak-check script is `leak_check.py`, not `leakcheck.py`.
- Record format: `answer` is the rounded number and `answer_text` the formatted answer with its unit (v1 had `answer` as text and `answer_numeric`); `steps` is a dict of named values, not a list; the question and solution are also stored as `question` and `solution` next to `messages`.
- Reproducibility is tested by running `generate.py` twice, with different hash seeds, and comparing the three output files byte for byte.

Sources for the rates (Tax Code 2026 and Social Code, in the clean pool; articles also cited in `solvers.py`): VAT 16% (Tax Code Art. 503 p.1); excess VAT carried to later payments (Art. 502 p.3, Art. 510 p.1); CIT 20%, banks 25% (Art. 357 p.2); IIT 10% up to 8,500 MRP and 15% above (Art. 363 sub.1; the 15% rate is read from the English table because the Kazakh table lost its rate column); dividends 5% up to 230,000 MRP and 15% above (Art. 363 sub.3; the 15% row is read from the English table because the Kazakh table is cut off); simplified declaration 4% of income per half-year (Art. 726, Art. 722 p.3); property tax 1.5% of the average annual book value over 13 dates (Art. 592 p.1, Art. 591 p.3); worker pension contributions 10% (Social Code Art. 249 p.1 sub.1); employer contributions 3.5% in 2026 (Art. 251 p.1).

Language: the wording follows the style guide and passes `style.py` with no errors or warnings. It was written by Claude and has not been checked by a native speaker. Round 1 of the LLM review ([`docs/prompts/dataset2_language_review.md`](../../docs/prompts/dataset2_language_review.md), v2) covered all 85 templates and was applied on 2026-12-18; [review/README.md](review/README.md) lists what was applied and skipped. Generation, style, leak check and tests were run again afterwards.

### Final statistics (2026-12-21)

Recorded after the terminology decisions (style guide §2.1 straight-line method, §2.5 earned premiums) and the sanity-check fixes below, from `datasets/` with `uv run`. **On 2026-12-21 the count was cut from 40 to 30 fills per template to match dataset1's size** (2,477 examples, 2,355 train, after the pilot-01 re-judge and the audit fixes); templates, solvers, wording and the seed did not change. The 30-fill set is not simply the first 30 fills of the old one, because the dev draw shares each template's random stream: 1,905 of its 2,550 questions are also in the 40-fill set, and the rest are new fills from the same ranges. `generate.py --fills 40` reproduced the old files byte for byte until the audit fixes below; since then the 60 rows of `break_even_units` and `target_profit_units` and a few display ties differ. The 2026-12-18 figures at 40 fills were 3,400 examples (3,230 train, 170 dev), hashes `dataset2.jsonl` 6d79af336199c865, `train.jsonl` d7327663297fbe30, `dev.jsonl` 41b8df535591b58c.

| Item | Value |
|---|---|
| Command | `python dataset2/generate.py` (defaults: 30 fills per template, 2 of them dev, seed 20261218; Python 3.13, uv 0.11) |
| Templates | 85: 42 seen, 43 new (12 of them variants) |
| Examples | 2,550: 2,380 train, 170 dev |
| By skill | seen 1,260, new 1,290 |
| By difficulty | easy 630, medium 1,290, hard 630 |
| By area | taxes 420, personal_finance 390, investment 360, loans 330, company 330, banking_insurance 270, depreciation 180, pensions 180, securities 90 |
| SHA-256 (first 16 hex) | `dataset2.jsonl` 4e0587b371658d82, `train.jsonl` 4a0ca9ca901a3c58, `dev.jsonl` dcd111c56067a384 (after the audit fixes of 2026-12-21; full hashes in [report.md](report.md)). Before them: b56a95ec1bdadc2d, 41fc2305493b8d89, fd681719c2fb5c35 |
| `style.py` | 0 errors, 0 warnings |
| `leak_check.py` | 0 of 2,550 questions and 0 of 2,550 solutions flagged; 0 shared word 8-grams |
| Highest char 6-gram Jaccard | question 0.299 (`bank_roe_avg_equity` vs B-0007), solution 0.261 (`bank_profit_then_roe`): unchanged by the trim |
| `pytest` | 267 passed (whole `datasets/` suite, after the audit fixes, 2026-12-21; `tests/test_dataset2.py` alone: 132) |

Audit fixes (2026-12-21). The pre-training audit ([audit/AUDIT.md](audit/AUDIT.md)) found no critical problems and two major ones. Both are fixed, and the counts, seed and fills (30) are unchanged:

- `break_even_units`: the ranges were far beyond the businesses named (a small pottery workshop with up to 980 million tenge of fixed costs a month). Now `price` is 2 000–20 000 tenge and the volume is 100–1 500 a month; fixed costs are 0.5–11.9 million tenge a month in the built set.
- `target_profit_units`: the same problem (a restaurant selling 16 710 set lunches a month at 65 500 tenge each). Now `price` is 10 000–50 000 tenge, `q1` is 40–500 and `q2` is 20–400 (130–870 units a month in the built set). Wording 2 now describes a sewing workshop selling winter jackets instead of a restaurant's set lunch.
- Display ties (minor): when a step shows the unrounded answer and its displayed decimals would make a tie that rounds the other way (for example «≈ 0,8350» before «Жауабы: 0,83»), `generate.py` now shows more decimals («≈ 0,83496»). This changed 7 rows; no answer changed.

Exactly 67 rows changed (60 + 7). The audit's independent recompute still matches all 2 550 answers; `style.py` reports 0 errors and 0 warnings; `leak_check.py` flags nothing (highest scores unchanged), and it now records the SHA-256 of the checked files in `report.md`.

Sanity-check fixes (2026-12-17). A quick check recomputed answers from the question text alone (one pass by hand, one by an independent agent over all 3,400 examples) and found no major issues. Five minor points were fixed:

- `loan_prepay_interest_saved`: the prepayment is now rounded up to whole tenge, and the solution has a step for the smaller last payment, so the answer matches a month-by-month schedule exactly. Before, rounding the prepayment to the nearest tenge could leave up to 1 tenge of difference. Wording 0 also says «бонусын» instead of «сыйақы ретінде алған», because in loan questions «сыйақы» means interest.
- `cash_conversion_cycle`, wording 0: it now states that inventory and payables days use cost of sales and receivables days use revenue, as wordings 1 and 2 do.
- `property_tax_avg_value`, wording 0: removed the repeated date phrase.
- `dividend_withholding`, wordings 1 and 2: they now state that the investor is a resident individual with no exemptions, as wording 0 does.

How to read the leak score: the highest question similarity, 0.299, is below the threshold of 0.30 that was set before the check was run (calibrated in advance on hand rewordings of Track B, which scored 0.34 to 0.51, and on fresh text, 0.08 to 0.17). Being under the threshold is not proof that no leakage exists; it only means no example was close enough to be flagged. Scores near the threshold come from `seen` templates, which share the domain terms of the same Track B question types (ROE, current ratio, refinancing); that overlap is expected and is the reason seen and new results are reported separately.
