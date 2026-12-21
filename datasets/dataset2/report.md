# dataset2 report

Written by `leak_check.py` from `out/dataset2.jsonl` (rebuilt with `generate.py`, which is gitignored).

- Templates: 85 (42 seen, 43 new, of which 12 variant).
- Examples: 2550 (2380 train, 170 dev).
- Difficulty (templates): easy 21, medium 43, hard 21
- SHA-256 of the checked files: `dataset2.jsonl` 4e0587b371658d82019a29336ae4dea4eeb1064726adc10cf064a315edd0ef54, `train.jsonl` 4a0ca9ca901a3c5806796b9293d77ba268fec8cbe24220f897193d86f8f39eb9, `dev.jsonl` dcd111c56067a384027ae70cfb22206eddd5f7b4691ae9c163da1c29760cb1ac.

## Templates per area

| Area | seen | new | total |
|---|---|---|---|
| banking_insurance | 6 | 3 | 9 |
| company | 3 | 8 | 11 |
| depreciation | 4 | 2 | 6 |
| investment | 6 | 6 | 12 |
| loans | 5 | 6 | 11 |
| pensions | 5 | 1 | 6 |
| personal_finance | 6 | 7 | 13 |
| securities | 0 | 3 | 3 |
| taxes | 7 | 7 | 14 |
| **total** | 42 | 43 | 85 |

## Leak check against Track B

Every question and solution (2550 each) against all 438 Track B items and wording templates. Word 8-grams shared with Track B (except those in two or more Track B templates) and char 6-gram Jaccard ≥ 0.30 are flagged.

**Flagged examples: 0.**

### seen templates

| Template | Max Jaccard (question) | Closest Track B | Max Jaccard (solution) | Shared 8-grams | Flagged |
|---|---|---|---|---|---|
| `bank_roe_avg_equity` | 0.299 | B-0007 | 0.239 | 0 | 0 |
| `current_ratio_co` | 0.294 | B-0113 | 0.218 | 0 | 0 |
| `bank_profit_then_roe` | 0.293 | B-0033 | 0.261 | 0 | 0 |
| `refinance_saving` | 0.290 | B-0060 | 0.105 | 0 | 0 |
| `irr_flows` | 0.281 | B-0103 | 0.117 | 0 | 0 |
| `annuity_monthly_payment` | 0.281 | B-0046 | 0.143 | 0 | 0 |
| `npv_from_revenue_costs` | 0.278 | B-0127 | 0.227 | 0 | 0 |
| `bank_capital_adequacy` | 0.278 | B-0019 | 0.251 | 0 | 0 |
| `annuity_overpayment` | 0.276 | B-0054 | 0.161 | 0 | 0 |
| `pension_fv_with_balance` | 0.276 | B-0231 | 0.097 | 0 | 0 |
| `compound_minus_simple` | 0.276 | B-0273 | 0.215 | 0 | 0 |
| `cit_then_roe` | 0.273 | B-0170 | 0.224 | 0 | 0 |
| `simple_payback` | 0.270 | B-0107 | 0.148 | 0 | 0 |
| `debt_to_equity_co` | 0.270 | B-0306 | 0.225 | 0 | 0 |
| `compound_growth` | 0.269 | B-0259 | 0.213 | 0 | 0 |
| `npv_flows_3y` | 0.269 | B-0097 | 0.228 | 0 | 0 |
| `bank_roa` | 0.268 | B-0012 | 0.192 | 0 | 0 |
| `vat_inside_gross_price` | 0.268 | B-0133 | 0.210 | 0 | 0 |
| `salary_iit_after_pension` | 0.267 | B-0153 | 0.077 | 0 | 0 |
| `vat_supply_chain` | 0.263 | B-0160 | 0.180 | 0 | 0 |
| `differentiated_payment_month_k` | 0.261 | B-0066 | 0.179 | 0 | 0 |
| `db_dep_year_k` | 0.260 | B-0189 | 0.243 | 0 | 0 |
| `pension_fv_monthly` | 0.254 | B-0236 | 0.093 | 0 | 0 |
| `real_rate` | 0.251 | B-0278 | 0.142 | 0 | 0 |
| `cit_after_depreciation` | 0.249 | B-0165 | 0.138 | 0 | 0 |
| `pension_real_value` | 0.247 | B-0237 | 0.102 | 0 | 0 |
| `pension_contributions_sum` | 0.245 | B-0218 | 0.064 | 0 | 0 |
| `present_value_goal` | 0.236 | B-0266 | 0.134 | 0 | 0 |
| `bank_loan_to_deposit` | 0.232 | B-0023 | 0.212 | 0 | 0 |
| `vat_payable_period` | 0.232 | B-0144 | 0.165 | 0 | 0 |
| `monthly_saving_for_goal` | 0.229 | B-0296 | 0.118 | 0 | 0 |
| `pension_balance_growth` | 0.225 | B-0231 | 0.114 | 0 | 0 |
| `npv_flows_5y` | 0.221 | B-0088 | 0.237 | 0 | 0 |
| `bank_nim` | 0.218 | B-0028 | 0.236 | 0 | 0 |
| `nominal_to_effective_rate` | 0.205 | B-0075 | 0.139 | 0 | 0 |
| `asset_disposal_result` | 0.204 | B-0204 | 0.204 | 0 | 0 |
| `cit_from_taxable_income` | 0.203 | B-0138 | 0.132 | 0 | 0 |
| `ebitda_margin_co` | 0.194 | B-0123 | 0.173 | 0 | 0 |
| `deposit_purchasing_power` | 0.192 | B-0284 | 0.176 | 0 | 0 |
| `sl_annual_dep` | 0.191 | B-0176 | 0.203 | 0 | 0 |
| `sl_book_value` | 0.188 | B-0198 | 0.211 | 0 | 0 |
| `npv_flows_4y` | 0.177 | B-0088 | 0.241 | 0 | 0 |

### new templates

| Template | Max Jaccard (question) | Closest Track B | Max Jaccard (solution) | Shared 8-grams | Flagged |
|---|---|---|---|---|---|
| `quick_ratio` | 0.278 | B-0112 | 0.258 | 0 | 0 |
| `employer_pension_contribution` | 0.273 | B-0217 | 0.102 | 0 | 0 |
| `deposit_topup_midterm` | 0.264 | B-0273 | 0.172 | 0 | 0 |
| `profitability_index` | 0.243 | B-0103 | 0.238 | 0 | 0 |
| `net_to_gross_salary` | 0.240 | B-0152 | 0.082 | 0 | 0 |
| `short_loan_simple_interest` | 0.237 | B-0273 | 0.170 | 0 | 0 |
| `loan_outstanding_after_k` | 0.236 | B-0067 | 0.160 | 0 | 0 |
| `discounted_payback` | 0.225 | B-0089 | 0.211 | 0 | 0 |
| `sum_of_years_dep` | 0.219 | B-0196 | 0.169 | 0 | 0 |
| `deposit_required_rate` | 0.217 | B-0265 | 0.103 | 0 | 0 |
| `deposit_years_to_goal` | 0.216 | B-0265 | 0.091 | 0 | 0 |
| `vat_excess_carry_forward` | 0.202 | B-0144 | 0.133 | 0 | 0 |
| `cost_to_income` | 0.201 | B-0029 | 0.140 | 0 | 0 |
| `deposit_offer_compare` | 0.201 | B-0267 | 0.152 | 0 | 0 |
| `inflation_required_nominal` | 0.199 | B-0278 | 0.131 | 0 | 0 |
| `loan_affordable_principal` | 0.190 | B-0044 | 0.140 | 0 | 0 |
| `units_of_production_dep` | 0.187 | B-0196 | 0.113 | 0 | 0 |
| `loan_prepay_interest_saved` | 0.184 | B-0060 | 0.098 | 0 | 0 |
| `loan_months_to_repay` | 0.181 | B-0066 | 0.099 | 0 | 0 |
| `mortgage_down_payment` | 0.177 | B-0045 | 0.144 | 0 | 0 |
| `wacc` | 0.173 | B-0138 | 0.163 | 0 | 0 |
| `npl_and_coverage` | 0.154 | B-0024 | 0.126 | 0 | 0 |
| `receivable_days` | 0.142 | B-0012 | 0.081 | 0 | 0 |
| `deposit_days_30_360` | 0.140 | B-0273 | 0.108 | 0 | 0 |
| `interest_coverage` | 0.132 | B-0029 | 0.087 | 0 | 0 |
| `revenue_growth_pp` | 0.129 | B-0122 | 0.066 | 0 | 0 |
| `retail_price_markup_vat` | 0.127 | B-0132 | 0.102 | 0 | 0 |
| `iit_progressive_annual` | 0.125 | B-0138 | 0.071 | 0 | 0 |
| `property_tax_avg_value` | 0.120 | B-0190 | 0.079 | 0 | 0 |
| `eps_and_payout` | 0.119 | B-0118 | 0.068 | 0 | 0 |
| `bond_current_yield` | 0.117 | B-0278 | 0.079 | 0 | 0 |
| `bond_price` | 0.111 | B-0267 | 0.090 | 0 | 0 |
| `gross_and_operating_margin` | 0.104 | B-0122 | 0.059 | 0 | 0 |
| `insurance_combined_ratio` | 0.100 | B-0018 | 0.058 | 0 | 0 |
| `pe_and_dividend_yield` | 0.098 | B-0018 | 0.059 | 0 | 0 |
| `fx_round_trip_loss` | 0.088 | B-0204 | 0.045 | 0 | 0 |
| `simplified_regime_tax` | 0.086 | B-0138 | 0.058 | 0 | 0 |
| `bond_accrued_coupon` | 0.085 | B-0265 | 0.076 | 0 | 0 |
| `gordon_share_value` | 0.078 | B-0102 | 0.080 | 0 | 0 |
| `dividend_withholding` | 0.077 | B-0152 | 0.073 | 0 | 0 |
| `break_even_units` | 0.073 | B-0197 | 0.038 | 0 | 0 |
| `cash_conversion_cycle` | 0.072 | B-0165 | 0.038 | 0 | 0 |
| `target_profit_units` | 0.067 | B-0133 | 0.037 | 0 | 0 |

