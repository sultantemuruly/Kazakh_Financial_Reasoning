# Prompt: build dataset2 (worked reasoning training data)

**What this file is.** The instruction given to a coding agent (Claude Code) to build dataset2, the worked-reasoning training data for adapters A2 and A3: Kazakh templates written by hand, numbers sampled in code, every answer and every solution step computed in Python. It is published with the data so readers can see exactly how dataset2 was made. No LLM writes a number, a step or an answer.

**Version:** v1, 2026-12-17. If the prompt changes, add a new version below this one and keep the old text.

---

## Prompt (v1)

Build dataset2 in `datasets/dataset2/`, following the agreed design in `datasets/dataset2/DESIGN.md`. Work on the branch `claude/project-thread-p0pluz` (PR 6) and add commits there. Do not open a new pull request. Do not change `benchmark/`, which is frozen.

### Read first

1. `CLAUDE.md` (project rules), `datasets/PLAN.md` and **`datasets/dataset2/DESIGN.md`**. DESIGN.md is the specification: the 85 template ids, their skills, difficulty, the `seen` / `new` / `variant` tags, the counts and the worked-step format. Where this prompt and DESIGN.md differ, DESIGN.md wins, except for the corrections listed under "Confirmed facts" below.
2. `docs/kazakh_style_guide.md`. It is the authority for all Kazakh text and for answer rules. Link to its sections rather than copying them. You need §2 (terms), §3 (grammar: Kazakh «і» only, number formatting, no case suffix on a bare number, question endings, the four fixed rounding sentences), §4 (template rules), §5 (precision: annual, nominal, capitalisation, timing, averages, percent vs percentage point, rounding half up, tolerance, units), §6 (difficulty) and §8 (QA checklist).
3. `benchmark/track_b/` **only to know what to avoid**: `templates_kk.yaml`, `items.jsonl` and `solvers.py`. You may look at how its code is organised, but do not copy or adapt any Kazakh wording, scenario or sentence from it. Every dataset2 wording is written fresh.
4. The extracted 2026 Tax Code in `benchmark/extract/out/tax_code_2026/` and the clean training pool in `datasets/extract/out/` and `datasets/quality/passages.jsonl` (all gitignored). If they are missing, run the commands in `CLAUDE.md` first.

### Rules that override any habit

- **Kazakh only.** Write every question and every step phrase in Kazakh from scratch. Never translate an English or Russian problem.
- **Code computes everything.** No number in a question, a step or an answer is typed by hand or taken from an LLM. Hand-worked numbers appear only in unit tests.
- **Fresh, not derived from Track B.** Seen-skill templates ask the same kind of question as a Track B template but use their own scenario, sentence structure, input layout (for example a short list where Track B uses one sentence), companies and number ranges. Use number ranges that differ from Track B's for the same quantity where that is realistic.
- **Real figures only from the clean pool**: the documents in `datasets/sources/sources.yaml` and the five clean benchmark-extracted documents listed in `datasets/PLAN.md`. Never use figures, names or wording from Otbasy Bank, Halyk Bank, KazTransOil or ENPF, in any year, or from any document in `benchmark/sources/benchmark_blocklist.yaml`.
- **Current Kazakhstan values.** Amounts in tenge, VAT 16%, rates near the current NBK base rate. Every tax or pension constant cites its article in a comment, as `benchmark/track_b/solvers.py` does. If the source text disagrees with this prompt, the source text wins. If you can't confirm a rule, disable that template and report it; don't guess. Each item still states every rate it uses (§5.6).
- **Deterministic.** Fixed seed, no network and no LLM calls in any script.
- **Don't commit generated or extracted data.** `datasets/dataset2/out/` is gitignored. Commit the code, the YAML, the tests and `report.md`.

### Confirmed facts (checked on 2026-12-17)

| Rule | Value | Source |
|---|---|---|
| Individual income tax, general income | 10% up to 8 500 × MRP a year, 15% on the part above | Tax Code 2026, Art. 363 1) |
| Individual income tax on dividends | 5% up to 230 000 × MRP a year, 15% on the part above | Art. 363 3) |
| Simplified declaration regime | 4% of income for the period | Art. 726 |
| Corporate property tax | 1,5% of the tax base | Art. 592 |
| Property tax base | average annual book value = (book value on the 1st of each of the 12 months + on 1 January of the next year) / 13 | Art. 591 p.3 |
| Withholding at source, non-residents (capital gains, dividends, interest, royalties) | 15% | Art. 682 |
| Mandatory pension contribution (МЗЖ) | 10% of income | Social Code |

Corrections to DESIGN.md:

- **Drop `employer_pension_contribution`.** The employer's pension contribution rate is not stated in the Social Code text in the clean pool, so the template can't cite its rate. That leaves 84 templates.
- **MRP.** The 2026 MRP value is not in the clean pool. Keep it in one constant `MRP_2026` with a comment naming its legal source, and leave `iit_progressive_annual` and `dividend_withholding` disabled until the value is filled in and checked by hand. Each of these items states the MRP value it uses.
- **Property tax.** In `property_tax_avg_value`, give the book value on 1 January and a fixed monthly straight-line depreciation, so the 13 book values follow from them and the average can be checked by hand.
- Use «міндетті зейнетақы жарналары (МЗЖ)», not «ОЗЖ».

### What to build

1. **`templates_kk.yaml`**: every Kazakh text in one file for one-pass review. Per template: `id`, `area`, `skill` (`seen` or `new`), `kind` (`variant` where DESIGN.md says so), `track_b_family` (the related Track B template id, for seen and variant templates), `difficulty`, `wordings` (exactly 3, all describing the same problem, §4 rule 1), `steps` (the Kazakh step phrases, with placeholders for the step values), `variables`, `derived`, `constraints`, `unit`, `round`, `tolerance`, `solver`. List any term not in style guide §2 at the top of the file with its evidence from the clean pool, as Track B's file does.
2. **`solvers.py`**: one pure function per template, `params -> (answer, steps)`, where `steps` is an ordered list of named values that the step phrases display. Full precision throughout. Round once at the end with `Decimal` and `ROUND_HALF_UP` (§5.5), never built-in `round()`.
3. **`real_data.yaml`**: real figures for the banking and company templates from clean issuers (for example BCC, Jusan, Eurasian Bank, VTB Kazakhstan, ACB, KHC, KEGOC, KMG, Kazakhtelecom, Air Astana, Eurasia Insurance), each with `source_id`, page and table path, and `needs_manual_check: true`. Use only the few numbers needed. Aim for about 10% of the examples in the templates that use company figures.
4. **`generate.py`**: samples the variables under their constraints, renders each wording and its worked solution, formats numbers per §3.2, runs the automatic checks below and writes `out/dataset2.jsonl`. It drops failures and counts them by reason, then prints a summary by area, skill and difficulty.
5. **`leakcheck.py`**: the leak check against Track B (see below). It writes its scores into `report.md`.
6. **`report.md`** (committed): counts per area × skill × difficulty, dropped counts by reason, and the leak-check scores (the highest word 8-gram hit and char 6-gram Jaccard per template, with seen and new templates shown separately).
7. **Tests** in `datasets/tests/`: at least one hand-worked example per solver (include the `deposit_topup_midterm` example in DESIGN.md, 2 834 721 теңге); every wording renders with no leftover braces at the min, max and two middle values; all three wordings of a template give the same answer; the steps shown lead to the final answer; rounding is half up (2,5 → 3); generation is reproducible (same seed, byte-identical output); the leak check flags a verbatim Track B sentence and passes a clearly different one.
8. **Docs**: add a dataset2 section to `datasets/README.md` (how to run, the template table, how to add a template). Update DESIGN.md only for the corrections above, and change its status line from "proposal" to "agreed 2026-12-17".

### Worked-step format

Follow DESIGN.md exactly: «**Берілгені:**» with the inputs one per line, «**Шешуі:**» with numbered «1-қадам.», «2-қадам.» steps (quantity, formula in words, numbers substituted, result with unit), and «**Жауабы:**» on one line. Intermediate values are shown rounded (whole tenge for money, 4 decimals for factors, 2 for percentages) and marked «≈» when rounded, but computed at full precision. The step phrases come from `templates_kk.yaml` and are filled by code.

### Record format (one JSON object per line in `out/dataset2.jsonl`)

```json
{"id": "D2-00001", "template_id": "deposit_topup_midterm", "wording": 0,
 "area": "deposits", "skill": "new", "kind": null, "track_b_family": null,
 "difficulty": "hard",
 "messages": [{"role": "user", "content": "<Kazakh question>"},
              {"role": "assistant", "content": "<Берілгені / Шешуі / Жауабы>"}],
 "answer": "2 834 721 теңге", "answer_numeric": 2834721, "unit": "теңге", "round": 0,
 "params": {}, "steps": [{"name": "monthly_rate", "value": 0.0116667}],
 "source": "template", "split": "train"}
```

`split` is `train` or `dev`. Hold back about 5% as `dev`, chosen by fill with a fixed seed, so every template appears in both.

### Automatic checks (drop on failure)

- Style guide §8 automatic checks: no Latin letters inside Cyrillic words, no case suffix attached to a bare number placeholder, the rounding sentence is one of the four fixed sentences and matches `round`, the question ending matches the unit, no leftover braces.
- The answer is finite and inside a sensible range for its unit. A sign the question presupposes («қаншаға артады?») is never contradicted (§4 rule 7).
- No two records share the same template and the same rendered question.

### Leak check against Track B (every template must pass)

Compare against every item in `benchmark/track_b/items.jsonl` and every wording in `benchmark/track_b/templates_kk.yaml`:

1. Normalise both sides: lowercase, strip punctuation, replace every number with one placeholder token, and remove the rounding sentence (the sentence containing «дөңгелект»).
2. **Word 8-grams.** Build the set of Track B word 8-grams, and drop any 8-gram that occurs in two or more different Track B templates (shared phrasing such as scenario stock phrases). Any remaining 8-gram shared with a dataset2 text is a flag.
3. **Char 6-gram Jaccard.** A Jaccard similarity of 0,30 or more between a dataset2 text and any Track B item or wording is a flag.
4. Run it on the question and, separately, on the solution text, for at least 5 fills of each wording.
5. Rewrite any flagged wording or step phrase and check again. Don't raise the threshold. Report the final highest scores per template.

These settings were calibrated on Track B on 2026-12-17: the char 6-gram cutoff caught every hand-written rewording of a Track B item (0,34 to 0,51) while fresh questions on the same concepts scored 0,08 to 0,17.

### Size and balance

- 84 active templates (82 until the MRP value is set), 3 wordings each, about 40 fills per template, so about 3 300 examples, split roughly evenly between `seen` and `new`.
- No template supplies more than 2% of the examples.

### Language review prompt

Also write `docs/prompts/dataset2_language_review.md` (v1, with a version header): the prompt for an independent LLM to review every wording and step phrase in `templates_kk.yaml` for grammar, terms (§2), naturalness (§3.4, §3.5) and agreement with placeholders (§3.3). It returns one verdict per wording (ok / fix with a proposed rewrite / unsure) and must not change numbers, placeholders or meaning. Docs should describe this step as "reviewed by an LLM".

### Done when

- `uv run pytest` passes from `datasets/`.
- `uv run python dataset2/generate.py` and `uv run python dataset2/leakcheck.py` run cleanly, with zero leak-check flags and zero error-level check failures.
- `templates_kk.yaml` is ready for the LLM language review, with new terms listed at the top.
- Every tax and pension constant cites its source.
- Report back: template counts by area, skill and difficulty; templates disabled and why; wordings rewritten after the leak check; the highest leak-check scores; and any wording you were unsure about.

---

## Prompt (v2)

**Version:** v2, 2026-12-18. The instruction the build session actually received: a shorter restatement of v1, pasted by the user. It does not repeat v1's "Confirmed facts" and "Corrections to DESIGN.md" sections, so the build followed DESIGN.md and the clean sources on those points. Where the result differs from v1 (employer pension kept, MRP stated in each question, no `real_data.yaml`, the `leak_check.py` name and the record format), `datasets/dataset2/DESIGN.md` § Build status lists it; those differences were agreed after the build.

```text
You are implementing dataset2 for the Kazakh Financial Reasoning repo.
Branch: claude/project-thread-p0pluz (PR 6). Commit there; do not open a new PR.
Spec: datasets/dataset2/DESIGN.md is the source of truth (85 templates: 42 "seen", 43 "new", 12 of the new tagged "variant"). Read it fully first, plus docs/kazakh_style_guide.md and datasets/PLAN.md.
Build in datasets/dataset2/:
- templates_kk.yaml: every template with 3 fresh Kazakh wordings, its variables and ranges, difficulty, skill (seen/new), variant flag.
- solvers.py: one pure Python function per template that computes the answer AND each worked step. No LLM ever produces numbers.
- generate.py: ~40 fills per template (~3,400 examples), seeded and reproducible, 5% dev split. Output JSONL with question, solution («Берілгені» / «Шешуі» with numbered «1-қадам» steps / «Жауабы»), answer, template_id, skill, difficulty.
- leak_check.py: compare every question AND solution with benchmark/track_b. Normalize (lowercase, strip punctuation, numbers -> one placeholder, remove the rounding sentence). Flag any shared word 8-gram (except 8-grams found in >=2 Track B templates). Flag char 6-gram Jaccard >= 0.30. Any flagged template must be reworded, not kept.
- tests/: solver correctness on hand-checked cases, rounding half-up, style-guide checks as warnings, leak check passes on the full output.
Rules:
- Track B (benchmark/track_b) is a frozen benchmark: read it only to avoid it. Never copy or paraphrase its wording.
- Kazakh only, concise natural Kazakh, preferred terms from the style guide.
- 2026 tax rates and thresholds and pension contribution rates must be read from the Tax Code / Social Code in the clean sources. Cite the article in a comment. Drop any template whose rule is unclear.
- No Otbasy/Halyk/KazTransOil/ENPF figures from any year.
- Any LLM prompt you write goes in docs/prompts/ with a version header.
When done, report: template count per area, example count, leak-check results, test results, and anything dropped and why. The Kazakh wording then goes to an independent LLM review, so docs should say "reviewed by an LLM".
```
