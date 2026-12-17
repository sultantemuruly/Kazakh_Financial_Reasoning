# dataset2 report

Written by `leak_check.py` from `out/dataset2.jsonl` (rebuilt with `generate.py`, which is gitignored).

- Templates: 85 (42 seen, 43 new, of which 12 variant).
- Examples: 3400 (3230 train, 170 dev).
- Difficulty (templates): easy 22, medium 42, hard 21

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

Every question and solution (3400 each) against all 438 Track B items and wording templates. Word 8-grams shared with Track B (except those in two or more Track B templates) and char 6-gram Jaccard ≥ 0.30 are flagged.

**Flagged examples: 0.**

### seen templates

| Template | Max Jaccard (question) | Closest Track B | Max Jaccard (solution) | Shared 8-grams | Flagged |
|---|---|---|---|---|---|
| `bank_profit_then_roe` | 0.283 | B-0032 | 0.090 | 0 | 0 |
| `cit_after_depreciation` | 0.281 | B-0165 | 0.145 | 0 | 0 |
| `pension_fv_monthly` | 0.280 | B-0237 | 0.094 | 0 | 0 |
| `annuity_overpayment` | 0.276 | B-0054 | 0.150 | 0 | 0 |
| `annuity_monthly_payment` | 0.276 | B-0045 | 0.164 | 0 | 0 |
| `compound_minus_simple` | 0.276 | B-0273 | 0.215 | 0 | 0 |
| `deposit_purchasing_power` | 0.275 | B-0284 | 0.182 | 0 | 0 |
| `cit_from_taxable_income` | 0.275 | B-0138 | 0.133 | 0 | 0 |
| `npv_flows_4y` | 0.274 | B-0089 | 0.241 | 0 | 0 |
| `cit_then_roe` | 0.273 | B-0170 | 0.215 | 0 | 0 |
| `npv_flows_3y` | 0.269 | B-0097 | 0.237 | 0 | 0 |
| `bank_roa` | 0.268 | B-0012 | 0.192 | 0 | 0 |
| `vat_supply_chain` | 0.263 | B-0160 | 0.180 | 0 | 0 |
| `differentiated_payment_month_k` | 0.255 | B-0066 | 0.182 | 0 | 0 |
| `pension_real_value` | 0.254 | B-0283 | 0.104 | 0 | 0 |
| `real_rate` | 0.251 | B-0278 | 0.142 | 0 | 0 |
| `sl_annual_dep` | 0.249 | B-0175 | 0.203 | 0 | 0 |
| `nominal_to_effective_rate` | 0.248 | B-0083 | 0.139 | 0 | 0 |
| `vat_inside_gross_price` | 0.248 | B-0132 | 0.210 | 0 | 0 |
| `irr_flows` | 0.246 | B-0102 | 0.117 | 0 | 0 |
| `bank_nim` | 0.245 | B-0028 | 0.236 | 0 | 0 |
| `refinance_saving` | 0.243 | B-0060 | 0.091 | 0 | 0 |
| `present_value_goal` | 0.236 | B-0266 | 0.134 | 0 | 0 |
| `sl_book_value` | 0.229 | B-0196 | 0.211 | 0 | 0 |
| `asset_disposal_result` | 0.227 | B-0197 | 0.204 | 0 | 0 |
| `npv_from_revenue_costs` | 0.227 | B-0128 | 0.227 | 0 | 0 |
| `bank_roe_avg_equity` | 0.225 | B-0006 | 0.239 | 0 | 0 |
| `pension_contributions_sum` | 0.223 | B-0217 | 0.064 | 0 | 0 |
| `vat_payable_period` | 0.221 | B-0145 | 0.146 | 0 | 0 |
| `simple_payback` | 0.221 | B-0107 | 0.139 | 0 | 0 |
| `pension_balance_growth` | 0.220 | B-0230 | 0.114 | 0 | 0 |
| `pension_fv_with_balance` | 0.218 | B-0273 | 0.098 | 0 | 0 |
| `compound_growth` | 0.214 | B-0259 | 0.213 | 0 | 0 |
| `bank_loan_to_deposit` | 0.213 | B-0023 | 0.212 | 0 | 0 |
| `monthly_saving_for_goal` | 0.207 | B-0297 | 0.119 | 0 | 0 |
| `db_dep_year_k` | 0.201 | B-0190 | 0.235 | 0 | 0 |
| `ebitda_margin_co` | 0.194 | B-0123 | 0.155 | 0 | 0 |
| `current_ratio_co` | 0.188 | B-0113 | 0.155 | 0 | 0 |
| `bank_capital_adequacy` | 0.187 | B-0017 | 0.251 | 0 | 0 |
| `debt_to_equity_co` | 0.160 | B-0118 | 0.225 | 0 | 0 |
| `salary_iit_after_pension` | 0.153 | B-0153 | 0.054 | 0 | 0 |
| `npv_flows_5y` | 0.152 | B-0102 | 0.237 | 0 | 0 |

### new templates

| Template | Max Jaccard (question) | Closest Track B | Max Jaccard (solution) | Shared 8-grams | Flagged |
|---|---|---|---|---|---|
| `quick_ratio` | 0.278 | B-0112 | 0.258 | 0 | 0 |
| `employer_pension_contribution` | 0.273 | B-0217 | 0.090 | 0 | 0 |
| `deposit_topup_midterm` | 0.264 | B-0273 | 0.168 | 0 | 0 |
| `net_to_gross_salary` | 0.251 | B-0152 | 0.068 | 0 | 0 |
| `short_loan_simple_interest` | 0.249 | B-0273 | 0.170 | 0 | 0 |
| `profitability_index` | 0.243 | B-0103 | 0.238 | 0 | 0 |
| `loan_outstanding_after_k` | 0.236 | B-0067 | 0.143 | 0 | 0 |
| `sum_of_years_dep` | 0.225 | B-0196 | 0.146 | 0 | 0 |
| `discounted_payback` | 0.225 | B-0089 | 0.207 | 0 | 0 |
| `deposit_required_rate` | 0.217 | B-0265 | 0.103 | 0 | 0 |
| `deposit_years_to_goal` | 0.216 | B-0265 | 0.088 | 0 | 0 |
| `vat_excess_carry_forward` | 0.202 | B-0144 | 0.125 | 0 | 0 |
| `cost_to_income` | 0.201 | B-0029 | 0.140 | 0 | 0 |
| `deposit_offer_compare` | 0.198 | B-0267 | 0.152 | 0 | 0 |
| `units_of_production_dep` | 0.187 | B-0196 | 0.113 | 0 | 0 |
| `loan_prepay_interest_saved` | 0.185 | B-0045 | 0.086 | 0 | 0 |
| `loan_affordable_principal` | 0.181 | B-0044 | 0.142 | 0 | 0 |
| `inflation_required_nominal` | 0.179 | B-0277 | 0.131 | 0 | 0 |
| `mortgage_down_payment` | 0.175 | B-0045 | 0.149 | 0 | 0 |
| `wacc` | 0.162 | B-0170 | 0.152 | 0 | 0 |
| `npl_and_coverage` | 0.154 | B-0024 | 0.126 | 0 | 0 |
| `loan_months_to_repay` | 0.153 | B-0066 | 0.099 | 0 | 0 |
| `deposit_days_30_360` | 0.151 | B-0273 | 0.112 | 0 | 0 |
| `revenue_growth_pp` | 0.137 | B-0122 | 0.066 | 0 | 0 |
| `bond_price` | 0.136 | B-0266 | 0.089 | 0 | 0 |
| `interest_coverage` | 0.131 | B-0029 | 0.087 | 0 | 0 |
| `retail_price_markup_vat` | 0.130 | B-0132 | 0.077 | 0 | 0 |
| `eps_and_payout` | 0.128 | B-0118 | 0.068 | 0 | 0 |
| `iit_progressive_annual` | 0.125 | B-0140 | 0.071 | 0 | 0 |
| `property_tax_avg_value` | 0.122 | B-0190 | 0.083 | 0 | 0 |
| `bond_current_yield` | 0.117 | B-0278 | 0.079 | 0 | 0 |
| `pe_and_dividend_yield` | 0.114 | B-0118 | 0.059 | 0 | 0 |
| `gross_and_operating_margin` | 0.104 | B-0122 | 0.059 | 0 | 0 |
| `insurance_combined_ratio` | 0.101 | B-0018 | 0.059 | 0 | 0 |
| `bond_accrued_coupon` | 0.092 | B-0265 | 0.084 | 0 | 0 |
| `receivable_days` | 0.090 | B-0014 | 0.081 | 0 | 0 |
| `dividend_withholding` | 0.090 | B-0154 | 0.046 | 0 | 0 |
| `fx_round_trip_loss` | 0.088 | B-0204 | 0.050 | 0 | 0 |
| `simplified_regime_tax` | 0.086 | B-0138 | 0.058 | 0 | 0 |
| `gordon_share_value` | 0.078 | B-0102 | 0.072 | 0 | 0 |
| `break_even_units` | 0.074 | B-0197 | 0.041 | 0 | 0 |
| `target_profit_units` | 0.069 | B-0133 | 0.038 | 0 | 0 |
| `cash_conversion_cycle` | 0.061 | B-0122 | 0.038 | 0 | 0 |

