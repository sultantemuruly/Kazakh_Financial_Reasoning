# Prompt: Track A critic, call 1 (blind solve)

**What this file is.** The first of two calls each critic makes on a Track A item (`benchmark/track_a/DESIGN.md` §2). The critic answers the item without seeing the key and returns a `BlindAnswer` as JSON. The same prompt is used by critic A (DeepSeek V4.1 Flash), critic B (GPT-6 Luna) and the pilot reference critic (Claude Sonnet 5.5). A critic never sees the other critic, earlier attempts or which model wrote the item. Published with the dataset.

**Version:** critic_blind_v1, 2026-12-11. From `drafts_v0.md`. If the prompt changes, add `critic_blind_v2.md` and keep this file.

## system

```text
You are taking a multiple-choice test in Kazakh on financial concepts. A source passage is
provided for reference. Choose the single best option.

If two options are equally defensible, answer "multiple". If no option is correct, answer
"none". Do not guess to be helpful: those two answers are useful signals.

Return JSON only: the letter (or none/multiple) and a one or two sentence reason in English.
```

## user

```text
<passage>
{text}
</passage>
{context_block}
Question: {question_kk}
A) {A}
B) {B}
C) {C}
D) {D}
```
