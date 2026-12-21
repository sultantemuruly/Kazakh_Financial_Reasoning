# dataset2 language review (round 1)

The Kazakh wording in [`../templates_kk.yaml`](../templates_kk.yaml) was reviewed by an LLM on 2026-12-18, with prompt v2 of [`docs/prompts/dataset2_language_review.md`](../../../docs/prompts/dataset2_language_review.md). The reviewer saw the style guide, the template file and a sample of 2 rendered examples per template (wordings 0 and 1, 170 lines, built as the prompt describes). It was rendered from the templates before the fixes below, so a new run gives different text; the file was removed from the repo to save space and is in git history at 5fccbaf (`datasets/dataset2/review/review_sample.jsonl`). It has not been checked by a native speaker.

- [`llm_review_v2.json`](llm_review_v2.json) (all 85 templates, in template-file order): the reviewer's output as returned, one object per template, cleaned only of pasting artefacts. It arrived in two parts (the first 10 templates, then the other 75) and was merged into one file.

## Coverage

All **85 templates** were reviewed, in two parts: 6 pass, 59 minor, 20 fix, with 304 issues. The first chunk (`bank_roe_avg_equity`, `bank_roa`, `bank_capital_adequacy`, `bank_loan_to_deposit`, `bank_nim`, `bank_profit_then_roe`, `cost_to_income`, `npl_and_coverage`, `insurance_combined_ratio`, `annuity_monthly_payment`) arrived separately and was applied the same way.

## How the findings were applied

Each finding was applied by hand. The reviewer's fix was kept, but its sentence was shortened where it was heavier than the style guide's "concise and natural" rule (§3.4). No number, rate, placeholder or meaning changed. Suggestions that were instructions rather than text (for example "state this in every wording") were carried out in the wording.

Applied across the file:

- «неше» → «қанша» before amounts and percentages (23 places, style guide §3.4); «неше» kept for counts (жыл, ай, күн, есе, дана).
- One term per concept within a template: «капиталдың жеткіліктілік коэффициенті», «тәуекел дәрежесі бойынша өлшенген активтер (RWA)», «пайыздық кіріс әкелетін активтер», «таза комиссиялық кіріс», «несие сомасы», «ағымдағы активтер / міндеттемелер», «міндеттемелер / меншікті капитал» for D/E, «номиналды құн» for bonds, «жинақталған купондық кіріс», «30/360 әдісі (әр ай – 30 күн, жыл – 360 күн)».
- Abbreviations written out on first use: КТС, МЗЖ, ЖТС, АЕК, EPS, NPV («таза келтірілген құн (NPV)», style guide §2).
- Clarity: commissions stated in every loan wording, the top-up month and timing in `deposit_topup_midterm`, the averaging rule for receivables in every wording, «жетуі немесе одан асуы» for goal thresholds, market value for WACC weights, annual figures for EPS, P/E and dividend yield.
- Grammar and naturalness fixes as listed in the JSON (possessive chains, «қолжетімді», «бірқалыпты», «IT-компания» and so on).
- The answer unit is now stated once: wordings that named it before an imperative no longer repeat it in the rounding sentence.

Not applied:

| Template | Finding | Reason |
|---|---|---|
| `ebitda_margin_co` | spell out EBITDA in Kazakh on first use | long, not in style guide §2, and the abbreviation is the usual form in Kazakh reports |
| `present_value_goal` | rename «дисконттау коэффициенті» to «өсу коэффициенті» | the step uses the factor as a divisor; «дисконттау коэффициенті» is correct for what it shows |
| `employer_pension_contribution` | drop «Екеуі де қызметкердің зейнетақы шотына түседі» | the question asks for the total sent to the worker's account, so the sentence is needed |

## Terminology decisions (2026-12-18)

Two findings were left open after round 1 and then decided:

- **Straight-line depreciation.** dataset2 now uses «амортизацияны бірқалыпты есептеу әдісі» («бірқалыпты есептеу әдісімен» in running text) in `sl_annual_dep`, `sl_book_value`, `asset_disposal_result`, `cit_after_depreciation` and `npv_from_revenue_costs`. «желілік әдіс» stays an acceptable variant in the style guide (§2.1).
- **Earned premiums.** `insurance_combined_ratio` now uses «еңбек сіңірілген сақтандыру сыйлықақылары» in all three wordings and in the given data. «табылған сақтандыру сыйлықақылары» is marked *Avoid* (§2.5). The term follows Resolution No. 86 of 2025; I could not open its text from the build machine, so the style guide marks that source as not verified.

The frozen benchmark keeps its original wording («желілік әдіспен» in Track B and in style guide §7.4), so no benchmark item changed.

## After the edits

- `style.py`: 0 errors, 0 warnings.
- `leak_check.py`: several fixes moved wordings toward Track B's phrasing (11 templates were flagged, mostly by the char 6-gram Jaccard). Those wordings were rewritten with other scenarios and sentence order until nothing was flagged: `refinance_saving`, `nominal_to_effective_rate`, `npv_flows_4y`, `current_ratio_co` (and one step phrase), `debt_to_equity_co`, `receivable_days`, `cit_from_taxable_income`, `salary_iit_after_pension`, `cit_then_roe`, `pension_fv_monthly`, `deposit_purchasing_power`, and from the first chunk `bank_loan_to_deposit`, `bank_capital_adequacy` and `bank_profit_then_roe` (the style guide's own terms for RWA and capital adequacy match Track B, so the rest of the sentence was changed). Result: no example flagged, highest question Jaccard 0.299.
- `pytest`: 158 passed.
- Also fixed while applying: `dividend_withholding` said the MRP of 31 December; the Tax Code (Art. 363, note) uses the MRP in effect on 1 January.
