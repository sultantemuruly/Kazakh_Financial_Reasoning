# Track B final selection

Final Track B test set: **250 of 322 candidates** in `items.jsonl` (`selection == "keep"`, `split == "test"`). No item was deleted and no item text was changed; every item carries `selection` and a one-line `selection_reason`. Made by `track_b/select.py` (test: `track_b/tests/test_select.py`). Audit: `audit/track_b_audit.md`.

```bash
# from benchmark/
uv run python track_b/select.py --n 6 --n-easy 5 --n-hard 8 \
    --extra roe_from_income_statement pension_real_value asset_sale_result --write
uv run python track_b/verify.py --kept   # 250/250 match
```

Re-run `select.py` after `generate.py`, which rewrites `items.jsonl` without the selection fields.

## Rules

- **Cap:** N = 6 per group; 5 for groups whose items are all easy, 8 for groups whose items are all hard. **Seed:** 20261214 (tie-breaks only).
- **Order of decisions:** `drop_major` (audit MAJOR items and siblings with the same flaw) → `drop_other` (none) → `drop_cap` (over the cap) → `keep`.
- **Groups:** one per template, except `compound_interest` + `pension_savings_growth`, which ask the same computation (future value of a lump sum with periodic compounding) and share one cap (`lump_sum_fv`). Real-data items form one group that is never capped.
- **A group with no more survivors than its cap keeps them all.** NPV, IRR, payback and EBITDA templates keep every item.
- **Diversity metric (greedy farthest-point sampling):** distance = 1.0 × different scenario (wording, or template in a merged group) + mean scaled difference of shared inputs + scaled difference of the answer (in tenge) + 0.5 × different difficulty. Inputs spanning more than 3× use a log scale; everything is min-max scaled within the group. Start from the most atypical item, then repeatedly add the item farthest from its nearest kept item.
- **MINOR preference:** audit MINOR items get a 0.25 penalty in the greedy pick, below the scenario weight, so a MINOR item is passed over only when a clean item is about as different.
- **Extra slots (`--extra`):** to reach exactly 250, three hard groups from three topics keep one item more than their cap: `roe_from_income_statement` (banking), `pension_real_value` (pensions), `asset_sale_result` (depreciation). The extra item is the next pick of the same greedy order (same seed, same MINOR penalty), so every other decision and reason is unchanged. Added: B-0033, B-0210, B-0253; reason «keep: extra slot to reach 250 (hard group)». B-0253 carries the template-wide «бүгінгі бағамен» MINOR flag, like every `pension_real_value` item; accepted.
- **Near-duplicates:** the audit's `effective_annual_rate` sets {B-0076, B-0085, B-0086}, {B-0078, B-0080}, {B-0082, B-0083} count as identical (distance 0), so at most one item of each set is kept.
- **Checks:** answers of all kept items recomputed from the stem text by `track_b/verify.py` (independent of `solvers.py`): 250/250 match; all 322: 322/322.

## Step 1: MAJOR drops and the sibling check

| item | reason |
|---|---|
| B-0310 | MAJOR leakage: Halyk AR 2023 p.10 prints loans/deposits 85 %, the item's answer |
| B-0166 | MAJOR tax fact: agricultural LLP taxed at 20 %; Tax Code Art. 357 p.2 sub.1 sets 3 % |
| B-0168 | MAJOR tax fact: agricultural LLP taxed at 20 %; Tax Code Art. 357 p.2 sub.1 sets 3 % |
| B-0128 | MAJOR realism: one bakery oven for 432 mln tenge |
| B-0130 | MAJOR realism: one bakery oven for 192 mln tenge |
| B-0204 | MAJOR realism: equipment sold after 2 years for more than its cost (5 316 000 > 5 250 000) |
| B-0272 | MAJOR ambiguity: «депозитке қосылмайды» + «жинақталған сома» allows a second reading (FV − P) |
| B-0275 | MAJOR ambiguity: «депозитке қосылмайды» + «жинақталған сома» allows a second reading (FV − P) |
| B-0274 | MAJOR (sibling of B-0272): «екінші депозиттегі сома» for simple interest, same ambiguity, milder |

Siblings checked (same template, or the same scene elsewhere):

| template / scope | siblings checked | verdict |
|---|---|---|
| `cit_with_depreciation` | B-0165, B-0167, B-0169 | fine: only wording 1 (agricultural LLP) has the flaw, used only by B-0166, B-0168 |
| `npv_derived_cf_3_years` | B-0127, B-0129, B-0131 | fine: only wording 1 (bakery oven) has the flaw, used only by B-0128, B-0130 |
| `asset_sale_result` | B-0205 – B-0216 | fine: only B-0204 sells above cost; the others sell at 14–76 % of cost |
| `compound_vs_simple` | B-0273, B-0276 (w1); B-0274 (w2) | w1 fine («мерзім соңындағы сомалардың айырмасы»); B-0274 dropped (same ambiguity, milder) |
| real data | the other Halyk, ENPF, KazTransOil, Otbasy items | fine: no other answer is printed in its source (audit search) |
| small-business scenes, all templates | every stem with наубайхана, кофехана, дүкен, фермер, шағын, ауыл шаруашылығы | no further MAJOR; six new MINOR (unsure) flags: B-0093, B-0094, B-0096, B-0144, B-0147, B-0150 |

## Balance of the kept set

Kept 250: 229 template items, 21 real-data items. Dropped: 9 drop_major, 63 drop_cap, 0 drop_other.

| topic | easy | medium | hard | total |
|---|---|---|---|---|
| banking | 25 | 16 | 9 | 50 |
| loans | 5 | 12 | 13 | 30 |
| corporate | 15 | 27 | 8 | 50 |
| tax | 10 | 12 | 13 | 35 |
| depreciation | 5 | 12 | 9 | 26 |
| pensions | 9 | 13 | 9 | 31 |
| personal_finance | 10 | 10 | 8 | 28 |
| **total** | 79 (32%) | 102 (41%) | 69 (27.6%) | 250 |

Per template (template items only; candidates → kept):

| template | topic | difficulty | candidates | drop_major | kept |
|---|---|---|---|---|---|
| roe | banking | easy | 5 | 0 | 5 |
| roe_avg_equity | banking | medium | 6 | 0 | 6 |
| roa | banking | medium | 5 | 0 | 5 |
| capital_adequacy | banking | easy | 5 | 0 | 5 |
| loan_to_deposit | banking | easy | 5 | 0 | 5 |
| net_interest_margin | banking | medium | 5 | 0 | 5 |
| roe_from_income_statement | banking | hard | 12 | 0 | 9 (+1 extra) |
| annuity_payment | loans | medium | 9 | 0 | 6 |
| annuity_total_interest | loans | hard | 7 | 0 | 7 |
| loan_refinance | loans | hard | 6 | 0 | 6 |
| differentiated_payment | loans | medium | 8 | 0 | 6 |
| effective_annual_rate | loans | easy | 13 | 0 | 5 |
| npv_3_years | corporate | medium | 5 | 0 | 5 |
| npv_4_years | corporate | medium | 5 | 0 | 5 |
| npv_5_years | corporate | medium | 5 | 0 | 5 |
| irr_4_years | corporate | medium | 5 | 0 | 5 |
| payback_period | corporate | medium | 5 | 0 | 5 |
| current_ratio | corporate | easy | 5 | 0 | 5 |
| debt_to_equity | corporate | easy | 5 | 0 | 5 |
| ebitda_margin | corporate | hard | 5 | 0 | 5 |
| npv_derived_cf_3_years | corporate | hard | 5 | 2 | 3 |
| vat_from_gross | tax | easy | 6 | 0 | 5 |
| cit_basic | tax | easy | 6 | 0 | 5 |
| vat_payable | tax | medium | 8 | 0 | 6 |
| iit_salary | tax | medium | 8 | 0 | 6 |
| vat_chain | tax | hard | 5 | 0 | 5 |
| cit_with_depreciation | tax | hard | 5 | 2 | 3 |
| cit_then_roe | tax | hard | 5 | 0 | 5 |
| depreciation_straight_line | depreciation | easy | 13 | 0 | 5 |
| depreciation_declining_balance | depreciation | medium | 8 | 0 | 6 |
| book_value_straight_line | depreciation | medium | 8 | 0 | 6 |
| asset_sale_result | depreciation | hard | 13 | 1 | 9 (+1 extra) |
| pension_contributions_total | pensions | easy | 13 | 0 | 5 |
| pension_savings_growth | pensions | medium | 6 | 0 | 3 |
| pension_fv_contributions | pensions | medium | 5 | 0 | 5 |
| pension_fv_total | pensions | medium | 5 | 0 | 5 |
| pension_real_value | pensions | hard | 13 | 0 | 9 (+1 extra) |
| compound_interest | personal_finance | medium | 6 | 0 | 3 |
| present_value | personal_finance | easy | 7 | 0 | 5 |
| compound_vs_simple | personal_finance | medium | 5 | 3 | 2 |
| real_return | personal_finance | easy | 6 | 0 | 5 |
| deposit_real_value | personal_finance | hard | 13 | 0 | 8 |
| savings_goal_monthly | personal_finance | medium | 5 | 0 | 5 |
| real data | mixed | easy 20/medium 2 | 22 | 1 | 21 |

### Known limits (note in the paper; not fixed in this release)

- **Corporate has only 8 hard items** (`ebitda_margin` 5, `npv_derived_cf_3_years` 3). Only two corporate templates are hard, and two items of one were dropped as MAJOR.
- **`compound_vs_simple` has only 2 items** (B-0273, B-0276) after the three MAJOR drops.
- Real-data items are mostly easy, which pulls the easy share up (32 % overall).

## MINOR items kept (for the native reviewer)

35 kept items carry an audit MINOR flag; each one's `selection_reason` repeats it.

| item | template | flag |
|---|---|---|
| B-0027 | net_interest_margin | MINOR collocation: «шығыс жұмсады» |
| B-0030 | net_interest_margin | MINOR collocation: «шығыс жұмсады» |
| B-0093 | npv_4_years | MINOR realism (unsure): small-business scene with large amounts (peasant farm irrigation 495 mln) |
| B-0094 | npv_4_years | MINOR realism (unsure): small-business scene with large amounts («шағын кәсіпорын» invests 520 mln) |
| B-0096 | npv_4_years | MINOR realism (unsure): small-business scene with large amounts (peasant farm irrigation 415 mln) |
| B-0109 | payback_period | MINOR realism (unsure): coffee-shop equipment for 90 mln tenge |
| B-0147 | vat_payable | MINOR realism (unsure): small-business scene with large amounts («шағын дүкен» sells 192 mln a quarter) |
| B-0167 | cit_with_depreciation | MINOR exact half before rounding (tolerance accepts both neighbours) |
| B-0171 | cit_then_roe | MINOR collocation: «шығыс жұмсады» |
| B-0173 | cit_then_roe | MINOR collocation: «шығыс жұмсады» |
| B-0191 | depreciation_declining_balance | MINOR purchase timing not stated (first year assumed full) |
| B-0192 | depreciation_declining_balance | MINOR purchase timing not stated (first year assumed full) |
| B-0193 | depreciation_declining_balance | MINOR exact half before rounding (tolerance accepts both neighbours) |
| B-0194 | depreciation_declining_balance | MINOR purchase timing not stated (first year assumed full) |
| B-0195 | depreciation_declining_balance | MINOR purchase timing not stated (first year assumed full) |
| B-0235 | pension_savings_growth | MINOR wording: rate «қосылып» to an amount |
| B-0247 | pension_real_value | MINOR wording (native check): «бүгінгі бағамен» |
| B-0250 | pension_real_value | MINOR wording (native check): «бүгінгі бағамен» |
| B-0252 | pension_real_value | MINOR wording (native check): «бүгінгі бағамен» |
| B-0253 | pension_real_value | MINOR wording (native check): «бүгінгі бағамен» |
| B-0254 | pension_real_value | MINOR wording (native check): «бүгінгі бағамен» |
| B-0255 | pension_real_value | MINOR wording (native check): «бүгінгі бағамен» |
| B-0256 | pension_real_value | MINOR wording (native check): «бүгінгі бағамен» |
| B-0257 | pension_real_value | MINOR wording (native check): «бүгінгі бағамен» |
| B-0258 | pension_real_value | MINOR wording (native check): «бүгінгі бағамен» |
| B-0283 | deposit_real_value | MINOR wording (native check): «бүгінгі бағамен» |
| B-0284 | deposit_real_value | MINOR wording (native check): «бүгінгі бағамен» |
| B-0285 | deposit_real_value | MINOR wording (native check): «бүгінгі бағамен» |
| B-0286 | deposit_real_value | MINOR wording (native check): «бүгінгі бағамен» |
| B-0289 | deposit_real_value | MINOR wording (native check): «бүгінгі бағамен» |
| B-0291 | deposit_real_value | MINOR wording (native check): «бүгінгі бағамен» |
| B-0293 | deposit_real_value | MINOR wording (native check): «бүгінгі бағамен» |
| B-0294 | deposit_real_value | MINOR wording (native check): «бүгінгі бағамен» |
| B-0317 | interest_coverage | MINOR label: interest_coverage is (PBT + finance costs) / finance costs |
| B-0318 | interest_coverage | MINOR label: interest_coverage is (PBT + finance costs) / finance costs |

## Decision for every item

| id | template | topic | difficulty | decision | reason |
|---|---|---|---|---|---|
| B-0001 | roe | banking | easy | keep | all 5 kept (≤ cap 5) |
| B-0002 | roe | banking | easy | keep | all 5 kept (≤ cap 5) |
| B-0003 | roe | banking | easy | keep | all 5 kept (≤ cap 5) |
| B-0004 | roe | banking | easy | keep | all 5 kept (≤ cap 5) |
| B-0005 | roe | banking | easy | keep | all 5 kept (≤ cap 5) |
| B-0006 | roe_avg_equity | banking | medium | keep | all 6 kept (≤ cap 6) |
| B-0007 | roe_avg_equity | banking | medium | keep | all 6 kept (≤ cap 6) |
| B-0008 | roe_avg_equity | banking | medium | keep | all 6 kept (≤ cap 6) |
| B-0009 | roe_avg_equity | banking | medium | keep | all 6 kept (≤ cap 6) |
| B-0010 | roe_avg_equity | banking | medium | keep | all 6 kept (≤ cap 6) |
| B-0011 | roe_avg_equity | banking | medium | keep | all 6 kept (≤ cap 6) |
| B-0012 | roa | banking | medium | keep | all 5 kept (≤ cap 6) |
| B-0013 | roa | banking | medium | keep | all 5 kept (≤ cap 6) |
| B-0014 | roa | banking | medium | keep | all 5 kept (≤ cap 6) |
| B-0015 | roa | banking | medium | keep | all 5 kept (≤ cap 6) |
| B-0016 | roa | banking | medium | keep | all 5 kept (≤ cap 6) |
| B-0017 | capital_adequacy | banking | easy | keep | all 5 kept (≤ cap 5) |
| B-0018 | capital_adequacy | banking | easy | keep | all 5 kept (≤ cap 5) |
| B-0019 | capital_adequacy | banking | easy | keep | all 5 kept (≤ cap 5) |
| B-0020 | capital_adequacy | banking | easy | keep | all 5 kept (≤ cap 5) |
| B-0021 | capital_adequacy | banking | easy | keep | all 5 kept (≤ cap 5) |
| B-0022 | loan_to_deposit | banking | easy | keep | all 5 kept (≤ cap 5) |
| B-0023 | loan_to_deposit | banking | easy | keep | all 5 kept (≤ cap 5) |
| B-0024 | loan_to_deposit | banking | easy | keep | all 5 kept (≤ cap 5) |
| B-0025 | loan_to_deposit | banking | easy | keep | all 5 kept (≤ cap 5) |
| B-0026 | loan_to_deposit | banking | easy | keep | all 5 kept (≤ cap 5) |
| B-0027 | net_interest_margin | banking | medium | keep | all 5 kept (≤ cap 6); MINOR collocation: «шығыс жұмсады» |
| B-0028 | net_interest_margin | banking | medium | keep | all 5 kept (≤ cap 6) |
| B-0029 | net_interest_margin | banking | medium | keep | all 5 kept (≤ cap 6) |
| B-0030 | net_interest_margin | banking | medium | keep | all 5 kept (≤ cap 6); MINOR collocation: «шығыс жұмсады» |
| B-0031 | net_interest_margin | banking | medium | keep | all 5 kept (≤ cap 6) |
| B-0032 | roe_from_income_statement | banking | hard | keep | diversity pick 3/8 in roe_from_income_statement |
| B-0033 | roe_from_income_statement | banking | hard | keep | keep: extra slot to reach 250 (hard group) |
| B-0034 | roe_from_income_statement | banking | hard | keep | diversity pick 4/8 in roe_from_income_statement |
| B-0035 | roe_from_income_statement | banking | hard | keep | diversity pick 6/8 in roe_from_income_statement |
| B-0036 | roe_from_income_statement | banking | hard | keep | diversity pick 8/8 in roe_from_income_statement |
| B-0037 | roe_from_income_statement | banking | hard | drop_cap | cap 8 in roe_from_income_statement: closest to kept B-0041 (distance 0.18) |
| B-0038 | roe_from_income_statement | banking | hard | keep | diversity pick 7/8 in roe_from_income_statement |
| B-0039 | roe_from_income_statement | banking | hard | keep | diversity pick 2/8 in roe_from_income_statement |
| B-0040 | roe_from_income_statement | banking | hard | drop_cap | cap 8 in roe_from_income_statement: closest to kept B-0032 (distance 0.31) |
| B-0041 | roe_from_income_statement | banking | hard | keep | diversity pick 5/8 in roe_from_income_statement |
| B-0042 | roe_from_income_statement | banking | hard | keep | diversity pick 1/8 in roe_from_income_statement |
| B-0043 | roe_from_income_statement | banking | hard | drop_cap | cap 8 in roe_from_income_statement: closest to kept B-0035 (distance 0.19) |
| B-0044 | annuity_payment | loans | medium | drop_cap | cap 6 in annuity_payment: closest to kept B-0047 (distance 0.34) |
| B-0045 | annuity_payment | loans | medium | keep | diversity pick 5/6 in annuity_payment |
| B-0046 | annuity_payment | loans | medium | drop_cap | cap 6 in annuity_payment: closest to kept B-0049 (distance 0.38) |
| B-0047 | annuity_payment | loans | medium | keep | diversity pick 6/6 in annuity_payment |
| B-0048 | annuity_payment | loans | medium | keep | diversity pick 2/6 in annuity_payment |
| B-0049 | annuity_payment | loans | medium | keep | diversity pick 1/6 in annuity_payment |
| B-0050 | annuity_payment | loans | medium | keep | diversity pick 3/6 in annuity_payment |
| B-0051 | annuity_payment | loans | medium | drop_cap | cap 6 in annuity_payment: closest to kept B-0045 (distance 0.32) |
| B-0052 | annuity_payment | loans | medium | keep | diversity pick 4/6 in annuity_payment |
| B-0053 | annuity_total_interest | loans | hard | keep | all 7 kept (≤ cap 8) |
| B-0054 | annuity_total_interest | loans | hard | keep | all 7 kept (≤ cap 8) |
| B-0055 | annuity_total_interest | loans | hard | keep | all 7 kept (≤ cap 8) |
| B-0056 | annuity_total_interest | loans | hard | keep | all 7 kept (≤ cap 8) |
| B-0057 | annuity_total_interest | loans | hard | keep | all 7 kept (≤ cap 8) |
| B-0058 | annuity_total_interest | loans | hard | keep | all 7 kept (≤ cap 8) |
| B-0059 | annuity_total_interest | loans | hard | keep | all 7 kept (≤ cap 8) |
| B-0060 | loan_refinance | loans | hard | keep | all 6 kept (≤ cap 8) |
| B-0061 | loan_refinance | loans | hard | keep | all 6 kept (≤ cap 8) |
| B-0062 | loan_refinance | loans | hard | keep | all 6 kept (≤ cap 8) |
| B-0063 | loan_refinance | loans | hard | keep | all 6 kept (≤ cap 8) |
| B-0064 | loan_refinance | loans | hard | keep | all 6 kept (≤ cap 8) |
| B-0065 | loan_refinance | loans | hard | keep | all 6 kept (≤ cap 8) |
| B-0066 | differentiated_payment | loans | medium | keep | diversity pick 1/6 in differentiated_payment |
| B-0067 | differentiated_payment | loans | medium | keep | diversity pick 6/6 in differentiated_payment |
| B-0068 | differentiated_payment | loans | medium | keep | diversity pick 3/6 in differentiated_payment |
| B-0069 | differentiated_payment | loans | medium | drop_cap | cap 6 in differentiated_payment: closest to kept B-0072 (distance 0.48) |
| B-0070 | differentiated_payment | loans | medium | keep | diversity pick 2/6 in differentiated_payment |
| B-0071 | differentiated_payment | loans | medium | drop_cap | cap 6 in differentiated_payment: closest to kept B-0068 (distance 0.26) |
| B-0072 | differentiated_payment | loans | medium | keep | diversity pick 5/6 in differentiated_payment |
| B-0073 | differentiated_payment | loans | medium | keep | diversity pick 4/6 in differentiated_payment |
| B-0074 | effective_annual_rate | loans | easy | keep | diversity pick 5/5 in effective_annual_rate |
| B-0075 | effective_annual_rate | loans | easy | drop_cap | cap 5 in effective_annual_rate: closest to kept B-0081 (distance 0.64) |
| B-0076 | effective_annual_rate | loans | easy | drop_cap | cap 5 in effective_annual_rate: closest to kept B-0085 (distance 0.00) |
| B-0077 | effective_annual_rate | loans | easy | keep | diversity pick 4/5 in effective_annual_rate |
| B-0078 | effective_annual_rate | loans | easy | drop_cap | cap 5 in effective_annual_rate: closest to kept B-0080 (distance 0.00) |
| B-0079 | effective_annual_rate | loans | easy | drop_cap | cap 5 in effective_annual_rate: closest to kept B-0085 (distance 0.56) |
| B-0080 | effective_annual_rate | loans | easy | keep | diversity pick 3/5 in effective_annual_rate |
| B-0081 | effective_annual_rate | loans | easy | keep | diversity pick 1/5 in effective_annual_rate |
| B-0082 | effective_annual_rate | loans | easy | drop_cap | cap 5 in effective_annual_rate: closest to kept B-0085 (distance 0.55) |
| B-0083 | effective_annual_rate | loans | easy | drop_cap | cap 5 in effective_annual_rate: closest to kept B-0080 (distance 0.53) |
| B-0084 | effective_annual_rate | loans | easy | drop_cap | cap 5 in effective_annual_rate: closest to kept B-0081 (distance 0.74) |
| B-0085 | effective_annual_rate | loans | easy | keep | diversity pick 2/5 in effective_annual_rate |
| B-0086 | effective_annual_rate | loans | easy | drop_cap | cap 5 in effective_annual_rate: closest to kept B-0085 (distance 0.00) |
| B-0087 | npv_3_years | corporate | medium | keep | all 5 kept (≤ cap 6) |
| B-0088 | npv_3_years | corporate | medium | keep | all 5 kept (≤ cap 6) |
| B-0089 | npv_3_years | corporate | medium | keep | all 5 kept (≤ cap 6) |
| B-0090 | npv_3_years | corporate | medium | keep | all 5 kept (≤ cap 6) |
| B-0091 | npv_3_years | corporate | medium | keep | all 5 kept (≤ cap 6) |
| B-0092 | npv_4_years | corporate | medium | keep | all 5 kept (≤ cap 6) |
| B-0093 | npv_4_years | corporate | medium | keep | all 5 kept (≤ cap 6); MINOR realism (unsure): small-business scene with large amounts (peasant farm irrigation 495 mln) |
| B-0094 | npv_4_years | corporate | medium | keep | all 5 kept (≤ cap 6); MINOR realism (unsure): small-business scene with large amounts («шағын кәсіпорын» invests 520 mln) |
| B-0095 | npv_4_years | corporate | medium | keep | all 5 kept (≤ cap 6) |
| B-0096 | npv_4_years | corporate | medium | keep | all 5 kept (≤ cap 6); MINOR realism (unsure): small-business scene with large amounts (peasant farm irrigation 415 mln) |
| B-0097 | npv_5_years | corporate | medium | keep | all 5 kept (≤ cap 6) |
| B-0098 | npv_5_years | corporate | medium | keep | all 5 kept (≤ cap 6) |
| B-0099 | npv_5_years | corporate | medium | keep | all 5 kept (≤ cap 6) |
| B-0100 | npv_5_years | corporate | medium | keep | all 5 kept (≤ cap 6) |
| B-0101 | npv_5_years | corporate | medium | keep | all 5 kept (≤ cap 6) |
| B-0102 | irr_4_years | corporate | medium | keep | all 5 kept (≤ cap 6) |
| B-0103 | irr_4_years | corporate | medium | keep | all 5 kept (≤ cap 6) |
| B-0104 | irr_4_years | corporate | medium | keep | all 5 kept (≤ cap 6) |
| B-0105 | irr_4_years | corporate | medium | keep | all 5 kept (≤ cap 6) |
| B-0106 | irr_4_years | corporate | medium | keep | all 5 kept (≤ cap 6) |
| B-0107 | payback_period | corporate | medium | keep | all 5 kept (≤ cap 6) |
| B-0108 | payback_period | corporate | medium | keep | all 5 kept (≤ cap 6) |
| B-0109 | payback_period | corporate | medium | keep | all 5 kept (≤ cap 6); MINOR realism (unsure): coffee-shop equipment for 90 mln tenge |
| B-0110 | payback_period | corporate | medium | keep | all 5 kept (≤ cap 6) |
| B-0111 | payback_period | corporate | medium | keep | all 5 kept (≤ cap 6) |
| B-0112 | current_ratio | corporate | easy | keep | all 5 kept (≤ cap 5) |
| B-0113 | current_ratio | corporate | easy | keep | all 5 kept (≤ cap 5) |
| B-0114 | current_ratio | corporate | easy | keep | all 5 kept (≤ cap 5) |
| B-0115 | current_ratio | corporate | easy | keep | all 5 kept (≤ cap 5) |
| B-0116 | current_ratio | corporate | easy | keep | all 5 kept (≤ cap 5) |
| B-0117 | debt_to_equity | corporate | easy | keep | all 5 kept (≤ cap 5) |
| B-0118 | debt_to_equity | corporate | easy | keep | all 5 kept (≤ cap 5) |
| B-0119 | debt_to_equity | corporate | easy | keep | all 5 kept (≤ cap 5) |
| B-0120 | debt_to_equity | corporate | easy | keep | all 5 kept (≤ cap 5) |
| B-0121 | debt_to_equity | corporate | easy | keep | all 5 kept (≤ cap 5) |
| B-0122 | ebitda_margin | corporate | hard | keep | all 5 kept (≤ cap 8) |
| B-0123 | ebitda_margin | corporate | hard | keep | all 5 kept (≤ cap 8) |
| B-0124 | ebitda_margin | corporate | hard | keep | all 5 kept (≤ cap 8) |
| B-0125 | ebitda_margin | corporate | hard | keep | all 5 kept (≤ cap 8) |
| B-0126 | ebitda_margin | corporate | hard | keep | all 5 kept (≤ cap 8) |
| B-0127 | npv_derived_cf_3_years | corporate | hard | keep | all 3 kept (≤ cap 8) |
| B-0128 | npv_derived_cf_3_years | corporate | hard | drop_major | MAJOR realism: one bakery oven for 432 mln tenge |
| B-0129 | npv_derived_cf_3_years | corporate | hard | keep | all 3 kept (≤ cap 8) |
| B-0130 | npv_derived_cf_3_years | corporate | hard | drop_major | MAJOR realism: one bakery oven for 192 mln tenge |
| B-0131 | npv_derived_cf_3_years | corporate | hard | keep | all 3 kept (≤ cap 8) |
| B-0132 | vat_from_gross | tax | easy | keep | diversity pick 3/5 in vat_from_gross |
| B-0133 | vat_from_gross | tax | easy | keep | diversity pick 4/5 in vat_from_gross |
| B-0134 | vat_from_gross | tax | easy | keep | diversity pick 2/5 in vat_from_gross |
| B-0135 | vat_from_gross | tax | easy | drop_cap | cap 5 in vat_from_gross: closest to kept B-0132 (distance 0.10) |
| B-0136 | vat_from_gross | tax | easy | keep | diversity pick 1/5 in vat_from_gross |
| B-0137 | vat_from_gross | tax | easy | keep | diversity pick 5/5 in vat_from_gross |
| B-0138 | cit_basic | tax | easy | keep | diversity pick 3/5 in cit_basic |
| B-0139 | cit_basic | tax | easy | keep | diversity pick 4/5 in cit_basic |
| B-0140 | cit_basic | tax | easy | keep | diversity pick 5/5 in cit_basic |
| B-0141 | cit_basic | tax | easy | drop_cap | cap 5 in cit_basic: closest to kept B-0138 (distance 0.13) |
| B-0142 | cit_basic | tax | easy | keep | diversity pick 2/5 in cit_basic |
| B-0143 | cit_basic | tax | easy | keep | diversity pick 1/5 in cit_basic |
| B-0144 | vat_payable | tax | medium | drop_cap | cap 6 in vat_payable: closest to kept B-0147 (distance 0.19) |
| B-0145 | vat_payable | tax | medium | keep | diversity pick 5/6 in vat_payable |
| B-0146 | vat_payable | tax | medium | keep | diversity pick 3/6 in vat_payable |
| B-0147 | vat_payable | tax | medium | keep | diversity pick 2/6 in vat_payable; MINOR realism (unsure): small-business scene with large amounts («шағын дүкен» sells 192 mln a quarter) |
| B-0148 | vat_payable | tax | medium | keep | diversity pick 4/6 in vat_payable |
| B-0149 | vat_payable | tax | medium | keep | diversity pick 6/6 in vat_payable |
| B-0150 | vat_payable | tax | medium | drop_cap | cap 6 in vat_payable: closest to kept B-0147 (distance 0.28) |
| B-0151 | vat_payable | tax | medium | keep | diversity pick 1/6 in vat_payable |
| B-0152 | iit_salary | tax | medium | keep | diversity pick 4/6 in iit_salary |
| B-0153 | iit_salary | tax | medium | drop_cap | cap 6 in iit_salary: closest to kept B-0159 (distance 0.20) |
| B-0154 | iit_salary | tax | medium | keep | diversity pick 5/6 in iit_salary |
| B-0155 | iit_salary | tax | medium | drop_cap | cap 6 in iit_salary: closest to kept B-0158 (distance 0.52) |
| B-0156 | iit_salary | tax | medium | keep | diversity pick 6/6 in iit_salary |
| B-0157 | iit_salary | tax | medium | keep | diversity pick 3/6 in iit_salary |
| B-0158 | iit_salary | tax | medium | keep | diversity pick 1/6 in iit_salary |
| B-0159 | iit_salary | tax | medium | keep | diversity pick 2/6 in iit_salary |
| B-0160 | vat_chain | tax | hard | keep | all 5 kept (≤ cap 8) |
| B-0161 | vat_chain | tax | hard | keep | all 5 kept (≤ cap 8) |
| B-0162 | vat_chain | tax | hard | keep | all 5 kept (≤ cap 8) |
| B-0163 | vat_chain | tax | hard | keep | all 5 kept (≤ cap 8) |
| B-0164 | vat_chain | tax | hard | keep | all 5 kept (≤ cap 8) |
| B-0165 | cit_with_depreciation | tax | hard | keep | all 3 kept (≤ cap 8) |
| B-0166 | cit_with_depreciation | tax | hard | drop_major | MAJOR tax fact: agricultural LLP taxed at 20 %; Tax Code Art. 357 p.2 sub.1 sets 3 % |
| B-0167 | cit_with_depreciation | tax | hard | keep | all 3 kept (≤ cap 8); MINOR exact half before rounding (tolerance accepts both neighbours) |
| B-0168 | cit_with_depreciation | tax | hard | drop_major | MAJOR tax fact: agricultural LLP taxed at 20 %; Tax Code Art. 357 p.2 sub.1 sets 3 % |
| B-0169 | cit_with_depreciation | tax | hard | keep | all 3 kept (≤ cap 8) |
| B-0170 | cit_then_roe | tax | hard | keep | all 5 kept (≤ cap 8) |
| B-0171 | cit_then_roe | tax | hard | keep | all 5 kept (≤ cap 8); MINOR collocation: «шығыс жұмсады» |
| B-0172 | cit_then_roe | tax | hard | keep | all 5 kept (≤ cap 8) |
| B-0173 | cit_then_roe | tax | hard | keep | all 5 kept (≤ cap 8); MINOR collocation: «шығыс жұмсады» |
| B-0174 | cit_then_roe | tax | hard | keep | all 5 kept (≤ cap 8) |
| B-0175 | depreciation_straight_line | depreciation | easy | keep | diversity pick 5/5 in depreciation_straight_line |
| B-0176 | depreciation_straight_line | depreciation | easy | drop_cap | cap 5 in depreciation_straight_line: closest to kept B-0185 (distance 0.58) |
| B-0177 | depreciation_straight_line | depreciation | easy | keep | diversity pick 4/5 in depreciation_straight_line |
| B-0178 | depreciation_straight_line | depreciation | easy | drop_cap | cap 5 in depreciation_straight_line: closest to kept B-0175 (distance 0.77) |
| B-0179 | depreciation_straight_line | depreciation | easy | drop_cap | cap 5 in depreciation_straight_line: closest to kept B-0185 (distance 0.83) |
| B-0180 | depreciation_straight_line | depreciation | easy | keep | diversity pick 1/5 in depreciation_straight_line |
| B-0181 | depreciation_straight_line | depreciation | easy | drop_cap | cap 5 in depreciation_straight_line: closest to kept B-0175 (distance 0.41) |
| B-0182 | depreciation_straight_line | depreciation | easy | drop_cap | cap 5 in depreciation_straight_line: closest to kept B-0185 (distance 0.44) |
| B-0183 | depreciation_straight_line | depreciation | easy | drop_cap | cap 5 in depreciation_straight_line: closest to kept B-0180 (distance 0.70) |
| B-0184 | depreciation_straight_line | depreciation | easy | drop_cap | cap 5 in depreciation_straight_line: closest to kept B-0187 (distance 0.41) |
| B-0185 | depreciation_straight_line | depreciation | easy | keep | diversity pick 3/5 in depreciation_straight_line |
| B-0186 | depreciation_straight_line | depreciation | easy | drop_cap | cap 5 in depreciation_straight_line: closest to kept B-0180 (distance 0.89) |
| B-0187 | depreciation_straight_line | depreciation | easy | keep | diversity pick 2/5 in depreciation_straight_line |
| B-0188 | depreciation_declining_balance | depreciation | medium | drop_cap | cap 6 in depreciation_declining_balance: closest to kept B-0191 (distance 0.45) |
| B-0189 | depreciation_declining_balance | depreciation | medium | drop_cap | cap 6 in depreciation_declining_balance: closest to kept B-0195 (distance 0.54) |
| B-0190 | depreciation_declining_balance | depreciation | medium | keep | diversity pick 4/6 in depreciation_declining_balance |
| B-0191 | depreciation_declining_balance | depreciation | medium | keep | diversity pick 6/6 in depreciation_declining_balance; MINOR purchase timing not stated (first year assumed full) |
| B-0192 | depreciation_declining_balance | depreciation | medium | keep | diversity pick 2/6 in depreciation_declining_balance; MINOR purchase timing not stated (first year assumed full) |
| B-0193 | depreciation_declining_balance | depreciation | medium | keep | diversity pick 1/6 in depreciation_declining_balance; MINOR exact half before rounding (tolerance accepts both neighbours) |
| B-0194 | depreciation_declining_balance | depreciation | medium | keep | diversity pick 3/6 in depreciation_declining_balance; MINOR purchase timing not stated (first year assumed full) |
| B-0195 | depreciation_declining_balance | depreciation | medium | keep | diversity pick 5/6 in depreciation_declining_balance; MINOR purchase timing not stated (first year assumed full) |
| B-0196 | book_value_straight_line | depreciation | medium | keep | diversity pick 2/6 in book_value_straight_line |
| B-0197 | book_value_straight_line | depreciation | medium | keep | diversity pick 6/6 in book_value_straight_line |
| B-0198 | book_value_straight_line | depreciation | medium | keep | diversity pick 4/6 in book_value_straight_line |
| B-0199 | book_value_straight_line | depreciation | medium | drop_cap | cap 6 in book_value_straight_line: closest to kept B-0202 (distance 0.24) |
| B-0200 | book_value_straight_line | depreciation | medium | drop_cap | cap 6 in book_value_straight_line: closest to kept B-0203 (distance 0.69) |
| B-0201 | book_value_straight_line | depreciation | medium | keep | diversity pick 1/6 in book_value_straight_line |
| B-0202 | book_value_straight_line | depreciation | medium | keep | diversity pick 5/6 in book_value_straight_line |
| B-0203 | book_value_straight_line | depreciation | medium | keep | diversity pick 3/6 in book_value_straight_line |
| B-0204 | asset_sale_result | depreciation | hard | drop_major | MAJOR realism: equipment sold after 2 years for more than its cost (5 316 000 > 5 250 000) |
| B-0205 | asset_sale_result | depreciation | hard | keep | diversity pick 6/8 in asset_sale_result |
| B-0206 | asset_sale_result | depreciation | hard | keep | diversity pick 3/8 in asset_sale_result |
| B-0207 | asset_sale_result | depreciation | hard | drop_cap | cap 8 in asset_sale_result: closest to kept B-0213 (distance 0.07) |
| B-0208 | asset_sale_result | depreciation | hard | drop_cap | cap 8 in asset_sale_result: closest to kept B-0216 (distance 0.22) |
| B-0209 | asset_sale_result | depreciation | hard | drop_cap | cap 8 in asset_sale_result: closest to kept B-0213 (distance 0.19) |
| B-0210 | asset_sale_result | depreciation | hard | keep | keep: extra slot to reach 250 (hard group) |
| B-0211 | asset_sale_result | depreciation | hard | keep | diversity pick 2/8 in asset_sale_result |
| B-0212 | asset_sale_result | depreciation | hard | keep | diversity pick 1/8 in asset_sale_result |
| B-0213 | asset_sale_result | depreciation | hard | keep | diversity pick 4/8 in asset_sale_result |
| B-0214 | asset_sale_result | depreciation | hard | keep | diversity pick 8/8 in asset_sale_result |
| B-0215 | asset_sale_result | depreciation | hard | keep | diversity pick 5/8 in asset_sale_result |
| B-0216 | asset_sale_result | depreciation | hard | keep | diversity pick 7/8 in asset_sale_result |
| B-0217 | pension_contributions_total | pensions | easy | keep | diversity pick 1/5 in pension_contributions_total |
| B-0218 | pension_contributions_total | pensions | easy | drop_cap | cap 5 in pension_contributions_total: closest to kept B-0221 (distance 0.79) |
| B-0219 | pension_contributions_total | pensions | easy | keep | diversity pick 3/5 in pension_contributions_total |
| B-0220 | pension_contributions_total | pensions | easy | drop_cap | cap 5 in pension_contributions_total: closest to kept B-0226 (distance 0.27) |
| B-0221 | pension_contributions_total | pensions | easy | keep | diversity pick 2/5 in pension_contributions_total |
| B-0222 | pension_contributions_total | pensions | easy | drop_cap | cap 5 in pension_contributions_total: closest to kept B-0219 (distance 1.06) |
| B-0223 | pension_contributions_total | pensions | easy | drop_cap | cap 5 in pension_contributions_total: closest to kept B-0226 (distance 0.82) |
| B-0224 | pension_contributions_total | pensions | easy | keep | diversity pick 5/5 in pension_contributions_total |
| B-0225 | pension_contributions_total | pensions | easy | drop_cap | cap 5 in pension_contributions_total: closest to kept B-0219 (distance 0.68) |
| B-0226 | pension_contributions_total | pensions | easy | keep | diversity pick 4/5 in pension_contributions_total |
| B-0227 | pension_contributions_total | pensions | easy | drop_cap | cap 5 in pension_contributions_total: closest to kept B-0224 (distance 0.78) |
| B-0228 | pension_contributions_total | pensions | easy | drop_cap | cap 5 in pension_contributions_total: closest to kept B-0219 (distance 0.95) |
| B-0229 | pension_contributions_total | pensions | easy | drop_cap | cap 5 in pension_contributions_total: closest to kept B-0226 (distance 0.06) |
| B-0230 | pension_savings_growth | pensions | medium | drop_cap | cap 6 in lump_sum_fv: closest to kept B-0233 (distance 0.25) |
| B-0231 | pension_savings_growth | pensions | medium | keep | diversity pick 2/6 in lump_sum_fv |
| B-0232 | pension_savings_growth | pensions | medium | drop_cap | cap 6 in lump_sum_fv: closest to kept B-0235 (distance 0.42) |
| B-0233 | pension_savings_growth | pensions | medium | keep | diversity pick 5/6 in lump_sum_fv |
| B-0234 | pension_savings_growth | pensions | medium | drop_cap | cap 6 in lump_sum_fv: closest to kept B-0231 (distance 0.83) |
| B-0235 | pension_savings_growth | pensions | medium | keep | diversity pick 6/6 in lump_sum_fv; MINOR wording: rate «қосылып» to an amount |
| B-0236 | pension_fv_contributions | pensions | medium | keep | all 5 kept (≤ cap 6) |
| B-0237 | pension_fv_contributions | pensions | medium | keep | all 5 kept (≤ cap 6) |
| B-0238 | pension_fv_contributions | pensions | medium | keep | all 5 kept (≤ cap 6) |
| B-0239 | pension_fv_contributions | pensions | medium | keep | all 5 kept (≤ cap 6) |
| B-0240 | pension_fv_contributions | pensions | medium | keep | all 5 kept (≤ cap 6) |
| B-0241 | pension_fv_total | pensions | medium | keep | all 5 kept (≤ cap 6) |
| B-0242 | pension_fv_total | pensions | medium | keep | all 5 kept (≤ cap 6) |
| B-0243 | pension_fv_total | pensions | medium | keep | all 5 kept (≤ cap 6) |
| B-0244 | pension_fv_total | pensions | medium | keep | all 5 kept (≤ cap 6) |
| B-0245 | pension_fv_total | pensions | medium | keep | all 5 kept (≤ cap 6) |
| B-0246 | pension_real_value | pensions | hard | drop_cap | cap 8 in pension_real_value: closest to kept B-0250 (distance 0.22) |
| B-0247 | pension_real_value | pensions | hard | keep | diversity pick 1/8 in pension_real_value; MINOR wording (native check): «бүгінгі бағамен» |
| B-0248 | pension_real_value | pensions | hard | drop_cap | cap 8 in pension_real_value: closest to kept B-0256 (distance 0.24) |
| B-0249 | pension_real_value | pensions | hard | drop_cap | cap 8 in pension_real_value: closest to kept B-0255 (distance 0.29) |
| B-0250 | pension_real_value | pensions | hard | keep | diversity pick 8/8 in pension_real_value; MINOR wording (native check): «бүгінгі бағамен» |
| B-0251 | pension_real_value | pensions | hard | drop_cap | cap 8 in pension_real_value: closest to kept B-0255 (distance 0.16) |
| B-0252 | pension_real_value | pensions | hard | keep | diversity pick 6/8 in pension_real_value; MINOR wording (native check): «бүгінгі бағамен» |
| B-0253 | pension_real_value | pensions | hard | keep | keep: extra slot to reach 250 (hard group); MINOR wording (native check): «бүгінгі бағамен» |
| B-0254 | pension_real_value | pensions | hard | keep | diversity pick 2/8 in pension_real_value; MINOR wording (native check): «бүгінгі бағамен» |
| B-0255 | pension_real_value | pensions | hard | keep | diversity pick 4/8 in pension_real_value; MINOR wording (native check): «бүгінгі бағамен» |
| B-0256 | pension_real_value | pensions | hard | keep | diversity pick 5/8 in pension_real_value; MINOR wording (native check): «бүгінгі бағамен» |
| B-0257 | pension_real_value | pensions | hard | keep | diversity pick 7/8 in pension_real_value; MINOR wording (native check): «бүгінгі бағамен» |
| B-0258 | pension_real_value | pensions | hard | keep | diversity pick 3/8 in pension_real_value; MINOR wording (native check): «бүгінгі бағамен» |
| B-0259 | compound_interest | personal_finance | medium | drop_cap | cap 6 in lump_sum_fv: closest to kept B-0262 (distance 0.30) |
| B-0260 | compound_interest | personal_finance | medium | drop_cap | cap 6 in lump_sum_fv: closest to kept B-0263 (distance 1.08) |
| B-0261 | compound_interest | personal_finance | medium | drop_cap | cap 6 in lump_sum_fv: closest to kept B-0264 (distance 0.45) |
| B-0262 | compound_interest | personal_finance | medium | keep | diversity pick 3/6 in lump_sum_fv |
| B-0263 | compound_interest | personal_finance | medium | keep | diversity pick 1/6 in lump_sum_fv |
| B-0264 | compound_interest | personal_finance | medium | keep | diversity pick 4/6 in lump_sum_fv |
| B-0265 | present_value | personal_finance | easy | keep | diversity pick 3/5 in present_value |
| B-0266 | present_value | personal_finance | easy | keep | diversity pick 1/5 in present_value |
| B-0267 | present_value | personal_finance | easy | keep | diversity pick 2/5 in present_value |
| B-0268 | present_value | personal_finance | easy | drop_cap | cap 5 in present_value: closest to kept B-0265 (distance 0.50) |
| B-0269 | present_value | personal_finance | easy | keep | diversity pick 4/5 in present_value |
| B-0270 | present_value | personal_finance | easy | keep | diversity pick 5/5 in present_value |
| B-0271 | present_value | personal_finance | easy | drop_cap | cap 5 in present_value: closest to kept B-0265 (distance 0.36) |
| B-0272 | compound_vs_simple | personal_finance | medium | drop_major | MAJOR ambiguity: «депозитке қосылмайды» + «жинақталған сома» allows a second reading (FV − P) |
| B-0273 | compound_vs_simple | personal_finance | medium | keep | all 2 kept (≤ cap 6) |
| B-0274 | compound_vs_simple | personal_finance | medium | drop_major | MAJOR (sibling of B-0272): «екінші депозиттегі сома» for simple interest, same ambiguity, milder |
| B-0275 | compound_vs_simple | personal_finance | medium | drop_major | MAJOR ambiguity: «депозитке қосылмайды» + «жинақталған сома» allows a second reading (FV − P) |
| B-0276 | compound_vs_simple | personal_finance | medium | keep | all 2 kept (≤ cap 6) |
| B-0277 | real_return | personal_finance | easy | drop_cap | cap 5 in real_return: closest to kept B-0280 (distance 0.30) |
| B-0278 | real_return | personal_finance | easy | keep | diversity pick 5/5 in real_return |
| B-0279 | real_return | personal_finance | easy | keep | diversity pick 1/5 in real_return |
| B-0280 | real_return | personal_finance | easy | keep | diversity pick 2/5 in real_return |
| B-0281 | real_return | personal_finance | easy | keep | diversity pick 3/5 in real_return |
| B-0282 | real_return | personal_finance | easy | keep | diversity pick 4/5 in real_return |
| B-0283 | deposit_real_value | personal_finance | hard | keep | diversity pick 3/8 in deposit_real_value; MINOR wording (native check): «бүгінгі бағамен» |
| B-0284 | deposit_real_value | personal_finance | hard | keep | diversity pick 2/8 in deposit_real_value; MINOR wording (native check): «бүгінгі бағамен» |
| B-0285 | deposit_real_value | personal_finance | hard | keep | diversity pick 4/8 in deposit_real_value; MINOR wording (native check): «бүгінгі бағамен» |
| B-0286 | deposit_real_value | personal_finance | hard | keep | diversity pick 5/8 in deposit_real_value; MINOR wording (native check): «бүгінгі бағамен» |
| B-0287 | deposit_real_value | personal_finance | hard | drop_cap | cap 8 in deposit_real_value: closest to kept B-0285 (distance 0.23) |
| B-0288 | deposit_real_value | personal_finance | hard | drop_cap | cap 8 in deposit_real_value: closest to kept B-0286 (distance 0.29) |
| B-0289 | deposit_real_value | personal_finance | hard | keep | diversity pick 7/8 in deposit_real_value; MINOR wording (native check): «бүгінгі бағамен» |
| B-0290 | deposit_real_value | personal_finance | hard | drop_cap | cap 8 in deposit_real_value: closest to kept B-0286 (distance 0.36) |
| B-0291 | deposit_real_value | personal_finance | hard | keep | diversity pick 1/8 in deposit_real_value; MINOR wording (native check): «бүгінгі бағамен» |
| B-0292 | deposit_real_value | personal_finance | hard | drop_cap | cap 8 in deposit_real_value: closest to kept B-0294 (distance 0.19) |
| B-0293 | deposit_real_value | personal_finance | hard | keep | diversity pick 6/8 in deposit_real_value; MINOR wording (native check): «бүгінгі бағамен» |
| B-0294 | deposit_real_value | personal_finance | hard | keep | diversity pick 8/8 in deposit_real_value; MINOR wording (native check): «бүгінгі бағамен» |
| B-0295 | deposit_real_value | personal_finance | hard | drop_cap | cap 8 in deposit_real_value: closest to kept B-0289 (distance 0.30) |
| B-0296 | savings_goal_monthly | personal_finance | medium | keep | all 5 kept (≤ cap 6) |
| B-0297 | savings_goal_monthly | personal_finance | medium | keep | all 5 kept (≤ cap 6) |
| B-0298 | savings_goal_monthly | personal_finance | medium | keep | all 5 kept (≤ cap 6) |
| B-0299 | savings_goal_monthly | personal_finance | medium | keep | all 5 kept (≤ cap 6) |
| B-0300 | savings_goal_monthly | personal_finance | medium | keep | all 5 kept (≤ cap 6) |
| B-0301 | equity_to_assets (real) | banking | easy | keep | real-data item (not capped) |
| B-0302 | equity_to_assets (real) | banking | easy | keep | real-data item (not capped) |
| B-0303 | equity_to_assets (real) | banking | easy | keep | real-data item (not capped) |
| B-0304 | debt_to_equity (real) | banking | easy | keep | real-data item (not capped) |
| B-0305 | debt_to_equity (real) | banking | easy | keep | real-data item (not capped) |
| B-0306 | debt_to_equity (real) | banking | easy | keep | real-data item (not capped) |
| B-0307 | loan_to_deposit (real) | banking | easy | keep | real-data item (not capped) |
| B-0308 | loan_to_deposit (real) | banking | easy | keep | real-data item (not capped) |
| B-0309 | loan_to_deposit (real) | banking | easy | keep | real-data item (not capped) |
| B-0310 | loan_to_deposit (real) | banking | easy | drop_major | MAJOR leakage: Halyk AR 2023 p.10 prints loans/deposits 85 %, the item's answer |
| B-0311 | loan_to_deposit (real) | banking | easy | keep | real-data item (not capped) |
| B-0312 | equity_to_assets (real) | corporate | easy | keep | real-data item (not capped) |
| B-0313 | equity_to_assets (real) | corporate | easy | keep | real-data item (not capped) |
| B-0314 | equity_to_assets (real) | corporate | easy | keep | real-data item (not capped) |
| B-0315 | debt_to_equity (real) | corporate | easy | keep | real-data item (not capped) |
| B-0316 | debt_to_equity (real) | corporate | easy | keep | real-data item (not capped) |
| B-0317 | interest_coverage (real) | corporate | medium | keep | real-data item (not capped); MINOR label: interest_coverage is (PBT + finance costs) / finance costs |
| B-0318 | interest_coverage (real) | corporate | medium | keep | real-data item (not capped); MINOR label: interest_coverage is (PBT + finance costs) / finance costs |
| B-0319 | real_return (real) | pensions | easy | keep | real-data item (not capped) |
| B-0320 | real_return (real) | pensions | easy | keep | real-data item (not capped) |
| B-0321 | real_return (real) | pensions | easy | keep | real-data item (not capped) |
| B-0322 | real_return (real) | pensions | easy | keep | real-data item (not capped) |

## Metadata fix (2026-12-14, after selection)

All 22 real-data figures (B-0301 to B-0322) were compared with the rendered PDF pages (Otbasy AR 2025
p.42, Halyk AR 2023 p.6, KazTransOil AR 2023 pp.105, 120, 121, ENPF AR 2025 p.26) and all match.
`real_data.yaml` records this as `pdf_checked: 2026-12-14`, and `needs_manual_check` is now `false`
on those items. No question, answer or selection changed.
