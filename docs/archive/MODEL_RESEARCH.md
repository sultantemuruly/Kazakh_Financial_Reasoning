# Track A: model choice for a $20 budget

Research note, 2026-12-10. It explains the model choice in [DESIGN.md](../../benchmark/track_a/DESIGN.md) §6. Prices are OpenRouter's, per 1M tokens, checked 2026-12-10. Check them again before the run.

## Decision (Sultan, 2026-12-10)

| Role | Model | In / out | Why |
|---|---|---|---|
| Writer | Gemini 3.1 Pro, Flex tier | $1 / $6 | Pro tier has the best Kazakh evidence of the models that fit $20 at scale; Flex halves the price |
| Critic A | DeepSeek V4.1 Flash, pinned host (DeepInfra) | $0.14 / $0.42 | Different family, reasoning model, very cheap |
| Critic B | GPT-6 Luna | $0.10 / $0.50 | Third family; OpenAI's small tier was the strongest small Kazakh judge measured |
| Concept miner | DeepSeek V4.1 Flash | $0.14 / $0.42 | Extraction only; code checks every quote |
| Pilot reference | Claude Sonnet 5.5 | $2 / $10 | One flagship check of the cheap critics |

About 270 concepts (~135 final items) for ~$17.50 by card, pilot included. The final count is set from the pilot's measured cost. Every prompt's instructions are in English. **Local Kazakh models (KazLLM, Sherkala, AlemLLM, Oylan) are not used in the pipeline:** they are evaluation targets, and none has a cheap hosted API.

## Key evidence

No model released in late 2026 has a published Kazakh score, so the evidence below comes from older models in each family. The pilot (DESIGN §7) has to confirm the choice.

- **US families lead in Kazakh.** TUMLU Kazakh: Claude 3.5 Sonnet 83.0, GPT-4o 81.0, Gemini 1.5 Pro 78.4, Qwen2.5 72B 62.6 [1]. Hand-graded Kazakh answers: US models 88.2% vs Chinese bilingual models (Qwen3, DeepSeek V3.2) 79.2% [4].
- **Tier matters more than family.** Gemini 1.5 Pro beat 1.5 Flash by ~10 points on TUMLU Kazakh [1]. As Kazakh judges, Gemini 2.5 Flash scored 75.7, Flash-Lite 37.9, Claude Haiku 4.5 51.9, and GPT-5-Nano 71.2 [3]. This is why the writer is a Pro model and critic B is OpenAI's small tier.
- **DeepSeek needs English instructions.** On KazMMLU, DeepSeek V3 scored 76.9 with an English prompt and 45.5 with a Kazakh prompt [2]. Hence every prompt's instructions are in English.
- **Checking with the passage is easier than writing.** Given the gold passage, KazLLM 8B matched GPT-4o on Kazakh QA (0.867 vs 0.869) [5]. That supports cheap critics for blind solving, but not for catching subtle grammar errors, which the native reviewer covers.
- **LLM judges are least reliable in low-resource languages.** Use two judges and validate them against a human in the language [6], as the pilot checks do.

## Alternatives considered

| Writer (same critics) | 300 concepts, by card | Verdict |
|---|---|---|
| **Gemini 3.1 Pro, Flex** | ~$19.2 | chosen, at 270 concepts for a buffer |
| Gemini 3.1 Pro, standard tier | ~$31.9 | fits only ~160 concepts |
| Claude Sonnet 5.5 | ~$29.0 | fits only ~180 concepts |
| Gemini 4 Argon, Flex | ~$28.3 | fits only ~190 concepts |
| Gemini 4 Hydrogen, Flex | ~$13.0 | fallback if Flex queuing makes 3.1 Pro unusable |

Not used: Opus 5.5 and GPT-6.2 Sol (too expensive), any Flash-Lite tier (weak as a Kazakh judge [3]), Kimi, GLM and MiniMax (no Kazakh evidence).

## Fallbacks

- **A critic fails the pilot checks:** GPT-6 Luna → Claude Haiku 5.5 (same price), or DeepSeek V4.1 Flash → DeepSeek V4 Pro. Pay for it by cutting concepts.
- **Flex is unusable** (constant queuing or failures): Gemini 4 Hydrogen on Flex.
- **Pilot costs more than assumed:** thinking `low` on first attempts, call critic B only when A passes, cache the critics' shared prefix, then fewer concepts.

OpenRouter notes: no token markup, but card top-ups carry a 5.5% fee, so $20 buys ~$18.96 of credits [7]. DeepSeek's off-peak discount doesn't apply through OpenRouter. Pin the DeepSeek host so the reviewer stays the same model build [8]. Gemini's Flex tier is half price but can be queued [9].

## Sources

1. TUMLU, ACL 2025. https://arxiv.org/html/2502.11020v2
2. KazMMLU, ACL 2025. https://arxiv.org/html/2502.12829v2
3. Lost in Translation: Do LVLM Judges Generalize Across Languages? Findings of ACL 2026. https://aclanthology.org/2026.findings-acl.1746.pdf
4. Left Behind, arXiv 2603.21036. https://arxiv.org/html/2603.21036v1
5. LLMs and RAG for Kazakh QA, Information 16(11):943, 2025. https://www.mdpi.com/2078-2489/16/11/943
6. LLM-as-a-Judge in multilingual and low-resource settings, arXiv 2607.02235. https://arxiv.org/pdf/2607.02235
7. OpenRouter platform fee. https://openrouter.ai/blog/announcements/simplifying-our-platform-fee/
8. OpenRouter, DeepSeek V4.1 Flash providers. https://openrouter.ai/deepseek/deepseek-v4.1-flash
9. OpenRouter, Gemini 3.1 Pro Preview. https://openrouter.ai/google/gemini-3.1-pro-preview
