# Prompt: build Track B (calculation items)

**What this file is.** The instruction given to a coding agent (Claude Code) to build Track B of the Kazakh financial reasoning benchmark: hand-written Kazakh templates, numbers sampled in code, every answer computed in Python. It is published with the dataset so reviewers can see exactly how Track B items were made. No LLM writes a number or an answer at any step.

**Version:** v1, 2026-12-09. If the prompt changes, add a new version below this one and keep the old text, so each release of the benchmark can name the prompt version that produced it.

---

## Prompt (v1)

Build Track B (multi-step calculation questions) of the Kazakh financial benchmark in `benchmark/track_b/`. Do not change the style guide or other folders except where this prompt says so.

### Read first

1. `CLAUDE.md` (project rules) and `README.md`.
2. `docs/kazakh_style_guide.md`. It is the authority for all Kazakh text and for answer rules. Follow it rather than this prompt where they differ, and do not copy its rules into code comments or new docs: link to the section instead. The sections you need:
   - §2 terminology (Preferred term by default; Acceptable terms and exact paraphrases allowed for variety; one concept, one term within an item)
   - §3 grammar: Kazakh «і» only (§3.1), number formatting (§3.2), suffixes after placeholders (§3.3), question endings and the four fixed rounding sentences (§3.6)
   - §4 Track B template rules
   - §5 mathematical precision: rates, timing, averages, percent vs percentage point, rounding and tolerance, answer units and how the parser normalises «мың / млн / млрд / трлн», taxes
   - §6 difficulty levels
   - §7 reference examples (use these as the pattern, see below)
   - §8 QA checklist (errors reject, warnings go to the reviewer)
3. `benchmark/extract/README.md` (where passages, tables and their page numbers live).
4. The extracted Kazakh Tax Code in `benchmark/extract/out/` (gitignored). If `out/` is missing, run the download and extract commands listed in `CLAUDE.md` first.

### Rules that override any habit

- **Kazakh only.** Every question is written in Kazakh from scratch. Never translate an English or Russian problem into an item.
- **Code computes every answer.** Never type a numeric answer by hand or take one from an LLM. Hand-worked numbers appear only in unit tests, where they check the code.
- **Current Kazakhstan figures.** Amounts in tenge. Rates near the current NBK base rate. Tax rates from the Tax Code in force in 2026, checked in the extracted Tax Code text (cite the article number in a comment next to the constant). Expected values, to confirm: VAT 16%, CIT 20% general (higher for banks), individual income tax 10% with a higher band on large incomes, mandatory pension contribution (ОЗЖ) 10% of salary. If the code text disagrees, the code text wins; if you can't confirm a rate, stop and report it instead of guessing. Each item still states the rate it uses (§5.6).
- **Deterministic.** Fixed seed, no network, no LLM calls in any script.
- **Don't commit raw or extracted source text.** Generated items are ours and can be committed; extracted passages and tables cannot (`.gitignore`).

### What to build

All of it in `benchmark/track_b/` (part of the `benchmark/` uv project; add dependencies there).

1. **`templates_kk.yaml`**: every template's Kazakh text in one file, so a native speaker can review all wordings in one pass. Per template, the fields of style guide §7: `id`, `topic`, `difficulty`, `wordings` (2 to 3; at least one per template that paraphrases instead of naming the formula keyword, per §2), `variables`, `derived`, `constraints`, `unit`, `round`, `tolerance`. Formulas live in Python, not in YAML strings; the YAML names the solver function.
2. **`solvers.py`**: one pure function per template, `params -> (answer, solution_steps)`. Full precision in intermediate steps; one round-half-up at the end with `Decimal` (§5.5), never built-in `round()`. `solution_steps` is a short list of named intermediate values, kept for error analysis.
3. **`generate.py`**: samples variables (respecting constraints, §4.3), renders each wording, formats numbers per §3.2, computes the answer, runs the automatic §8 checks, and writes `items.jsonl`. Items that fail an error check are dropped and counted; warnings are written into the item. Print a summary: items per topic × difficulty, dropped counts by reason, warnings by type.
4. **`real_data.yaml`**: about 20 hand-picked items that use real figures from the extracted Kazakh tables (e.g. a bank's net income and equity from its annual report). Each entry cites `source_id`, `page`, and the table CSV path, uses the same solver as a template, and has `needs_manual_check: true`. Use only the few numbers needed (facts, not quoted text), and add every such document to the benchmark-source blocklist so it stays out of the training corpus.
5. **`tests/`**: for every solver, at least one hand-worked example (include the four §7 examples: ROE 15,0%; annuity 173 327 теңге; NPV 18,28 млн теңге; derived-CF NPV 58,91 млн теңге), plus tests that every wording renders with no leftover braces at min, max and two middle values, that all wordings of a template give the same answer, that rounding is half-up (2.5 → 3), and that generation is reproducible (same seed, byte-identical `items.jsonl`).
6. **`README.md`**: how to run, the template table (id, topic, difficulty, formula in words, steps), and how to add a template.

### Templates to cover (at least)

Group by topic. Difficulty follows §6: **easy** = one formula; **medium** = a conversion or multi-term formula; **hard** = two or more *dependent* steps, where an intermediate financial quantity must be computed first. More text or more numbers in one formula is not harder.

| Topic | Templates |
|---|---|
| banking | ROE, ROA (on average equity / assets, §5.3), net interest margin, capital adequacy ratio, loan-to-deposit ratio; hard: net income from income-statement lines, then ROE |
| loans | annuity monthly payment, total interest paid over the term, differentiated payment for month k, textbook effective annual rate (1 + r/m)^m − 1 (never called ЖТСМ, §5.1) |
| corporate | NPV with 3, 4 and 5 years as separate templates (§4.6), IRR (solved numerically, answer in % to 2 decimals), payback period, current ratio, debt-to-equity, EBITDA margin; hard: NPV from derived cash flows (§7.4). Ask for the number only, not an invest-or-not decision |
| tax | VAT extracted from a VAT-inclusive price, VAT payable after input VAT, individual income tax on a salary after the pension contribution, CIT on taxable profit; hard: price chain with VAT, then payable amount |
| depreciation | straight-line, declining balance, book value after N years |
| pensions | future value of monthly ОЗЖ contributions (10% of salary) at a stated annual return and capitalisation |
| personal_finance | compound interest with stated capitalisation, present value, deposit growth vs simple interest (difference in tenge), real return given inflation |

Results that may be negative are allowed; the wording must not presuppose the sign (§4.7). Vary the scenario (a bank, a KASE-listed company, a small shop in Almaty, a farmer in Turkistan, a family saving for a flat) without adding steps.

### Examples (follow this structure)

Use style guide §7.1 (ROE, banking, easy), §7.2 (annuity payment, loans, medium), §7.3 (NPV three years, corporate, medium) and §7.4 (NPV with derived cash flows, corporate, hard) as the few-shot pattern for YAML fields, wording style, rounding sentences, stated assumptions and constraints. Copy their structure; write new wordings for new templates rather than editing those four.

### Item format (one JSON object per line in `items.jsonl`)

```json
{"id": "B-0001", "track": "B", "topic": "banking", "template_id": "roe", "wording": 0,
 "difficulty": "easy", "question": "<Kazakh text>",
 "answer": "15,0%", "answer_numeric": 15.0, "unit": "%", "round": 1, "tolerance": 0.05,
 "params": {"net_income": 120, "equity": 800}, "seed": 1234,
 "solution_steps": [{"name": "roe", "value": 15.0}],
 "source": "template:roe", "warnings": [], "split": null}
```

- `answer_numeric` is in the unit and scale the question asks for (млн теңге if the question says млн); `answer` is the same value formatted per §3.2.
- `tolerance` is exactly half a unit of the last stated digit (§5.5). Don't widen it per template.
- Real-data items use `"source": "<source_id> p.<page>"` and add `"table": "<csv path>"` and `"needs_manual_check": true`.
- `split` stays `null`; dev/test splitting happens after review.

### Size and balance

- Generate about **300 candidate items**, to be filtered to **150** after native-speaker review.
- Balance across the seven topics (about 40 to 45 each) and across difficulty (roughly 30% easy, 40% medium, 30% hard), with no template supplying more than 10% of items.
- No two items with the same template and the same rendered question.

### Done when

- `uv run pytest` passes from `benchmark/`.
- `uv run python track_b/generate.py` produces about 300 items with the balance above, zero error-level check failures, and a printed summary.
- `templates_kk.yaml` is ready for one-pass native-speaker review, with new terms not in style guide §2 listed at the top of the file.
- Every tax-rate constant cites its Tax Code article.
- Report back: template count per topic and difficulty, any rate you could not confirm, and any wording you were unsure about.
