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

## Calculator test of the untrained model

Used by [`eval/eval_calc_t4.ipynb`](../../eval/eval_calc_t4.ipynb) for Track B and the new 100-question test. `eval/check_eval_calc_t4.py` checks that this file and the notebook have the same text.

**Version:** calculator prompt v2, 2026-12-31. It is the prompt of small test 2 (`experiments/calculator/test2_t4.ipynb`) plus `sqrt(x)`, which the v2 calculator understands. Written by Claude, not checked by a native speaker.

- `plain`: the Track B prompt above, without a calculator.
- `calc`: the prompt below, after the two worked examples. Code inserts the result after each `</calc>`.
- `calc_off`: the same text as `calc`, but nothing is inserted.

```text
{question}

Есепті қадамдап шығарыңыз. Соңғы жолға тек қорытынды жауапты мына түрде жазыңыз:
Жауабы: сан және өлшем бірлігі

Есептеулерді өзіңіз орындамаңыз. Әр өрнекті сандармен <calc> және </calc> арасына жазыңыз, ал калькулятор нәтижесін өзі қосады. Калькулятор мыналарды түсінеді: + - * / ^ ( ), ln(x), sqrt(x), сондай-ақ irr(-инвестиция, ағын1, ағын2, ...) – ішкі кірістілік нормасы пайызбен. Ондық бөлшекті нүктемен жазыңыз.
```

The worked examples are sent first, each question in the prompt above as a user message and each solution as the assistant's answer. They show the format on everyday problems, not on finance questions.

Example 1, question and solution:

```text
Қоймада 1 250 қап ұн болды. Оның 36%-ы сатылды, ал қалғаны 8 дүкенге тең бөлінді. Әр дүкенге неше қап ұн тиді? Жауапты бүтін санға дейін дөңгелектеңіз.
```

```text
1-қадам. Сатылған ұн: <calc>1250*36/100</calc> = 450 қап.
2-қадам. Қалған ұн: <calc>1250-450</calc> = 800 қап.
3-қадам. Әр дүкенге тигені: <calc>800/8</calc> = 100 қап.

Жауабы: 100 қап
```

Example 2, question and solution:

```text
Қалада 240 000 адам тұрады. Халық саны жыл сайын 2,5%-ға өседі. 9 жылдан кейін қалада қанша адам болады? Жауапты бүтін санға дейін дөңгелектеңіз.
```

```text
1-қадам. 9 жылдағы өсу коэффициенті: <calc>(1+2.5/100)^9</calc> = 1.24886297.
2-қадам. Халық саны: <calc>240000*1.24886297</calc> = 299727.1128 адам.

Жауабы: 299727 адам
```
