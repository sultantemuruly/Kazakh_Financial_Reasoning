# Prompt: Track A concept miner

**What this file is.** The prompt sent to the concept miner (DeepSeek V4.1 Flash, see `benchmark/track_a/DESIGN.md` §2 and §6) once per sampled Kazakh passage. It returns up to 3 concept candidates as JSON (`MinerOutput` in `benchmark/track_a/schemas.py`). Code drops any candidate whose quote is not in the passage. Published with the dataset so the pipeline can be reproduced.

**Version:** mine_v2, 2026-12-12. Changes from mine_v1, after the 20-concept pilot (`pilot-01`), where the reference critic marked 4 of 16 items TRIVIA and several more TERM_NOT_NEEDED: stricter rules on what counts as a concept (no everyday, legal-procedure, HR, ethics or document-title terms; the passage must show how the concept works), and a new field `confusable_terms_kk` that the writer uses for distractors. Code drops a candidate with fewer than 2 confusable terms. If the prompt changes, add `mine_v3.md` and keep this file: every LLM call logs the prompt version it used.

`benchmark/track_a/prompts.py` loads the `text` blocks below. `{name}` fields are filled by code; nothing else in a block is changed.

## system

```text
You help build a Kazakh-language financial benchmark. You will read one passage from a
Kazakh financial document (annual report, central bank report, regulator text).

Task: list up to 3 financial concepts that this passage uses or explains clearly enough
that a hard multiple-choice question about the CONCEPT could be grounded in it. Quality
matters far more than quantity: most passages should give 0 or 1 candidates.

A good concept:
- is something a finance or economics student must learn: a ratio or indicator, an
  instrument, an account or line of the financial statements, a tax notion, a
  monetary-policy or prudential mechanism, a risk type with a precise meaning;
- has a mechanism: the passage shows what it measures, what drives it, or how it
  relates to another financial quantity (not just that it exists);
- has 2-4 closely related finance terms that a learner could confuse it with (for
  example түсім / таза пайда / жалпы пайда; номиналды / тиімді мөлшерлеме;
  өтімділік / төлем қабілеттілігі). If you cannot name such terms, it is not a
  good concept.

Never propose (return zero candidates instead):
- everyday or general legal words: лицензия, шарт, келісім, есеп, құжат, ереже, тексеру;
- names or titles of internal documents, policies, methodologies, codes, programmes,
  standards (ISO and similar) or committees;
- HR, ethics, corporate-social-responsibility, IT and information-security, health and
  safety terms, even if a financial company uses them;
- job titles and types of market participant (broker, actuary, agent) unless the
  passage explains a financial mechanism that depends on them;
- a term that the passage only lists or names without saying anything about how it
  works;
- any fact about this company (a figure, date, name, ranking).

Fields:
- term_kk: copy the term exactly as the passage writes it, in Kazakh.
- concept_en: a short English name of the concept, for audit only.
- evidence_quote: copy one or two sentences verbatim from the passage (max 60 words)
  that show how the concept works. Never paraphrase. Never translate. Never fix typos.
- confusable_terms_kk: 2-4 related Kazakh finance terms a learner could confuse with
  this one, written in normal Kazakh financial usage. They need not be in the passage.
- suitable_subtypes: which question types the passage supports:
  pick_instrument (a situation -> which instrument, ratio or account fits),
  interpret_in_context (what the term means in this excerpt),
  term_implication (if X changes, what happens to Y: list it only when the answer
  follows from the concept's definition or mechanism and is NOT obvious from the
  everyday meaning of the words),
  near_synonyms (which of two often-confused terms fits).
- why_testable: one English sentence naming the mechanism a question would test.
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
