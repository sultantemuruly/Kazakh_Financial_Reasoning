# Prompt: Track A critic, call 2 (review)

**What this file is.** The second call each critic makes on a Track A item (`benchmark/track_a/DESIGN.md` §2, §4). The critic sees the key, the writer's notes and its own blind answer, and returns a `CritiqueOutput` as JSON (verdict, typed issues, scores). Used by critic A, critic B and the pilot reference critic. Published with the dataset.

**Version:** critic_review_v7, 2026-12-14. Changes from critic_review_v6: after `batch-01`, where both critics passed items whose stem wording ruled out every distractor («бюджеттік кредит», «өзге жиынтық кіріс», «жасыл облигациялар»), check 6 asks the critic to test each distractor against the stem's own words, following the new §8 special case. If the prompt changes, add `critic_review_v8.md` and keep this file.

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
   knowledge within the passage and general finance? Is it a company fact? For a passage
   that lists document titles, follow the special case. (TERM_MISUSED, TERM_WRONG,
   OUTSIDE_KNOWLEDGE, TRIVIA)
4. Term dependence: replace the key term with "[TERM]": can the item still be answered?
   Could a smart reader who knows no finance rule out every distractor from everyday
   meanings? Set term_dependent to false if so. For naming questions and items with an
   excerpt, apply the special cases, not this test alone. (TERM_NOT_NEEDED)
5. Answer leaks: is the key guessable from a shared root (not a synonym), from length, or
   because it is singled out: the only option on the stem's topic or dimension, even
   through a synonym? Are all four options variations on the same dimension? (ANSWER_LEAK)
6. Distractors: for each one, name the confusion that would make a learner pick it.
   Count the distractors that need no finance knowledge to rule out. Test each one against
   the stem's own words: does a word in the stem (repaid, excludes profit, «жасыл») rule it
   out, or leave the key as the only match? (special case in the rules) Report one issue per
   weak distractor, with its letter as location. (DISTRACTOR_IMPLAUSIBLE: ERROR for two or
   more, WARNING for one; code downgrades a single one)
7. Kazakh: grammar, script (Kazakh letters only), natural wording, terminology. Does any
   option carry an abbreviation that is not established (not in the terms list or the
   passage), such as «(ННШ)» after a distractor? (LANGUAGE_ERROR, TERM_WRONG,
   TERM_NOT_PREFERRED, SOUNDS_TRANSLATED, TOO_LONG)

For each problem give the code, the severity the rules assign (TERM_NOT_PREFERRED,
SOUNDS_TRANSLATED, TOO_LONG and OTHER are always WARNING), a specific English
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
