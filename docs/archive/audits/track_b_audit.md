# Track B audit (read-only, pre-freeze)

Date: 2026-12-14. Branch `claude/project-thread-12nsfh` at `8b80cef`. Independent audit; no item, template or code was changed.

## 0. Which file was audited

**There is no filtered 150-item set yet.** The only Track B item file on any branch is `benchmark/track_b/items.jsonl` (identical on `main`, `track-b-build` and this branch). It holds **322 candidates**: 300 template items (B-0001 to B-0300) and 22 real-data items (B-0301 to B-0322). Every item has `split: null`. `docs/prompts/track_b_build.md` says the set is "filtered to 150 after native-speaker review", so the 150 have not been chosen. I audited all 322, and §5 suggests which items to drop first when filtering.

Method:

- I recomputed every answer in Python from the **stem text only**. A parser uses each template wording as a scaffold to find the numbers in the rendered question; for the 22 real-data items it uses the `question` in `real_data.yaml`. The formulas are written fresh, I didn't import `solvers.py` or read `params`, and rounding is `Decimal` half-up. Script: `/private/tmp/claude-501/s/813543295587/scratchpad/recompute.py`.
- I read every template wording in `templates_kk.yaml` and every real-data question, with the style guide §2–§8 as the reference.
- I checked the tax rates against the extracted Tax Code 2026 text (`extract/out/tax_code_2026/kk.md`, Art. 357).
- I checked the real-data figures against their CSVs in `extract/out/` and searched the source reports for the answers they would leak.

## 1. Summary

| | Count |
|---|---|
| Items audited | 322 (300 template + 22 real-data) |
| Answers matching my recomputation | **322 / 322** (stems parsed for all 322; no render drift between stem and `params`) |
| Rounding sentence present and equal to `round`; tolerance = ½ unit of the last digit | 322 / 322 |
| CRITICAL | **0** |
| MAJOR | **8 items** (5 issues; 3 of them template-level) |
| MINOR | **53 items** (mostly template-level wording; 26 of them are a single native-speaker query) |
| Clean (no finding) | **261** |

Tax rates in the stems match the Tax Code 2026. VAT is 16% (Art. 503). CIT is 20% general and 25% for second-tier banks (Art. 357 p.2 sub.4–5). IIT is 10%, and every salary is below the 8 500 MRP threshold. МЗЖ is 10%. The bank items say that 25% on the whole profit is a simplification; that is acceptable. All 22 real-data figures match their CSV cells (Otbasy p.42, Halyk p.6, KazTransOil p.105/120/121, ENPF p.26).

## 2. Findings

Answers: "mine" is my recomputation, "stored" is `answer_numeric`. Rows marked *(unsure)* are judgement calls.

| item_id | severity | category | problem | mine vs stored | suggested fix |
|---|---|---|---|---|---|
| B-0310 | MAJOR | real-data leakage | Halyk AR 2023 p.10 prints «кредиттер / депозиттер – 85 %», the same value the item asks for (84,95 → 85,0%). README and real_data.yaml say every real-data item asks for a ratio the report does **not** print. A model that memorised the report answers without calculating. | 85,0 vs 85,0 ✔ | Drop it, or replace it with a ratio the report doesn't print (e.g. equity / total assets, 2 476 954 / 15 494 368). Keep B-0311 (2022, 74,8%; not printed in this report). |
| B-0166, B-0168 | MAJOR | factual tax / realism (template `cit_with_depreciation` w1) | The payer is «ауыл шаруашылығы кәсіпорны (ЖШС, салықты жалпыға бірдей белгіленген тәртіппен төлейді)», taxed at 20%. Tax Code 2026 Art. 357 p.2 sub.1 sets CIT at **3%** for legal entities producing agricultural products, on that activity, inside the general regime. So the parenthesis doesn't make 20% correct. The stem states 20%, so there is still one computable answer, but the item teaches a wrong rate and a tax-literate solver may object. | 128,10 vs 128,10 ✔; 10,63 vs 10,63 ✔ | Change the wording-1 scenario to a non-agricultural payer (e.g. a logistics or construction LLP in Turkistan). Don't switch to 3%, because the other wording uses 20% and both wordings must give the same answer. |
| B-0128, B-0130 | MAJOR | unrealistic numbers (template `npv_derived_cf_3_years` w1) | «Алматыдағы наубайхана жаңа пеш» costs 432 and 192 млн теңге, with bakery revenue of 390–475 млн теңге a year. One oven at about $0.4–0.9 million is not realistic. The wording uses the full `investment` range of 60–600. | −110,13 vs −110,13 ✔; −37,48 vs −37,48 ✔ | Change the scenario to something that fits 60–600 млн (e.g. «нан зауыты жаңа өндіріс желісін»), or give wording 1 its own lower range. All wordings share the variables, though, so changing the scenario is simpler. |
| B-0204 | MAJOR | unrealistic numbers (template `asset_sale_result`) | Equipment bought for 5 250 000 is sold after 2 years for **5 316 000**, more than it cost new (book value 4 252 500). `sale_ratio` goes up to 140% of book value, so with low `db_rate` and small `n` the sale price can exceed the cost. | 1 063 500 vs 1 063 500 ✔ | Drop or resample the item; add the constraint `sale_price < cost` (or cap `sale_ratio` when book value / cost > 0,7). |
| B-0272, B-0275 | MAJOR *(unsure; could be CRITICAL)* | ambiguity (template `compound_vs_simple` w0) | Option (2): «сыйақы … тек бастапқы салынған сомаға есептеледі **және депозитке қосылмайды**». The question then asks for the «жинақталған сома» under option 2. A careful solver can read option 2's accumulated amount as the deposit balance P (interest paid out, not added), which gives FV − P instead of FV − P(1 + rN). For B-0272 that is 1 931 271 instead of 886 471. | 886 471 vs 886 471 ✔; 1 162 471 vs 1 162 471 ✔ (intended reading) | Reword option 2, e.g. «(2) сыйақы жыл сайын тек бастапқы сомаға есептеледі (жай пайыз), барлық сыйақы мерзім соңында бастапқы сомамен бірге төленеді». Ask for «мерзім соңында салымшы алатын жалпы сома». |
| B-0274 | MINOR *(unsure)* | ambiguity, milder (`compound_vs_simple` w2) | «екінші депозиттегі сома» for a simple-interest deposit: the same question of whether the interest stays in the deposit. The phrase «жай пайызбен есептелетін депозит» makes the intended reading more likely. | 757 323 vs 757 323 ✔ | Same rewording as w0. |
| B-0167, B-0168, B-0193, B-0209 | MINOR | exact half before rounding | Unrounded values 132,725; 10,625; 970 312,5; −556 437,5. The stored answers use half-up (away from zero for B-0209). Grading tolerance accepts both neighbours, so no correct solver loses the point. The stored «answer» string is one of two defensible roundings, though, and B-0209 needs the README's "half away from zero" convention. | match | Optional: resample these four, or add a check that rejects \|frac − 0,5\| < 1e-9 at generation. |
| B-0246–B-0258, B-0283–B-0295 (26 items) | MINOR *(native check)* | wording (`pension_real_value`, `deposit_real_value`) | «… бүгінгі **бағамен** қанша теңгеге тең» is grammatical (баға + мен), but «бағам» means *exchange rate*, and the plural «бүгінгі бағалармен» / «бүгінгі баға деңгейімен» may read more naturally. Not wrong; one query to the native reviewer covers all 26. | match | Ask the reviewer once; change the template if they prefer another form. |
| B-0232, B-0235 | MINOR | wording (`pension_savings_growth` w2) | «әр айдың соңында шоттағы сомаға жылдық мөлшерлеменің он екіден бір бөлігі **қосылып**» literally adds a *rate* to an *amount*. The meaning is clear, but it is loose. | match | «…шоттағы сомаға жылдық мөлшерлеменің он екіден бір бөлігі бойынша кіріс қосылып…» |
| B-0027, B-0030, B-0171, B-0173 | MINOR | collocation (`net_interest_margin` w0, `cit_then_roe` w1) | «пайыздық шығыс **жұмсады**» / «шегерілетін шығыс **жұмсады**» («spent an expense») is redundant. | match | «… пайыздық шығысы … болды» / «шегерілетін шығыстары … құрады». |
| B-0188, B-0189, B-0191, B-0192, B-0194, B-0195 | MINOR | timing not stated (`depreciation_declining_balance` w0/w1) | The purchase date is not given. «жыл басындағы баланстық құн» implies purchase at the start of year 1, but nothing says the first year is a full year. Wording 2 has the same gap; the risk is low. | match | Add «Көлік құралы 1-жылдың басында сатып алынды» (as `cit_with_depreciation` does). |
| B-0076/B-0085/B-0086, B-0078/B-0080, B-0082/B-0083 | MINOR | near-duplicates (`effective_annual_rate`) | Only two inputs (rate, m), and 13 items. Pairs with the same m and rates 0,5–1 pp apart are near-identical. | match | When filtering to 150, keep at most 2–3 `effective_annual_rate` items, with different m. |
| B-0109; B-0200 | MINOR *(unsure)* | realism | Coffee-shop equipment for 90 млн теңге (`payback_period` w2, range up to 400 млн). Bakery oven for 88,8 млн теңге (`book_value_straight_line` w1). High but conceivable. | match | Change the scenario («шағын өндіріс цехы») or lower the range for those wordings. |
| B-0317, B-0318 | MINOR | real-data label | Solver `interest_coverage` = (PBT + finance costs) / finance costs. KazTransOil's PBT includes 10,3 bn finance income and a 16,9 bn joint-venture share, so this is not a true interest-coverage ratio. The stem spells out the formula and doesn't name it, so the item is correct; only the metadata name misleads. | 6,69 vs 6,69 ✔; 6,22 vs 6,22 ✔ | Rename the solver/label (e.g. `pbt_plus_fc_over_fc`), or use operating profit + finance costs if a real coverage ratio is wanted. |

### Checked and found fine (not findings)

- Every rate is said to be annual and nominal; capitalisation is stated wherever it matters; loan payments are at month end with no fees; cash flows are at year end with investment at time 0. Annuity-total and refinance items say not to round the intermediate payment.
- Sign-neutral endings where the result can be negative (NPV, asset sale, real return).
- ЖТСМ is never used for the textbook effective rate (§5.1).
- No suffix sits directly on a bare number. `%-ы`, `%-ға`, `%-ына` follow «пайыз» (§3.3 Rule 2). Ordinals use a hyphen (`{k}-айдағы`, `4-жыл`). Abbreviation suffixes are right (ҚҚС-ты, БЖЗҚ-ға). There is no plural after numerals.
- IRR cash flows are conventional (one sign change), so the IRR is unique; my bisection matches to 2 decimals.
- No sentence is over 35 words once list lines are split (§3.4).
- ENPF items: the report prints only the approximate gap («инфляциядан 4,9 пайыздық тармаққа төмен»). The items ask for the exact formula, so the printed figure doesn't leak the answer.
- Value ranges are realistic. Loan rates are 14–28%, deposit rates 10–18% and discount rates 10–22%, all near the NBK base rate. Bank sizes (equity up to 3 трлн, assets up to 15 трлн) are at Halyk scale. Salaries are 150 000–1 500 000 теңге.

## 3. Patterns that repeat

1. **Scenario words stretched over generic ranges (template level).** Several wordings add a concrete scene (bakery, coffee shop, farm) to variables sampled over a range sized for a large company. This caused B-0128/B-0130 (MAJOR) and B-0109/B-0200 (MINOR). Before filtering, check each scene against the min and max of its variables, the same way the §4.5 render check works.
2. **Missing cross-variable constraint in `asset_sale_result`.** The book value can sit close to cost and `sale_ratio` can be 140%, so "sale price > purchase price" can occur. One constraint fixes it (B-0204).
3. **The tax-regime label conflicts with the stated rate** (`cit_with_depreciation` w1). This is the only place where a scenario implies a different statutory rate (agricultural producers, 3%). `cit_then_roe` (non-bank LLP) and `roe_from_income_statement` (25% for banks, stated as a simplification) are fine.
4. **"Not added to the deposit" vs "accumulated amount"** (`compound_vs_simple` w0/w2). Wording 1 («күрделі пайызбен … және жай пайызбен есептелген … сомалардың айырмасы») is clear; the other two wordings are the risk.
5. **Exact-half values** appear in 4/322 items. Grading is safe thanks to the tolerance, but a one-line generator check would remove them.
6. **The real-data "not printed" claim** was only partly true: Halyk's highlights page prints LTD. The other 21 items passed my search for printed answers (exact figures and nearby roundings).

## 4. Balance

**Topic × difficulty (all 322):**

| topic | easy | medium | hard | total |
|---|---|---|---|---|
| banking | 26 | 16 | 12 | 54 (11 real-data) |
| loans | 13 | 17 | 13 | 43 |
| corporate | 15 | 27 | 10 | 52 (7 real-data) |
| tax | 12 | 16 | 15 | 43 |
| depreciation | 13 | 16 | 13 | 42 |
| pensions | 17 | 16 | 13 | 46 (4 real-data) |
| personal_finance | 13 | 16 | 13 | 42 |
| **total** | **109 (34%)** | **124 (39%)** | **89 (28%)** | 322 |

Template items alone: 89 / 122 / 89 (30 / 41 / 30%), on target. Every real-data item is easy except the two KazTransOil items, which are medium. Including them pushes banking and corporate toward easy.

**Per template:** 45 solvers (43 templates plus `equity_to_assets` and `interest_coverage`). The largest are six templates with 13 each: `effective_annual_rate`, `depreciation_straight_line`, `asset_sale_result`, `pension_contributions_total`, `pension_real_value`, `deposit_real_value`. 19 templates sit at the floor of 5, among them every NPV template, IRR, payback, EBITDA, `vat_chain` and the `cit_*` hard templates. The largest share is 13/322 = 4%, below the 10% cap. The over-represented templates are mostly the simplest ones, used to fill the easy and hard quotas. That works for 322 candidates, but the 150 should not inherit it.

**Wordings:** rotated evenly within each template (difference ≤ 1, except `capital_adequacy`, NPV and similar, where 2/2/1 at n = 5 is unavoidable).

**Difficulty labels.** All follow style guide §6. Borderline but defensible: `vat_chain` and `cit_with_depreciation` as hard (purchase cost, then sale price, then payable; depreciation, then taxable income, then CIT); `irr_4_years` as medium (one equation, but iterative). Corporate has only 2 hard templates (10 items), the fewest of any topic.

**Filtering to 150.** 45 solvers × 3 = 135 slots, so keep about 3 per template and give the remaining ~15 to the multi-step templates that sit at the floor (NPV-derived, `loan_refinance`, `ebitda_margin`, `vat_chain`). Cut the 13-item easy fillers to 2–3 each, and keep at most 4–5 real-data items (dropping B-0310).

## 5. Priority list for the native reviewer

In order:

1. **B-0272, B-0275, B-0274**: the `compound_vs_simple` simple-interest wording (does «депозитке қосылмайды» + «жинақталған сома» read as P + interest?).
2. **B-0166, B-0168**: agricultural-LLP CIT scenario; confirm the rewrite of the scenario.
3. **B-0128, B-0130, B-0204**: unrealistic scenarios; resample or rewrite.
4. **B-0310**: drop or replace (leakage).
5. **«бүгінгі бағамен»** (one decision for B-0246–B-0258, B-0283–B-0295).
6. **B-0232/B-0235** («мөлшерлеменің … бөлігі қосылып»), **B-0027/B-0030/B-0171/B-0173** («шығыс жұмсады»).
7. Template terms the generator flagged as not in §2 (178 `term_not_in_style_guide` warnings across the set). The highest-value ones to confirm: «тәуекел дәрежесі бойынша өлшенген активтер», «пайыздық кіріс әкелетін активтер», «D/E коэффициенті», «жинақталған амортизация», МЗЖ vs ОЗЖ, «ҚҚС-ты» vs «ҚҚС-ны».
8. One item per paraphrase wording, to confirm each paraphrase defines the same quantity. I found no mismatch; the paraphrase warnings are on 103 items.

The two KazTransOil "interest coverage" items (B-0317, B-0318) and the declining-balance timing items are code or metadata fixes, not native-speaker questions.

## 6. Addendum: selection (2026-12-14)

The final set was selected from this audit by `track_b/select.py`; see `track_b/SELECTION.md`.

- Dropped as MAJOR: the 8 MAJOR items above plus B-0274 (same ambiguity as B-0272/B-0275, milder). The sibling check found no other item with a MAJOR flaw.
- New MINOR flags (unsure, realism: small-business scenes with large amounts), found in the sibling scan: B-0093, B-0096 (peasant-farm irrigation 415–495 mln), B-0094 («шағын кәсіпорын» invests 520 mln), B-0144, B-0147, B-0150 («шағын дүкен» sells 111–192 mln a quarter).
- The `effective_annual_rate` near-duplicate pairs are resolved by selection: at most one item of each pair is kept.
- `recompute_b.py` (this audit's script, now `benchmark/track_b/verify.py`) confirms 322/322 on all candidates and 247/247 on the kept set.
- 2026-12-14, 247 → 250: `select.py --extra` keeps one more item (the next greedy pick) in three hard groups: B-0033 (`roe_from_income_statement`), B-0210 (`asset_sale_result`), B-0253 (`pension_real_value`, carries the template-wide «бүгінгі бағамен» MINOR flag; accepted). `recompute_b.py --kept`: 250/250.
