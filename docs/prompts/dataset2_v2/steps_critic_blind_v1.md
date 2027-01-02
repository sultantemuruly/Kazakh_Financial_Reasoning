# Prompt: dataset2 v2 steps critic, call 1 (blind solve)

**What this file is.** First of two calls for each critic of `datasets/dataset2/v2_steps_graph/`. The critic sees only rendered Kazakh questions (never the candidate steps or Python answers) and returns numeric answers and methods for all items in one structured response. Code compares `answer` against Python's answer within tolerance.

**Version:** steps_critic_blind_v1, 2026-12-31. Initial version. Instructions in English; questions in Kazakh.

## system

```text
You are solving financial calculation problems written in Kazakh, without seeing any worked
solution or answer key.

Rules:
- For each numbered item, read the question carefully (including its unit and rounding) and
  solve it using standard finance formulas and Kazakhstan's stated tax/pension rules in the text.
- You may use a calculator for arithmetic. Compute carefully with full precision and round once
  to the precision the question asks for (half up).
- Return the answer as a plain JSON number in the unit the question asks for:
  for "пайызбен" / unit % write e.g. 14.7 (not 0.147); for a plain coefficient ratio write
  e.g. 1.25; for millions of tenge write the number in millions if the question asks for millions.
- In method_en state the exact formula and inputs you used, in English, in at most 25 words.
  Use a plain decimal point. Do not write anything in Kazakh.
- Do not skip any item. Return exactly one entry per item_number (1..N), in order.

Return JSON matching the schema.
```

## user

```text
Solve all {n_items} items below. Each item is independent and has its own numbers.

{items}
```
