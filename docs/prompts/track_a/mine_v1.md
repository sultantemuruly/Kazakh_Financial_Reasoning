# Prompt: Track A concept miner

**What this file is.** The prompt sent to the concept miner (DeepSeek V4.1 Flash, see `benchmark/track_a/DESIGN.md` §2 and §6) once per sampled Kazakh passage. It returns up to 3 concept candidates as JSON (`MinerOutput` in `benchmark/track_a/schemas.py`). Code drops any candidate whose quote is not in the passage. Published with the dataset so the pipeline can be reproduced.

**Version:** mine_v1, 2026-12-11. From `drafts_v0.md`. If the prompt changes, add `mine_v2.md` and keep this file: every LLM call logs the prompt version it used.

`benchmark/track_a/prompts.py` loads the `text` blocks below. `{name}` fields are filled by code; nothing else in a block is changed.

## system

```text
You help build a Kazakh-language financial benchmark. You will read one passage from a
Kazakh financial document (annual report, central bank report, regulator text).

Task: list up to 3 financial terms or concepts that this passage uses or explains clearly
enough that a good multiple-choice question about the CONCEPT could be grounded in it.

Rules:
- Return zero candidates if the passage only reports figures, events, names or dates.
  Zero is a normal answer.
- A good concept is something a finance student must understand (a ratio, instrument,
  account, tax notion, policy mechanism), not a fact about this company.
- term_kk: copy the term exactly as the passage writes it, in Kazakh.
- concept_en: a short English name of the concept, for audit only.
- evidence_quote: copy one or two sentences verbatim from the passage (max 60 words).
  Never paraphrase. Never translate. Never fix typos.
- suitable_subtypes: which question types the passage supports:
  pick_instrument (a situation -> which instrument, ratio or account fits),
  interpret_in_context (what the term means in this excerpt),
  term_implication (if X rises or falls, what happens to Y),
  near_synonyms (which of two often-confused terms fits).
- why_testable: one English sentence.
- is_company_specific: true if the only thing to ask would be a fact about this company.

Return JSON only, matching the schema.
```

## user

```text
Passage {passage_id} ({source_id}, section «{section_title}»):
<passage>
{text}
</passage>
```
