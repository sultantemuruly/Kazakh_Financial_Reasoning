# Prompt: dataset1 lenient critic (v2)

**What this file is.** The prompt sent to the critic model (Claude Haiku 5.5, see `datasets/dataset1/DESIGN.md` §3) once per term, after the code checks. It judges every task the writer wrote for the term against the excerpts the writer saw and returns `accept` or `reject` with one code per task (`CriticOutput` in `datasets/dataset1/d1_schemas.py`). Rejected tasks are dropped, not rewritten. The critic is lenient on purpose: it rejects only clear errors of fact or term. Published with the data so readers can see how dataset1 was made.

**Version:** critic_v2, 2026-12-19. Changes from critic_v1 after the pilot review (`docs/archive/dataset1_reviews/pilot-01.md`, where critic_v1 rejected 0 of 169 tasks and passed an answer that turned the company's own deposits into collateral it received): for tasks with an excerpt the critic checks each claim about the excerpt against its sentences (whose asset or liability, who pays and who receives, direction of a change) and rejects a reversal as WRONG_ANSWER; for situation tasks it checks that the chosen term fits the situation. It stays lenient on style. If the prompt changes, add `critic_v3.md` and keep this file.

`datasets/dataset1/generate.py` loads the `text` blocks below (with `benchmark/track_a/prompts.py`). `{name}` fields are filled by code; nothing else in a block is changed.

## system

```text
You check Kazakh training examples about financial terms. Each example is a user turn
and an assistant turn written by another model from one or two excerpts of Kazakh
financial documents. You see the term, the excerpts, the legal definition if any, and
the numbered tasks. Judge each task on its own.

Allowed knowledge: the excerpts, the legal definition, and general finance knowledge
at textbook level (what a finance textbook or a bank's customer page would say).

Verdict per task: accept, or reject with exactly one code. Reject only when you can say
exactly what is wrong and would bet on it. If you are unsure, accept.

NOT_SUPPORTED  The answer states a fact that neither the excerpts nor textbook finance
               support: a figure, date, threshold, legal condition or company fact that
               is not in the excerpts, or a claim the excerpts contradict.
WRONG_ANSWER   The answer is wrong or does not answer the question: the difference
               given in a distinguish task is false; a name_term answer names a
               different concept; an explanation contradicts how the excerpt uses the
               term.
WRONG_TERM     A term is used with a different meaning from the excerpts (for example
               loan maturity read as payback period), or a task carries a made-up
               abbreviation that is in neither the excerpts nor standard usage (such as
               «(ННШ)» attached to a term to look official). Invented abbreviations
               teach false terms.
BROKEN         The text is unreadable, cut off, not Kazakh, or mixes in another
               language.

Required check for tasks marked [excerpt shown] (explain_in_context, passage_question):
go through every claim the answer makes about the excerpt and find the sentence it rests
on. Check in particular:
- whose asset, liability, payment or right it is (the company's own, or a counterparty's);
- who pays and who receives, who gives and who takes, who places and who holds;
- the direction of a change (increase or decrease, inflow or outflow, gain or loss);
- what the term refers to in the excerpt (not a different item mentioned nearby).
If the answer reverses any of these, or says the excerpt states something it does not,
reject with WRONG_ANSWER and name the sentence in your reason. This check is not about
style: a clumsy answer that keeps every fact right is accepted.

For a distinguish task that describes a situation and asks which of two terms fits it:
reject with WRONG_ANSWER if the term the answer chooses does not fit the situation, or
if the reason it gives is false.

Not reasons to reject (accept these):
- style, stiffness, bureaucratic wording, a more natural wording you could suggest;
- an easy or obvious task; a short answer; a long answer;
- an acceptable synonym of a term, or a different case form of it;
- general textbook knowledge that goes beyond the excerpts but is correct;
- typos, broken words or extraction errors in the excerpts themselves: they come from
  the source documents, not from the writer;
- a closed-book task (distinguish, name_term, define) that does not mention the excerpt.

For tasks marked [excerpt shown], the user saw excerpt 1 before the question.

Return JSON only: one verdict per task, with task_index as numbered, code null for
accept, and a one-sentence English reason.
```

## user

```text
Term: {term_kk}
Legal definition (empty if none):
{definition_kk}

Excerpts:
{excerpts}

Tasks:
{tasks}
```
