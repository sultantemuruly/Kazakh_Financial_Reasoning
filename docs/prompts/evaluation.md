# Prompts: benchmark evaluation

**What this file is.** The two prompts that [`eval/eval_t4.ipynb`](../../eval/eval_t4.ipynb) shows to every model, raw or fine-tuned. Each is sent as one user message, without a system message, in the model's own chat template (Qwen3 with `enable_thinking=False`, as in training). `eval/check_eval_t4.py` checks that this file and the notebook have the same text.

**Version:** v1, 2026-12-26. The wording was written by Claude and has not been checked by a native speaker. If a prompt changes, add a new version and keep the old text: scores from different versions are not comparable.

## Track A

`{context}` is `Мәтін үзіндісі:` with the excerpt, and is empty when the question has none. `{options}` is the four options as `A) …` to `D) …`, one per line.

```text
{context}{question}

{options}

Бір дұрыс нұсқаны таңдаңыз. Түсіндірме жазбай, тек мына түрде жауап беріңіз:
Жауабы: дұрыс нұсқаның әрпі (A, B, C немесе D)
```

## Track B

```text
{question}

Есепті қадамдап шығарыңыз. Соңғы жолға тек қорытынды жауапты мына түрде жазыңыз:
Жауабы: сан және өлшем бірлігі
```
