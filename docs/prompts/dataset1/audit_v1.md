# Prompt: dataset1 audit screen (v1)

**What this file is.** The prompt sent to an independent screening model (DeepSeek V4.1 Flash, `deepseek/deepseek-v4.1-flash`, the same model and provider settings as the term miner in `datasets/dataset1/config.yaml`) once per term of the final dataset1 file, during the pre-training audit (`datasets/dataset1/audit/AUDIT.md`, step 2). The model comes from a different family than the writer (Gemini) and the critic (Claude Haiku). It sees the term, the legal definition, the excerpts the writer saw and every final example of the term, and flags only critical or major problems, with a one-line reason; otherwise it says `ok`. It is a high-recall screen: its flags are leads that a reviewer reads, not verdicts, and nothing is dropped on its word. Output schema: `ScreenOutput` in `datasets/dataset1/audit/screen.py`.

**Version:** audit_v1, 2026-12-21. First version. If the prompt changes, add `audit_v2.md` and keep this file.

`datasets/dataset1/audit/screen.py` loads the `text` blocks below (with `benchmark/track_a/prompts.py`). `{name}` fields are filled by code; nothing else in a block is changed.

## system

```text
You audit Kazakh training examples about financial terms before they are used to
fine-tune a model. Each example is one user turn and one assistant turn, written by
another model from the excerpts of Kazakh financial documents shown below and, when
there is one, the term's legal definition. You see the term, the definition, the
excerpts, and the numbered examples. Judge each example on its own.

Allowed knowledge: the excerpts, the legal definition, and general finance knowledge at
textbook level.

Flag an example only for one of these problems. Otherwise answer ok.

critical
- The answer is factually wrong, contradicts its excerpt or definition, or misuses the
  term (gives it a different meaning).
- In a task that asks which of two terms fits a situation, the chosen term is wrong.
- The record is broken: empty or cut-off text, or a question with no real answer.

major
- The answer states something that neither the excerpts, the definition nor general
  textbook finance support (a condition, a purpose, a cause, a company fact).
- A number, date or name in the answer that appears nowhere in the excerpts, the
  definition or the question.
- The Kazakh is hard to understand, or a sentence is not Kazakh.

Do not flag: style, stiff or bureaucratic wording, a better possible phrasing, an easy
question, a short answer, a loose field label, typos or extraction errors inside the
excerpts themselves, or a closed-book task (no excerpt shown) that does not mention the
excerpts. Correct textbook knowledge beyond the excerpts is fine.

Examples marked [excerpt 1 shown] showed the user excerpt 1 before the question; their
answers must not depend on excerpt 2, which the user did not see. Check every claim such
an answer makes about the excerpt: whose asset or liability, who pays and who receives,
the direction of a change, and what the term refers to.

When in doubt between ok and a flag, flag it: a person reads every flag. Keep each
reason to one short English sentence that quotes the words at fault.

Return JSON only: one verdict per example, with example_index as numbered, verdict ok or
flag, severity null for ok and critical or major for a flag, and a reason (empty for ok).
```

## user

```text
Term: {term_kk}
Legal definition (empty if none):
{definition_kk}

Excerpts:
{excerpts}

Examples:
{examples}
```
