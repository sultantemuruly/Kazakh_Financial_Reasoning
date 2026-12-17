# dataset2 design: worked reasoning templates (proposal)

This file proposes how to build dataset2, the worked-reasoning data for adapters A2 and A3 (see [../PLAN.md](../PLAN.md)). It is a proposal for review, written on 2026-12-17 and revised the same day to cover Track B's question types as well. No template has been built yet.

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
| `dividend_withholding` | Net dividend to a shareholder after withholding tax | easy | new |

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
- About 40 fills per template, so about **3,400 examples** (about 1,700 seen and 1,700 new), in the same range as dataset1.
- Variables are sampled with constraints between them (§4 rule 3), for example the payment is always above the first month's interest, and break-even volumes are whole numbers.
- About 5% of the examples are held back as a dev set for watching training loss. The split is by fill, so every template appears in both parts.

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

The Kazakh in this file is a draft for the LLM review, not final wording.

## Checks

Every template must pass all of these before it is used:

1. **Answer checks (code).** Tests recompute each solver with an independent formula or a known textbook value, render every template at the min, max and two middle values of each variable, and check that the steps add up to the final answer.
2. **Style checks (code).** The automatic checks of style guide §8: no Latin letters in Cyrillic words, no case suffix on a bare number, the rounding sentence matches `round`, the question ending matches the unit.
3. **Leak check against Track B**, as calibrated on 2026-12-17:
   - normalise the text: lowercase, strip punctuation, numbers to a placeholder, and remove the rounding sentence;
   - flag any word 8-gram shared with a Track B item, except 8-grams that occur in two or more Track B templates;
   - flag a char 6-gram Jaccard similarity of 0.30 or more with any Track B item or template.

   The check runs on the question and on the solution text, for several fills of each wording. Any flagged wording is rewritten and checked again. The report lists the highest score per template, with seen and new templates shown separately.
4. **Language review.** The wording is reviewed by an LLM for grammar, terms and naturalness, using a prompt saved under [`docs/prompts/`](../../docs/prompts/) with a version header. Fixes go back into the template file, and the checks above run again.

## Files

- `datasets/dataset2/templates_kk.yaml`: all Kazakh wording and step phrases in one file, for one-pass review.
- `datasets/dataset2/solvers.py`: formulas returning the answer and named step values, with cited tax constants.
- `datasets/dataset2/real_data.yaml`: figures from clean issuers, with document and page.
- `datasets/dataset2/generate.py`: fixed-seed rendering to `out/dataset2.jsonl` (gitignored), one record per example with `messages`, `answer`, `unit`, `round`, `template_id`, `difficulty`, `skill` (seen or new), `kind`, `track_b_family` and `source`.
- `datasets/dataset2/leakcheck.py` and a committed `report.md` with counts and leak-check scores.
- `datasets/tests/`: solver, rendering, style and leak-check tests.
