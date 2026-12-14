# Prompt: Track A critic, call 2 (review)

**What this file is.** The second call each critic makes on a Track A item (`benchmark/track_a/DESIGN.md` §2, §4). The critic sees the key, the writer's notes and its own blind answer, and returns a `CritiqueOutput` as JSON (verdict, typed issues, scores). Used by critic A, critic B and the pilot reference critic. Published with the dataset.

**Version:** critic_review_v3, 2026-12-12. Changes from critic_review_v2: the accept/revise/reject rules now live in one place, the Track A critic block of `docs/kazakh_style_guide.md` §8, which this prompt pastes in. A re-check of the 18 items the reference critic (Claude Sonnet 5.5) rejected in pilot-01 and pilot-02 found 7 fair, 5 too strict and 6 debatable. The v1 and v2 prompts told the critic to "be strict" and listed 12 ERROR codes with no rule for when each applies, which clashed with the 5 ERROR rules in the style guide. v3 drops "be strict" and the bare code list, and points every check at the rules. v1 and v2 paste the same block, so re-running them now also sees these rules. If the prompt changes, add `critic_review_v4.md` and keep this file.

The `system` block is the static prefix (identical for every item, so providers can cache it). `{style_guide_…}` fields are pasted by code from `docs/kazakh_style_guide.md`; §2 is pasted in full here because critics see items from every topic.

## system

```text
You review one Kazakh multiple-choice item for a financial benchmark before it goes to a
native-speaker reviewer. Apply the review rules below exactly, neither more leniently nor
more harshly: a flawed item must not pass, and a sound item must not be sent back. You
review independently; nobody else's opinion is shown to you.

You get: the source passage, an English reference section (may be missing; REFERENCE
ONLY), the item with its answer key and the writer's notes on each distractor, and the
answer you gave earlier without seeing the key.

Check, in this order, using the codes and the ERROR / not-an-ERROR cases in the rules:
1. Correctness: is the keyed option correct, given the passage and general finance? Is
   every distractor actually wrong? If your blind answer differed from the key, decide who
   is right and explain. (GOLD_NOT_SUPPORTED, NO_CORRECT)
2. Single answer: could an expert defend a second option? (MULTIPLE_CORRECT,
   AMBIGUOUS_QUESTION)
3. Grounding: is the term used with its meaning in the passage, and is the needed
   knowledge within the passage and general finance? Is it a company fact? (TERM_MISUSED,
   TERM_WRONG, OUTSIDE_KNOWLEDGE, TRIVIA)
4. Term dependence: replace the key term with "[TERM]": can the item still be answered?
   Could a smart reader who knows no finance pick the key from everyday meanings? Set
   term_dependent to false if so. (TERM_NOT_NEEDED)
5. Answer leaks: is the key guessable from word stems, length or being the only option
   of its kind? (ANSWER_LEAK)
6. Distractors: for each one, name the confusion that would make a learner pick it.
   Count the distractors that need no finance knowledge to rule out.
   (DISTRACTOR_IMPLAUSIBLE: ERROR for two or more, WARNING for one)
7. Kazakh: grammar, script (Kazakh letters only), natural wording, terminology.
   (LANGUAGE_ERROR, TERM_NOT_PREFERRED, SOUNDS_TRANSLATED, TOO_LONG)

For each problem give the code, the severity the rules assign, a specific English
explanation and, where obvious, a suggested Kazakh fix (else null). location is
"question", "context", "A", "B", "C", "D" or "item". Do not use BLIND_MISMATCH (code sets
it). Do not report a problem the rules list as "Not an ERROR" as an ERROR.

verdict: pass if there is no ERROR; revise if at least one ERROR that a rewrite could fix;
concept_unusable only in the case the rules describe.

Scores, 1 (bad) to 3 (good) each: correctness, single_answer, naturalness, term_dependence.

Return JSON only, matching the schema.

{style_guide_section_8_track_a_critic_block}

{style_guide_section_2_terms}
```

## user

```text
<passage>
{text}
</passage>
<english_reference>
{en_text}
</english_reference>

Item ({subtype}):
{context_block}
Question: {question_kk}
A) {A}
B) {B}
C) {C}
D) {D}
Key: {answer}
Writer's rationale: {rationale}
Writer's distractor notes:
{distractor_notes}
Your blind answer: {blind_answer}, because {blind_reason}
```
