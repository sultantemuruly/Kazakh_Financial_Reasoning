# Track B: calculation items

Multi-step finance calculations in Kazakh. Questions come from hand-written Kazakh templates, numbers are sampled in code, and **Python computes every answer**. No LLM writes a number or an answer at any step. The build instruction is [docs/prompts/track_b_build.md](../../docs/prompts/track_b_build.md) (v1); the rules for all Kazakh text are in [docs/kazakh_style_guide.md](../../docs/kazakh_style_guide.md).

## Run

From `benchmark/`:

```bash
uv run python track_b/generate.py      # writes track_b/items.jsonl and prints a summary
uv run pytest track_b                  # tests
```

Options: `--total` (default 300), `--seed` (default 20261209), `--out`, `--no-real-data`. The same seed gives a byte-identical `items.jsonl`. No network, no LLM calls.

## Files

| File | Contents |
|---|---|
| `templates_kk.yaml` | Every template's Kazakh wordings, variables, constraints, unit and rounding. New terms not yet in style guide §2 are listed at the top for the reviewer. |
| `solvers.py` | One pure function per template, `params -> (answer, solution_steps)`. Tax-rate constants cite their Tax Code article. |
| `rules.py` | Derived variables and constraints, enforced in code (the YAML describes them in words). |
| `checks.py` | The automatic style guide §8 checks: errors drop an item, warnings are written into it. |
| `numfmt.py` | Half-up rounding with `Decimal` and §3.2 number formatting (space thousands separator, decimal comma). |
| `generate.py` | Sampling, rendering, checks, balancing, `items.jsonl`, summary. |
| `real_data.yaml` | 22 items with real figures from the extracted Kazakh tables (each figure checked against the PDF page on 2026-12-14, `pdf_checked`). Each asks for a ratio the source report does **not** print, so it cannot be answered from a memorised report. |
| `items.jsonl` | Output: 300 template items (B-0001 to B-0300) and 22 real-data items (B-0301 to B-0322). |

The documents used in `real_data.yaml` are listed in [`../sources/benchmark_blocklist.yaml`](../sources/benchmark_blocklist.yaml), so the training-corpus builder can exclude them.

## How an item is made

1. `generate.py` validates every template: placeholder sets equal across wordings, no suffix after a bare placeholder (§3.3), rounding sentence matches `round`, `tolerance` = half a unit of the last digit, unit stated (§3.6), and every wording renders cleanly at the min, max and two middle values of every variable (§4.5). Any failure stops the run.
2. For each item it samples variables on their grid until the constraints hold, computes the derived values, and renders the next wording in turn.
3. The solver computes the answer from the numbers shown in the question, at full precision, then rounds once half-up.
4. The item-level §8 checks run. An item that fails an error check is dropped and counted, and a new one is sampled. Warnings (paraphrase, Acceptable term, term not in §2, two names for one concept, long sentence, bureaucratic wording) go into `warnings` for the reviewer.
5. Quotas: every template gets at least 5 items (`MIN_PER_TEMPLATE`), so core templates such as NPV and IRR keep items after filtering 300 → 150. Topics get equal shares (40–45 items), except that a topic with many templates gets exactly its floor (corporate: 9 × 5 = 45). The remaining items of a topic go one at a time to the difficulty furthest below ~30% easy / 40% medium / 30% hard, and within it to the template with the fewest items. No template above 10% of items, no duplicate question within a template.

## Templates

Difficulty follows style guide §6: easy is one formula, medium is a conversion or multi-term formula, hard needs an intermediate financial quantity first, which the next formula depends on. A sum of several given lines, or a scaling followed by one formula, is medium. Steps are the named values in `solution_steps`.

Rounding: half-up means half **away from zero** (`Decimal` `ROUND_HALF_UP`), so −556 437,5 rounds to −556 438. The tolerance (half a unit of the last digit) accepts either neighbour of an exact half.

| id | topic | diff. | formula in words | steps |
|---|---|---|---|---|
| `roe` | banking | easy | net income / average equity × 100 (§7.1) | roe |
| `roe_avg_equity` | banking | medium | average of opening and closing equity, then net income / average × 100 | avg_equity, roe |
| `roa` | banking | medium | average of opening and closing assets, then net income / average × 100 | avg_assets, roa |
| `capital_adequacy` | banking | easy | own capital / risk-weighted assets × 100 | car |
| `loan_to_deposit` | banking | easy | loan portfolio / customer deposits × 100 | ltd |
| `net_interest_margin` | banking | medium | (interest income − interest expense) / average earning assets × 100 | net_interest_income, nim |
| `roe_from_income_statement` | banking | hard | pre-tax profit from income-statement lines, CIT 25%, then ROE on average equity | profit_before_tax, net_income, avg_equity, roe |
| `annuity_payment` | loans | medium | P × i / (1 − (1 + i)^−n), i = annual nominal rate / 12 (§7.2) | monthly_rate, payment |
| `annuity_total_interest` | loans | hard | annuity payment first, then n × payment − P | payment, total_paid, total_interest |
| `loan_refinance` | loans | hard | balance after k annuity payments, then the annuity payment on that balance at the new rate over the remaining months | old_payment, balance_after_k, remaining_months, new_payment |
| `differentiated_payment` | loans | medium | P / n + interest on the balance at the start of month k | principal_part, balance_start_k, interest_k, payment_k |
| `effective_annual_rate` | loans | easy | (1 + r/m)^m − 1, textbook rate, never called ЖТСМ (§5.1) | periodic_rate, ear |
| `npv_3_years` | corporate | medium | −I + Σ CF_t / (1 + r)^t, 3 years (§7.3) | pv_cf1–3, npv |
| `npv_4_years` | corporate | medium | same, 4 years | pv_cf1–4, npv |
| `npv_5_years` | corporate | medium | same, 5 years | pv_cf1–5, npv |
| `irr_4_years` | corporate | medium | rate where NPV = 0, by bisection (unique for a conventional project) | irr |
| `payback_period` | corporate | medium | simple payback, cash flows even within each year | full_years, remaining_in_last_year, payback |
| `current_ratio` | corporate | easy | current assets / current liabilities | current_ratio |
| `debt_to_equity` | corporate | easy | total liabilities / equity | debt_to_equity |
| `ebitda_margin` | corporate | hard | pre-tax profit = net income / (1 − 20%) first, then EBITDA = pre-tax profit + interest + D&A, then EBITDA / revenue × 100 | profit_before_tax, ebitda, ebitda_margin |
| `npv_derived_cf_3_years` | corporate | hard | depreciation, taxable profit, CIT 20%, cash flow = profit after tax + depreciation, then NPV (§7.4) | depreciation, taxable_profit, cash_flow, npv |
| `vat_from_gross` | tax | easy | price × 16 / 116 | net_price, vat |
| `cit_basic` | tax | easy | taxable income × 20% | cit |
| `vat_payable` | tax | medium | VAT inside sales − VAT inside purchases (both VAT-inclusive) | output_vat, input_vat, vat_payable |
| `iit_salary` | tax | medium | (salary − 10% pension contribution) × 10% | pension_contribution, taxable_income, iit |
| `vat_chain` | tax | hard | purchase cost and input VAT, sale price after markup and output VAT, then payable | purchase_net, input_vat, sales_net, output_vat, vat_payable |
| `cit_with_depreciation` | tax | hard | straight-line depreciation first, then (revenue − expenses − depreciation) × 20% | depreciation, taxable_income, cit |
| `cit_then_roe` | tax | hard | pre-tax profit = revenue − expenses, CIT 20%, then ROE on average equity (§6 example) | profit_before_tax, net_income, avg_equity, roe |
| `depreciation_straight_line` | depreciation | easy | (cost − residual) / life | depreciable_amount, annual_depreciation |
| `depreciation_declining_balance` | depreciation | medium | cost × (1 − d)^(k−1) × d | book_value_start_k, depreciation_k |
| `book_value_straight_line` | depreciation | medium | cost − n × annual straight-line depreciation | annual_depreciation, book_value |
| `asset_sale_result` | depreciation | hard | book value after n years of declining balance, then sale price − book value (either sign) | book_value, sale_result |
| `pension_contributions_total` | pensions | easy | 10% × salary × 12 × years | monthly_contribution, total |
| `pension_savings_growth` | pensions | medium | balance × (1 + r/12)^(12N), in млн теңге | monthly_rate, future_value_tenge, future_value_mln |
| `pension_fv_contributions` | pensions | medium | contribution = 10% of salary, then future value of monthly payments | monthly_contribution, monthly_rate, future_value_tenge, future_value_mln |
| `pension_fv_total` | pensions | medium | grown balance + future value of monthly contributions (two independent terms) | monthly_contribution, fv_balance, fv_contributions, total_mln |
| `pension_real_value` | pensions | hard | future value of monthly contributions, then divided by (1 + inflation)^N | monthly_contribution, future_value_tenge, price_index, real_value_mln |
| `compound_interest` | personal_finance | medium | P × (1 + r/m)^(mN), m = 4 or 12 | periodic_rate, future_value |
| `present_value` | personal_finance | easy | FV / (1 + r)^N, annual capitalisation | discount_factor, present_value |
| `compound_vs_simple` | personal_finance | medium | monthly-compounded value − simple-interest value | fv_compound, fv_simple, difference |
| `real_return` | personal_finance | easy | (1 + nominal) / (1 + inflation) − 1, exact | real_return |
| `deposit_real_value` | personal_finance | hard | compounded deposit, then divided by (1 + inflation)^N | future_value, price_index, real_value |
| `savings_goal_monthly` | personal_finance | medium | goal × i / ((1 + i)^n − 1), payments at month end | monthly_rate, months, monthly_deposit |

Real-data items reuse template solvers, plus `equity_to_assets` and `interest_coverage` ((pre-tax profit + finance costs) / finance costs), which exist only for real data. There are no hard real-data items: every natural two-step quantity in these four reports (ROE, ROA, net margin, net-income growth, EBITDA, current ratio) is printed in the report itself.

## Add a template

1. Add an entry to `templates_kk.yaml` with the §7 fields: `id`, `topic`, `difficulty` (§6), `solver`, 2 to 3 `wordings` (at least one listed in `paraphrase_wordings`, describing the quantity instead of naming it), `variables`, `derived`, `constraints`, `unit`, `round`, `tolerance`, `answer_range`. Write the wordings in Kazakh from scratch, following the style guide; put any new term in `new_terms` at the top.
2. Add the solver to `solvers.py` with `@solver("<name>", <round>)`. Keep full precision; the decorator rounds once.
3. If the template has derived variables or constraints, add them to `rules.py`. Each YAML constraint string must equal the description of exactly one predicate there (a test checks this).
4. Add a hand-worked test to `tests/test_solvers.py` and the solver name to `test_every_solver_has_a_test`.
5. Run `uv run pytest track_b` and `uv run python track_b/generate.py`. Item counts per template change, so the whole `items.jsonl` changes; regenerate it and review the summary.
