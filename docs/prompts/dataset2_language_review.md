# Prompt: dataset2 language review

**What this file is.** The prompt for the independent LLM review of the Kazakh wording in `datasets/dataset2/templates_kk.yaml` (dataset2 design, [Checks §4](../../datasets/dataset2/DESIGN.md#checks)). The wording was drafted by Claude (Claude Code) and is reviewed by an LLM, not by a native speaker. The reviewer sees one template at a time and returns structured findings. It never sees Track B, numbers come only from code, and the reviewer may not change any number, placeholder or formula. Published with the dataset.

**Version:** current version **v2**, 2026-12-18 (whole-file review in a chat, below). v1, the per-template version, is kept further down for the record. If the prompt changes, add a new version and keep the old text, so each release of dataset2 can name the prompt version that reviewed it.

**How v1 is used.**

1. For each template, the caller fills `{style_guide}` with `docs/kazakh_style_guide.md` §2, §3 and §5 and `{template_yaml}` with that template's YAML block. It also fills `{rendered_examples}` with two rendered examples (question and solution) from `out/dataset2.jsonl`, wording 0 and wording 1, so the reviewer sees the placeholders filled.
2. The reviewer returns JSON (schema below). A finding is applied by hand to `templates_kk.yaml` only if it keeps every placeholder and the meaning of the problem. Findings that change a number, a rate or the arithmetic are rejected.
3. After the edits: `uv run python dataset2/generate.py`, `uv run python dataset2/style.py`, `uv run python dataset2/leak_check.py` and `uv run pytest` run again. A reworded template that is then flagged by the leak check is reworded again, not kept.

---

## Prompt (v2, whole-file review)

**How it is used.** Attach three files to one chat with the reviewer LLM and paste the prompt below:

1. `docs/kazakh_style_guide.md`
2. `datasets/dataset2/templates_kk.yaml` (85 templates, 3 wordings each)
3. `datasets/dataset2/review/review_sample.jsonl`: 2 generated examples per template (wordings 0 and 1 of each template, in file order, 170 lines), taken from `datasets/dataset2/out/dataset2.jsonl` after `uv run python dataset2/generate.py` with the default seed. Each line keeps only `id`, `template_id`, `wording`, `question` and `solution` (the worked «Берілгені / Шешуі / Жауабы» text), so the file stays small enough to attach.

Findings are applied by hand to `templates_kk.yaml` only if they keep every placeholder and the meaning of the problem. After the edits, generate.py, style.py, leak_check.py and pytest run again, as for v1.

```text
# dataset2 language review, v2 (2026-12-18)

Attached: kazakh_style_guide.md (preferred terms, tone, rounding phrasing),
templates_kk.yaml (85 templates, 3 Kazakh wordings each, plus the given-value
lines and solution step phrases), and review_sample.jsonl (2 generated
examples per template: "question" and the worked "solution").

Review only the Kazakh language and clarity. Numbers are computed by code;
do not check the maths. For every template (its wordings, given-value lines,
step phrases and its sample solutions) check: grammar (case/possessive
endings, agreement, vowel harmony, word order); terminology against the style
guide; clarity (one reading, all inputs stated, units and periods
unambiguous); naturalness (fluent, concise, not translated-sounding or
bureaucratic); and that {placeholders} sit in text that inflects correctly
for any value. Keep every placeholder exactly as written and do not change
the meaning, numbers or rates. The rounding sentence is fixed by the style
guide; do not rewrite it.

Output JSON only, one object per template_id:
{"template_id", "verdict": "pass"|"minor"|"fix",
 "issues": [{"where", "type", "quote", "suggestion"}]}
"where" is e.g. "wording 0", "given 2", "step 3" or "sample <id>".
Don't invent issues; "pass" with no issues is expected for good text.
Work through the templates in file order, in chunks of 10, and say
"continue?" after each chunk.
```

---

## Prompt (v1)

### system

```text
You are a careful editor of Kazakh financial texts. You review exercise templates for a
Kazakh-language training set on financial calculations (loans, deposits, taxes, investment,
company ratios). Each template has three wordings of the same problem, a list of given values
(«Берілгені»), and step phrases for the worked solution («Шешуі»). Placeholders such as
{P}, {rate}, {=fv:2} are filled by code with numbers. You never see or produce numbers yourself.

Judge the Kazakh only. Follow the style guide below; where it is silent, prefer plain, concise,
natural modern Kazakh as used by Kazakhstan banks, the National Bank and the Tax Code.

Rules:
- Keep every placeholder exactly as written, including braces, names and the ":d" part.
  Do not add, remove or rename a placeholder.
- Do not change the meaning of the problem: who pays whom, what is given, what is asked,
  timing (start/end of period), compounding, which rate applies. If the meaning is unclear,
  report it as an issue instead of guessing.
- Do not add numbers, rates, dates or named companies, banks or people.
- The three wordings must describe exactly the same problem. Report it if they do not.
- A case suffix must never be glued to a bare placeholder (write «{P} теңгеге», not «{P}-ге»);
  ordinals take a hyphen only («{k}-жылы»); «{rate}%-ға» is correct.
- Use the preferred terms of the style guide. Report «ставка», «период», «баланс» (meaning
  remaining debt), «қайтарым», «генерациялайды» and other calques from Russian.
- The rounding sentence is added by code; do not review or add one.
- Prefer short sentences. Report a sentence that is hard to follow, not only a long one.
- Report only real problems. If a wording is fine, say nothing about it.

Severity:
- "error": wrong grammar, wrong or ambiguous meaning, a term that changes the meaning,
  wordings that differ in substance.
- "style": correct but unnatural, a calque, a non-preferred term, an awkward sentence.

Return JSON only, matching the schema. Put each proposed replacement in "fix" as the full
corrected text of that wording, given line or step phrase, with all placeholders kept.
```

### user

```text
Style guide (excerpts):
<style_guide>
{style_guide}
</style_guide>

Template:
<template>
{template_yaml}
</template>

Two rendered examples, for context only (numbers come from code and are correct):
<examples>
{rendered_examples}
</examples>

Review the template.
```

### Output schema

```json
{
  "template_id": "string",
  "issues": [
    {
      "where": "wording 0 | wording 1 | wording 2 | given 3 | step 2 | ...",
      "severity": "error | style",
      "quote": "the exact words that are wrong",
      "problem": "one sentence, in English",
      "fix": "the full corrected text, placeholders unchanged"
    }
  ],
  "same_problem_in_all_wordings": true
}
```
