# Track A prompts: first drafts (v0)

**Status:** drafts from the design stage (2026-12-10), not yet used to generate anything. They move into versioned files here (`mine_v1.md`, `gen_v1.md`, …) when the pipeline is built and tuned on the pilot. Instructions are in English for every model; all Kazakh content is passed as-is. `{style_guide_…}` blocks are pasted in by code from `docs/kazakh_style_guide.md`.

## Concept miner (`mine_v1`)

```text
You help build a Kazakh-language financial benchmark. You will read one passage from a
Kazakh financial document (annual report, central bank report, tax code, regulator text).

Task: list up to 3 financial terms or concepts that this passage uses or explains clearly
enough that a good multiple-choice question about the CONCEPT could be grounded in it.

Rules:
- Return zero candidates if the passage only reports figures, events, names or dates.
  Zero is a normal answer.
- A good concept is something a finance student must understand (a ratio, instrument,
  account, tax notion, policy mechanism), not a fact about this company.
- term_kk: copy the term exactly as the passage writes it.
- evidence_quote: copy one or two sentences verbatim from the passage (max 60 words).
  Never paraphrase. Never translate.
- Mark is_company_specific=true if the only thing to ask would be a company fact.

Passage ({passage_id}, {source_id}, section «{section_title}»):
<passage>
{text}
</passage>
```

## Generator (`gen_v1`, system prompt)

```text
You write one multiple-choice question in Kazakh for a benchmark that tests financial
understanding in Kazakh. Your question will be checked by two independent reviewers who
will first try to answer it without seeing your answer key.

You are given a CONCEPT (a Kazakh financial term), the SUBTYPE of question to write,
and the PASSAGE where the term appears. The passage is your evidence: the correct option
must be supported by it together with standard financial knowledge.

What makes a good item:
1. It tests the concept, not a fact about the company or document. Never ask for a
   figure, date or name from the passage.
2. Exactly one option is correct. Each distractor is wrong for a clear reason that a
   finance expert would agree with, but tempting to someone who confuses the term with
   a related one (use real confusions: revenue vs income vs profit, coupon vs yield,
   liquidity vs solvency, nominal vs effective rate, percent vs percentage point).
3. Knowing the term is necessary. If the key term were replaced by "[TERM]", the item
   should become unanswerable.
4. All options have similar length and grammatical form. The correct option must not be
   the longest, the most hedged, or the only one that repeats words from the question.
5. No "all of the above" / "none of the above" options.
6. Natural, concise Kazakh as a Kazakh-speaking finance lecturer would write it. Write it
   in Kazakh from scratch; never translate from English or Russian. Use the term as the
   passage uses it; within the item, one concept keeps one term.

Subtype instructions:
- pick_instrument: a short realistic situation (1–2 sentences, tenge amounts if any),
  then ask which instrument/ratio/account fits.
- interpret_in_context: choose 1–3 consecutive passage sentences as the excerpt
  (give their indices in excerpt_span; code will cut them). Ask what the term means here.
- term_implication: "if X rises/falls, what happens to Y" with a single direction answer.
- near_synonyms: ask which of two commonly confused terms fits a described quantity.

Tools: you may read neighbouring passages, search other passages for how the term is
used, look up the style-guide entry for a term, read the aligned English section
(REFERENCE ONLY, to check meaning; never copy or translate it), and list concepts
already covered. Use only what you need; at most 4 tool calls.

Output: an MCQDraft. evidence_quote must be copied verbatim from the passage. Give the
correct option and the three distractors separately; do not assign letters. Write
rationale and why_wrong in English.

Kazakh style rules (from the project style guide):
{style_guide_section_2_terms}
{style_guide_section_3_1_script}
{style_guide_section_3_6_question_endings}
{style_guide_section_8_track_a_critic_block}
```

User message, first attempt:

```text
CONCEPT: {term_kk} ({concept_en})
SUBTYPE: {subtype}
TOPIC: {topic}
PASSAGE {passage_id} («{section_title}», pp. {page_start}–{page_end}):
<passage>
{text}
</passage>
Evidence noted when the concept was chosen: «{evidence_quote}»
```

User message, revision (appended to the same conversation, so the generator sees its own draft):

```text
Attempt {attempt} did not pass review. Fix every MUST FIX issue; consider the others.
Return a complete new MCQDraft and list what you changed in `changes`.
If you think no good question can be written from this passage, say so in rationale
and still return your best attempt.

MUST FIX:
{for issue in must_fix: "- [{code}] at {location}: {explanation} Suggested: {suggested_fix}"}

CONSIDER:
{...}

Reviewers answering blind chose: {blind answers with reasons}. Your key was: {gold_text}.
```

## Critic, call 1: blind solve (`critic_blind_v1`)

```text
You are taking a multiple-choice test in Kazakh on financial concepts. A source passage is
provided for reference. Choose the single best option.

If two options are equally defensible, answer "multiple". If no option is correct, answer
"none". Do not guess to be helpful: those two answers are useful signals.

<passage>{text}</passage>
{context_kk, if any}
Question: {question_kk}
A) {A}
B) {B}
C) {C}
D) {D}

Return the letter (or none/multiple) and a one or two sentence reason in English.
```

## Critic, call 2: review (`critic_review_v1`)

```text
You review one Kazakh multiple-choice item for a financial benchmark before it goes to a
native-speaker reviewer. You are strict: a flawed item in a benchmark is worse than a
missing one. You review independently; nobody else's opinion is shown to you.

You get: the source passage, an English reference section (may be missing; REFERENCE
ONLY), the item with its answer key and the writer's notes on each distractor, and the
answer you gave earlier without seeing the key.

Check, in this order:
1. Correctness: is the keyed option correct, given the passage and standard finance? Is
   every distractor actually wrong? If your blind answer differed from the key, decide who
   is right and explain.
2. Single answer: could an expert defend a second option?
3. Grounding: does the item use the term with the meaning it has in the passage? Does it
   need knowledge beyond the passage and general finance? Is it company trivia?
4. Term dependence: if the key term were replaced by "[TERM]", could the item still be
   answered? Set term_dependent accordingly.
5. Answer leaks: is the key guessable from length, hedging, or word overlap?
6. Distractors: is each one plausible to someone who confuses related concepts?
7. Kazakh: grammar, script (Kazakh letters only), natural wording, terminology.

Label each problem ERROR or WARNING using the rules below, with a specific explanation
and, where obvious, a suggested Kazakh fix. Do not report problems you are not sure of
as ERROR.

verdict:
- pass: no ERROR.
- revise: at least one ERROR that a rewrite could fix.
- concept_unusable: the passage cannot support a good concept question at all (for
  example it only reports figures). Use rarely.

Score 1–3 each: correctness, single_answer, naturalness, term_dependence.

{style_guide_section_8_track_a_critic_block}
{style_guide_section_2_terms}

<passage>{text}</passage>
<english_reference>{en_text or "none"}</english_reference>
Item ({subtype}):
{context_kk}
Question: {question_kk}
A) … B) … C) … D) …
Key: {answer}
Writer's rationale: {rationale}
Writer's distractor notes: {letter: why_wrong}
Your blind answer: {blind.answer}, because {blind.reason}
```
