# Track A: which models, for $20 or less

**Status:** research note, 2026-12-10, with Sultan's decision in §0. Feeds §8 (models) and §10 (cost) of [DESIGN.md](DESIGN.md). Prices change often: check them again on the day of the full run.

## 0. Decision (Sultan, 2026-12-10)

After this research, Sultan chose to buy everything through **OpenRouter**, with a hard budget of **$20, pilot included**:

| Role | Model | OpenRouter price (in / out per 1M) |
|---|---|---|
| Generator (writer) | **Gemini 3.1 Pro**, Flex tier, thinking `medium` | $1 / $6 |
| Critic A (reviewer) | **DeepSeek V4.1 Flash**, one pinned host (DeepInfra) | $0.14 / $0.42 |
| Critic B (reviewer) | **GPT-6 Luna** | $0.10 / $0.50 |
| Concept miner | DeepSeek V4.1 Flash, same host | $0.14 / $0.42 |
| Pilot reference check | Claude Sonnet 5.5 | $2 / $10 |

Expected cost: **~$17.50 by card for ~270 concepts** (~135 final items), or ~$19.20 for 300 concepts with almost no buffer; the final count is set from the pilot's measured cost (DESIGN §10). Also agreed:

- **Every prompt's instructions are in English**, for every model; passages, questions, options and the item outputs stay in Kazakh. The generator gets 2–3 Kazakh example questions and the style guide's preferred terms for the topic.
- **Local Kazakh models (KazLLM, Sherkala, AlemLLM, Oylan) are not used to build the benchmark**: they are evaluation targets.
- The hard spend cap and the pilot checks (DESIGN §8.2) stay.

Sections 1–7 below are the research and the options as first proposed (direct vendor prices, Gemini 3.8 Flash as the recommended writer); §4.1 adds the OpenRouter prices the decision is based on. Correction to the first version: ~180 concepts gives ~90 final items, not ~120 (300 concepts → ~150 items).

**Question.** Which current API models handle Kazakh well enough to write (generator) and check (critics) Track A questions, and which combination fits a hard budget of **$20 for everything, pilot included**?

---

## 1. Bottom line

1. **$20 cannot buy a flagship generator (Opus 5.5, Sonnet 5.5, GPT-6.2 Sol) at the full 300-concept scale.** With the token counts in DESIGN.md §10, the generator alone costs ~$42 on Opus 5.5 and ~$21 on Sonnet 5.5 or Sol.
2. **Every published Kazakh measurement puts US frontier families (Claude, GPT, Gemini) ahead of Chinese models (DeepSeek, Qwen)**, and puts the smallest tiers ("Lite", "Haiku", "Nano") well below the mid tiers. There are **no published Kazakh scores for any model released in late 2026** (Opus 5.5, GPT-6.x, Gemini 3.8 / 4, DeepSeek V4, Kimi K3, GLM-5, MiniMax M3), so every choice below extrapolates from older siblings, and the pilot has to check it.
3. **Recommended setup (A, ~$14 all in, ~$6 left as buffer):** generator **Gemini 3.8 Flash**, critic A **DeepSeek V4 Flash**, critic B **GPT-6 Luna** (or Claude Haiku 5.5, whichever does better in the pilot), concept miner **DeepSeek V4 Flash**. It keeps the full 300 concepts, needs the full run **before 31 December 2026** (Gemini 3.8 Flash doubles in price on 1 January), and runs DeepSeek in off-peak hours.
4. **Fallbacks:** (B) a stronger generator, **Claude Sonnet 5.5**, on a smaller run of ~180 concepts (~$18, about 90 final items instead of 150); (C) **GPT-6.1 Terra** as generator if the run slips into January (~$17, no date risk).
5. **In the pilot, test both generators (Gemini 3.8 Flash and Sonnet 5.5) on the same 20 concepts** (+$1.40) and let the native reviewer pick. That's the cheapest way to settle the generator question with Kazakh evidence instead of guesses.
6. The Kazakh-focused models (ISSAI KazLLM, Sherkala, AlemLLM) have **no cheap hosted API**, and they are the models the benchmark will evaluate, so the pipeline must not use them anyway.

---

## 2. What has been measured on Kazakh

Only results with a Kazakh-specific number are listed. "Measured" means a paper or leaderboard reports it; nothing in this section is my estimate.

| Study (date) | Task | Results relevant here |
|---|---|---|
| **TUMLU** (ACL 2025) [1] | Native Turkic MMLU-style exams; Kazakh column, 5-shot | Claude 3.5 Sonnet **83.0**, GPT-4o **81.0**, Gemini 1.5 Pro **78.4**, Claude 3.5 Haiku 69.9, Llama 3.1 405B 69.0, Gemini 1.5 Flash 68.6, Qwen2.5 72B 62.6, Qwen2.5 7B 45.0. With CoT: Claude 3.5 Sonnet 84.1, Claude 3.5 Haiku 74.0 |
| **KazMMLU** (ISSAI/MBZUAI, ACL 2025) [2] | 23k Kazakh and Russian school/university questions, 0-shot, all questions | English prompt: GPT-4o **76.6**, DeepSeek V3 **76.9**, Llama 3.1 70B 56.2, Qwen2.5 7B 47.8, Sherkala 8B 45.6, KazLLM 8B 41.7. **Kazakh prompt:** GPT-4o 76.7, but **DeepSeek V3 falls to 45.5**. (Scores mix Kazakh and Russian questions; no Kazakh-only split is published.) |
| **MM-JudgeBench** (Findings of ACL 2026) [3] | Models as **judges** of answers, Kazakh split of M-VL-RewardBench (multimodal) | GPT-5 **80.6**, GPT-5-Mini 76.6, Gemini 2.5 Flash **75.7**, GPT-5-Nano 71.2, Grok 4.1 Fast 69.2, Qwen3-VL-32B 62.0, Claude Haiku 4.5 **51.9**, Gemini 2.5 Flash-Lite **37.9** |
| **"Left Behind"** (arXiv 2603.21036, 2026) [4] | 50 hand-written Kazakh questions, graded for accuracy, fluency and completeness | Group averages only: "English-first" models (Claude Opus 4.5, GPT-5.2, Gemini 3 Pro, Grok 4.1, Llama 4 Maverick) **88.2%**; "bilingual" Chinese models (Qwen3, DeepSeek V3.2) **79.2%**; Aya Expanse 15.7% (often answered in Kyrgyz) |
| **Kazakh QA with RAG** (Information, 2025) [5] | KazQAD-style QA | Closed-book: GPT-4o 0.60, Gemini 2.5 Flash 0.59, KazLLM 8B 0.43, Sherkala 8B 0.38. **With the gold passage:** GPT-4o 0.869, Gemini 2.5 Flash 0.87–0.89, **KazLLM 8B 0.867**, Sherkala 0.73 |
| **KazCulture** (ISSAI, 2026) [6] | Kazakh culture questions, 36 models | GPT-5 and Gemini 2.5 Pro "up to 80%"; open models "struggled"; Qwen3-32B 39.5% before fine-tuning |
| **Open-weight study** (Information, Sept 2026) [7] | KazMMLU, Kazakh GSM8K, ARC, 7–14B models | Qwen3-8B 52.7 KazMMLU / 40.4 GSM8K-kk; KazLLM 8B 49.4 / 23.0. No API models |
| **Turkic SRW paper** (ACL 2026 SRW) [8] | TUMLU Kazakh Cyrillic, open models | Qwen3.5-35B 76.4, Llama 3.3 70B 67.5, Gemma 3 12B 59.5 |
| **Qwen3.5 release** (Alibaba, 2026) [9] | Multilingual suites (no Kazakh breakdown) | Gemini 3 Pro leads MMMLU 90.6, INCLUDE 90.5, WMT24++ 80.7; Claude Opus 4.5 90.1 / 86.2 / 79.7; GPT-5.2 89.5 / 87.5 / 78.8; Qwen3.5 88.5 / 85.6 / 78.9. Vendor-reported |

Nothing found for **Kimi, GLM, MiniMax** or any Mistral model on Kazakh. Belebele (kaz_Cyrl) and FLORES have Kazakh, but no paper I found reports them for current API models; the one recent Belebele number is Qwen3-8B at 68.3% [10].

## 3. What I infer from that (guesses, labelled)

These are my readings, not measurements:

- **Family ranking for Kazakh: Claude ≈ GPT ≈ Gemini > DeepSeek ≈ Qwen > Kimi / GLM / MiniMax (unknown).** Three independent studies [1][3][4] point the same way. The gap at the top tier is about 5–10 points.
- **Tier matters more than family.** The smallest tiers drop sharply in Kazakh: Gemini 2.5 Flash-Lite 37.9 vs Flash 75.7, Claude Haiku 4.5 51.9 [3]; Claude 3.5 Haiku and Gemini 1.5 Flash ~69 vs ~80 for their big siblings [1]. OpenAI's small tiers held up best (GPT-5-Nano 71.2). Mid tiers (Gemini Flash, GPT mini/Terra) are the cheapest tier with decent measured Kazakh.
- **DeepSeek reads Kazakh content much better than Kazakh instructions.** DeepSeek V3 scored like GPT-4o with an English prompt and 31 points lower with a Kazakh prompt [2]. So DeepSeek critics should get **English instructions** with Kazakh content (DESIGN §13 decision 6 already recommends English internal fields).
- **Checking a question against its passage is easier than writing one.** With the gold passage, an 8B Kazakh model matched GPT-4o and Gemini Flash on QA [5]. That supports cheap critics for the blind-solve part. It does not show that cheap models can catch subtle Kazakh grammar or term errors; that's what the native reviewer is for.
- **Writing natural Kazakh is the hardest job, so the generator is where model quality matters.** No study measures Kazakh *generation* quality of current models directly; the "Left Behind" fluency grading [4] is the closest, and it favours the US families.
- **LLM judges are least reliable in low-resource languages** (a 2026 survey: agreement with humans drops, scores inflate) and should be validated against a human in that language and used in pairs, not alone [11]. This is what the pilot checks in DESIGN §8.2 do.

---

## 4. Prices (USD per 1M tokens, checked 2026-12-10)

Sources: Anthropic model table and the Haiku 5.5 page [12]; OpenAI via CloudZero and The Register [13]; Gemini via Google's Hydrogen post and Morph [14]; DeepSeek via Morph [15]; Qwen, Kimi, GLM, MiniMax via Morph's provider table [16]. Third-party pages can lag, so confirm on the vendor page before the run.

| Family | Model (API ID) | Input | Cached input | Output | Kazakh evidence |
|---|---|---|---|---|---|
| Anthropic | Claude Opus 5.5 (`claude-opus-5-5`) | 4.00 | 0.20 | 20.00 | Family strong [1][4]; no direct score |
| Anthropic | Claude Sonnet 5.5 (`claude-sonnet-5-5`) | 2.00 | 0.10 | 10.00 | Claude 3.5 Sonnet top on TUMLU Kazakh [1] |
| Anthropic | Claude Haiku 5.5 (`claude-haiku-5-5`) | 0.10 | 0.01 | 0.50 | Earlier Haikus weak in Kazakh [1][3] |
| OpenAI | GPT-6.2 Sol (`gpt-6.2-sol`) | 2.00 | 0.10 | 10.00 | Family strong [2][3][4] |
| OpenAI | GPT-6.1 Terra (`gpt-6.1-terra`) | 1.00 | 0.05 | 5.00 | Mid tier; GPT-5-Mini 76.6 as Kazakh judge [3] |
| OpenAI | GPT-6 Luna (`gpt-6-luna`) | 0.10 | 0.01 | 0.50 | Smallest tier; GPT-5-Nano 71.2 as Kazakh judge [3] |
| Google | Gemini 3.1 Pro (`gemini-3.1-pro-preview`) | 2.00 | 0.20 | 12.00 | Gemini 3 Pro top multilingual [9] |
| Google | Gemini 4 Hydrogen (`gemini-4-hydrogen`, new Flash class, 12 Nov) | 1.50 | 0.075 | 7.50 | None yet |
| Google | Gemini 3.8 Flash (`gemini-3.8-flash`) | 0.75 → 1.50 on 1 Jan | 0.075 | 3.75 → 7.50 on 1 Jan | Gemini 2.5 Flash 75.7 as Kazakh judge, ≈ GPT-4o on Kazakh QA [3][5] |
| Google | Gemini 3.1 Flash-Lite (`gemini-3.1-flash-lite`) | 0.25 | 0.025 | 1.50 | Gemini 2.5 Flash-Lite 37.9 as Kazakh judge [3] |
| DeepSeek | DeepSeek V4 Pro (`deepseek-v4-pro`), off-peak | 0.66 | 0.022 | 1.98 | DeepSeek V3 good with English prompts, weak with Kazakh prompts [2] |
| DeepSeek | DeepSeek V4.1 Flash (`deepseek-flash`), off-peak | 0.15 | 0.003 | 0.60 | None for this tier |
| Alibaba | Qwen3.8 Max / Qwen3.8 Flash | 2.00 / 0.15 | n/a | 6.00 / 0.47 | Qwen ~10 points behind US families [1][4][9] |
| Moonshot | Kimi K3.1 Pro (`kimi-k3.1-pro`) | 2.00 | 0.20 | 10.00 | None |
| Z.AI | GLM-5.3 / GLM-5.3-Flash | 1.40 / 0.15 | 0.26 / n/a | 4.40 / 0.50 | None |
| MiniMax | M3 / M3.1-Flash | 0.30 / 0.15 | 0.03 / 0.015 | 1.20 / 0.60 | None |

DeepSeek peak hours (double price): 01:00–04:00 and 06:00–10:00 UTC on weekdays, i.e. 06:00–09:00 and 11:00–15:00 Almaty time.

### 4.1 OpenRouter prices (checked 2026-12-10)

OpenRouter adds **no markup on tokens**, but charges **5.5% on card credit purchases** ($0.80 minimum; 5% for crypto), so $20 by card buys ~$18.96 of credits [18]. Prompt caching passes through. DeepSeek's off-peak discount does not apply, because OpenRouter serves DeepSeek V4.1 Flash through third-party hosts, priced from $0.05–0.09 to $0.58 input; pin one host so the reviewer stays the same model build for the whole run [19]. Gemini models have a **Flex** service tier at half price (slower, can be queued) [20].

| Model (OpenRouter ID) | Standard in / out | Flex in / out | Cache read |
|---|---|---|---|
| Gemini 3.1 Pro (`google/gemini-3.1-pro-preview`) | $2 / $12 | **$1 / $6** | $0.20 (standard) |
| Gemini 4 Hydrogen (`google/gemini-4-hydrogen`) | $1.50 / $7.50 | $0.75 / $3.75 | $0.075 |
| Gemini 4 Argon (`google/gemini-4-argon`, flagship) | $4 / $20 | $2 / $10 | n/a |
| Claude Sonnet 5.5 (`anthropic/claude-sonnet-5.5`) | $2 / $10 | none | $0.10 |
| DeepSeek V4.1 Flash (`deepseek/deepseek-v4.1-flash`), DeepInfra | $0.14 / $0.42 | $0.112 / $0.336 | $0.0042 |
| GPT-6 Luna (`openai/gpt-6-luna`) | $0.10 / $0.50 | cheaper Flex tier offered | $0.01 |

Writer comparison with DeepSeek V4.1 Flash and GPT-6 Luna as critics, pilot and card fee included (§5 assumptions):

| Writer | 300 concepts | What fits $20 |
|---|---|---|
| **Gemini 3.1 Pro, Flex** (chosen) | ~$19.2 with reference check (~$18.0 without) | 270 concepts with ~$2 buffer |
| Gemini 3.1 Pro, standard | ~$31.9 | ~160 concepts |
| Gemini 4 Hydrogen, Flex | ~$13.0 | 300 |
| Gemini 4 Argon, Flex | ~$28.3 | ~190 |
| Claude Sonnet 5.5 | ~$29.0 | ~180 |

Kazakh evidence for the Pro tier (no Kazakh scores exist for Gemini 3.1 Pro itself): Gemini 1.5 Pro beat Gemini 1.5 Flash by ~10 points on TUMLU Kazakh (78.4 vs 68.6) [1]; Gemini 3 Pro had the top vendor-reported multilingual scores (MMMLU, INCLUDE, WMT24++) [9]; Gemini 2.5 Pro reached ~80% on KazCulture [6].

**Kazakh-focused models.** ISSAI **KazLLM** (8B, 70B; Llama 3.1 based) and **Sherkala** (8B; Inception/MBZUAI) are open weights under research or non-commercial licences, with no paid API; **AlemLLM** (247B MoE, Astana Hub, Apache 2.0) is open but needs serious GPUs to host; ISSAI **Oylan** is a chat app without a public API [17]. None is cheaper than the API models above once hosting is counted, and KazLLM and Qwen variants are the models the benchmark evaluates (DESIGN §8.1 rule), so none is used in the pipeline.

---

## 5. Cost of each setup

Same assumptions as DESIGN §10: per generator attempt 12,000 input tokens (8,000 cached) and 3,000 output; per critic attempt 11,000 input and 3,500 output; 1.8 attempts per concept; mining 2,500 in / 800 out per passage; DeepSeek off-peak. Pilot = 20 concepts (36 attempts). Reference check = one flagship critic from a fourth family on the 20 pilot items. Script: the formulas are the ones in §10; numbers rounded.

| Setup | Generator | Critic A | Critic B | Concepts | Full run | Pilot + reference | **Total** |
|---|---|---|---|---|---|---|---|
| **A (recommended)** | Gemini 3.8 Flash, $8.0 | DeepSeek V4 Flash, $2.0 | GPT-6 Luna or Claude Haiku 5.5, $1.5 | 300 | $12.3 | $0.8 + $1.1 (Sonnet 5.5) | **~$14.2** |
| A + generator bake-off | + Sonnet 5.5 on the 20 pilot concepts | | | 300 | $12.3 | +$1.4 | **~$15.6** |
| **B (stronger writer, smaller)** | Claude Sonnet 5.5, $12.6 | DeepSeek V4 Flash, $1.2 | GPT-6 Luna, $0.9 | 180 (~90 items) | $15.2 | $1.7 + $1.1 (GPT-6.2 Sol) | **~$18.0** |
| **C (no date risk)** | GPT-6.1 Terra, $10.5 | DeepSeek V4 Flash, $2.0 | Claude Haiku 5.5, $1.5 | 300 | $14.7 | $1.0 + $1.1 (Sonnet 5.5) | **~$16.9** |
| Over budget, for reference | | | | | | | |
| A with DeepSeek V4 Pro as critic A | Gemini 3.8 Flash | DeepSeek V4 Pro, $7.7 | GPT-6 Luna | 300 | $17.9 | $2.3 | ~$20.2 |
| A run in January | Gemini 3.8 Flash at 2027 price, $16.0 | DeepSeek V4 Flash | GPT-6 Luna | 300 | $20.3 | $2.5 | ~$22.8 |
| Gemini 4 Hydrogen generator | $15.7 | DeepSeek V4 Flash | GPT-6 Luna | 300 | $20.0 | $2.5 | ~$22.4 |
| Opus 5.5 generator, halved | $21.0 | DeepSeek V4 Flash | GPT-6 Luna | 150 | $23.1 | $4.2 | ~$27.3 |
| Previous design (DESIGN.md before this note) | Opus 5.5 | DeepSeek V4 Pro | Gemini 3.8 Flash | 300 | ~$63 | ~$5 | ~$68 |

Why A over B: A keeps the full queue (~150 final items, matching Track B) and leaves ~$6 of buffer for the unknowns (Kazakh tokenisation, acceptance rate, retries). Among the cheap tiers, Gemini Flash has the best measured Kazakh [3][5]. B buys a stronger writer at the cost of ~60 final items and almost no buffer. The bake-off in the pilot tells you whether the difference in Kazakh writing is worth that.

Families: in A the generator is Google and the critics are DeepSeek and OpenAI (or Anthropic), so no model judges its own family. In B the generator is Anthropic, so critic B must be OpenAI (Luna), not Haiku. The reference check always uses a family not otherwise in the setup.

**Critic B: Luna or Haiku 5.5?** Same price. OpenAI's previous small tier was the better Kazakh judge (GPT-5-Nano 71.2 vs Claude Haiku 4.5 51.9 [3]), but Haiku 5.5 is newer and Anthropic reports it beating Luna on most (English) benchmarks. Run both on the pilot (~$0.10 extra) and keep the one that agrees better with the reviewer.

---

## 6. If the pilot shows the cheap setup is not good enough

Levers, in the order I'd pull them (cost changes are for the full run of setup A):

1. **Make critic B conditional.** Run critic A first; call critic B only if critic A passes. The critics stay independent (B never sees A's verdict). Saves roughly a third to a half of critic B. Small saving in A, bigger if a critic is upgraded.
2. **Cache the critic prompt prefix** (system prompt and style-guide block, ~4,000 tokens, identical for every call). DeepSeek and Gemini cache automatically at 10% or less of the input price; saves ~15% of critic cost.
3. **Upgrade the weaker critic** if it misses the §8.2 targets: DeepSeek V4 Flash → DeepSeek V4 Pro (+$5.6, total ~$20 with lever 1 and 2 and without the reference check).
4. **Fewer concepts.** 300 → 240 concepts saves ~20% of everything (~$2.5 in A, ~$3 in B) and gives ~120 final items (×0.5 rule: concepts → final items). The plan originally had ~100 items per track.
5. **Two attempts instead of three.** Saves ~10%; loses the items the third attempt would fix.
6. **Lower generator effort** (shorter reasoning). Only if the pilot shows output tokens, not input, dominate and quality holds.
7. **Batch APIs (50% off)** for Gemini, OpenAI and Anthropic, by running the graph in waves (all first attempts, then all critiques, then all revisions). This halves those costs and could fit Sonnet 5.5 at full scale, but each wave can take up to 24 hours and the driver gets more complex. Not worth it for setup A; worth considering only if B wins the bake-off and 150 items matter.

Whatever the setup, set a hard spend cap in `config.yaml` (`max_spend_usd: 18`): `run.py` sums the logged usage and stops cleanly when it is reached, so the $20 limit cannot be crossed by surprise.

---

## 7. What the pilot must decide

1. Generator: Gemini 3.8 Flash vs Claude Sonnet 5.5 on the same 20 concepts, judged by the native reviewer on Kazakh naturalness, term correctness and distractor quality.
2. Critic B: GPT-6 Luna vs Claude Haiku 5.5, by the §8.2 planted-flaw and agreement checks.
3. Whether DeepSeek V4 Flash is good enough as critic A, or needs V4 Pro.
4. Real tokens per call (Kazakh text may use more tokens than assumed) and the real acceptance rate, to recompute §10 before the full run.

---

## Sources

1. TUMLU: A Unified and Native Language Understanding Benchmark for Turkic Languages, ACL 2025. https://arxiv.org/html/2502.11020v2
2. KazMMLU: Evaluating Language Models on Kazakh, Russian, and Regional Knowledge of Kazakhstan, ACL 2025. https://arxiv.org/html/2502.12829v2
3. Lost in Translation: Do LVLM Judges Generalize Across Languages? Findings of ACL 2026. https://aclanthology.org/2026.findings-acl.1746.pdf
4. Left Behind: Cross-Lingual Transfer as a Bridge for Low-Resource Languages in LLMs, arXiv 2603.21036. https://arxiv.org/html/2603.21036v1
5. A Systematic Evaluation of LLMs and RAG for Kazakh Question Answering, Information 16(11):943, 2025. https://www.mdpi.com/2078-2489/16/11/943
6. ISSAI, KazCulture dataset announcement, 19 March 2026. https://issai.nu.edu.kz/2026/03/19/introducing-cultural-knowledge-in-language-models-kazculture-dataset-for-kazakh-culture/
7. When Does Fine-Tuning Matter for a Low-Resource Language? Information 17(9):921, Sept 2026. https://www.mdpi.com/2078-2489/17/9/921
8. Processing Inconsistency Predicts Language Competence, ACL 2026 SRW. https://aclanthology.org/2026.acl-srw.94.pdf
9. Qwen3.5: Towards Native Multimodal Agents (Alibaba Cloud blog). https://www.alibabacloud.com/blog/qwen3-5-towards-native-multimodal-agents_602894
10. EMNLP 2026 main, paper 2113 (Belebele energy/accuracy study). https://aclanthology.org/2026.emnlp-main.2113.pdf
11. Challenges and Recommendations for LLM-as-a-Judge in Multilingual Settings and for Low-Resource Languages, arXiv 2607.02235. https://arxiv.org/pdf/2607.02235
12. Anthropic, Claude Haiku 5.5 page. https://anthropic.com/claude-haiku-5-5 ; Anthropic API model table (Opus 5.5, Sonnet 5.5 prices).
13. CloudZero, OpenAI API pricing (updated 25 Nov 2026). https://www.cloudzero.com/blog/openai-pricing/ ; The Register on GPT-6.1 Terra, 26 Oct 2026. https://theregister.com/ai-and-ml/2026/10/26/openai-rolls-out-budget-priced-mid-tier-gpt-61-terra/5305574
14. Google, Introducing Gemini 4 Hydrogen, 12 Nov 2026. https://blog.google/innovation-and-ai/models-and-research/gemini-models/introducing-gemini-4-hydrogen ; Morph, Gemini API pricing Dec 2026. https://www.morphllm.com/gemini-api-pricing
15. Morph, DeepSeek API pricing Dec 2026. https://www.morphllm.com/deepseek-api
16. Morph, LLM API providers and pricing Dec 2026. https://www.morphllm.com/llm-api
17. Raem.kz, Қазақша нейрожелілер: KazLLM, AlemLLM, Oylan және Sherkala. https://raem.kz/kz/qazaqsha-neirozheliler/ ; The Astana Times on OpenAI and Qazaq Tili, Sept 2026. https://astanatimes.com/2026/09/chatgpts-kazakh-language-push-shows-why-ai-must-go-beyond-english/
18. OpenRouter, Simplifying our platform fee (updated 11 June 2026). https://openrouter.ai/blog/announcements/simplifying-our-platform-fee/ ; OpenRouter FAQ. https://openrouter.ai/docs/faq
19. OpenRouter, DeepSeek V4.1 Flash providers. https://openrouter.ai/deepseek/deepseek-v4.1-flash ; GPT-6 Luna. https://openrouter.ai/models/openai/gpt-6-luna ; Claude Sonnet 5.5. https://openrouter.ai/anthropic/claude-sonnet-5.5
20. OpenRouter, Gemini 3.1 Pro Preview. https://openrouter.ai/google/gemini-3.1-pro-preview ; Gemini 4 Hydrogen. https://openrouter.ai/models/google/gemini-4-hydrogen ; Gemini 4 Argon. https://openrouter.ai/google/gemini-4-argon
