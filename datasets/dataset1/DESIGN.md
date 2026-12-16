# dataset1 design: terminology instruction data

This file records how I plan to build dataset1, the terminology data for adapters A1 and A2 (see [../PLAN.md](../PLAN.md)). Agreed on 2026-12-16. Nothing here has been generated or trained yet.

## Approach

dataset1 is **instruction data generated from the clean training pool**: each example is a Kazakh instruction and a Kazakh answer about a financial term, grounded in a passage that uses the term. The adapters are trained on these examples with supervised fine-tuning (SFT).

I considered two ways to teach terminology:

| Option | What the model sees | Decision |
|---|---|---|
| (a) Continued pretraining | The raw passages, as plain text | Not chosen |
| (b) Instruction tuning on synthetic tasks | Tasks built from the passages: define a term, explain it in context, pick the right term, relate two terms | **Chosen** |

Option (b) matches how the benchmark asks questions and how a fine-tuned assistant is used, and it fits a LoRA adapter trained on a few thousand examples. It follows work that turns domain text into reading-comprehension and instruction tasks:

- Cheng, Huang and Wei, *Adapting Large Language Models via Reading Comprehension* (AdaptLLM), ICLR 2024. It includes a finance domain.
- Cheng et al., *Instruction Pre-Training: Language Models are Supervised Multitask Learners*, EMNLP 2024.
- Wang et al., *Self-Instruct: Aligning Language Models with Self-Generated Instructions*, ACL 2023.

## Input

`datasets/quality/passages.jsonl`: the training pool after the benchmark overlap check and the quality filter. As of 2026-12-16 it holds 8,913 passages (about 1.58M words) from 47 documents: current versions of 12 laws and the 2026 Tax Code, and annual reports and financial statements dated 2021 to 2026. See [../README.md](../README.md) for how it is built.

Terms come **only from this pool**, never from benchmark items or concepts.

## Pipeline

### 1. Term extraction (no LLM)

A deterministic script builds a candidate term list with the passages that support each term:

- **Legal definitions.** Laws and the Tax Code define their terms in fixed forms, such as numbered items in a "негізгі ұғымдар" article («1) X – …;») and sentences like «X деп … түсініледі». These give a term together with its official definition.
- **Frequent noun phrases.** Multi-word phrases that recur across several documents (by document frequency, not raw count), after stop words and numbers are removed.
- **Glossaries and abbreviation lists** in annual reports, where they survive the quality filter.

Each term records its source documents and passage ids. Terms are grouped by area (tax, banking, insurance, pensions, securities, corporate reporting) to show which areas are thin.

### 2. Task writing (LLM writer)

For each term, the writer receives the term and one or two supporting passages and writes a few tasks of these types:

| Type | Example instruction |
|---|---|
| Define | Define the term as used in Kazakhstan's financial regulation. |
| Explain in context | Given the passage, explain what the term means here and why it matters. |
| Pick the term | Given a definition or a described situation, choose the correct term from options. |
| Relate two terms | Explain how two terms from the same area differ or connect. |

Rules:

- Every answer must follow from the given passage. The writer may not add facts the passage does not support.
- All text is in Kazakh and follows [docs/kazakh_style_guide.md](../../docs/kazakh_style_guide.md).
- Tasks quote at most short spans of the passage, since many sources allow only short quotes.
- Figures, dates and names stay as the source gives them, with the source date kept.

I will reuse Track A's model setup and runner where it fits: OpenRouter through the `openai` SDK, the writer model, structured outputs and the spend cap that stops a run before it exceeds its budget.

### 3. Grounding check (LLM critic)

A cheaper critic model reads each task with its passage and accepts or rejects it:

- the answer is supported by the passage,
- the question has one correct answer (for "pick the term", exactly one option is right),
- the Kazakh is correct and the terms follow the style guide.

Rejected tasks are dropped, not rewritten.

### 4. Overlap check and dedup (no LLM)

- The same n-gram check as `overlap/overlap.py` runs on every generated example against all benchmark items and blocklisted documents. Any match drops the example.
- Near-duplicate examples are removed, along with exact copies of a source sentence used as an answer.

### 5. Human review

I review a random sample (about 100 examples, spread over task types and areas) for grounding, correctness and language, using the same approach as the Track A review. If the sample shows a systematic problem, the prompt or the critic is fixed and the affected examples are regenerated.

## Outputs

- `datasets/dataset1/`: the scripts and a committed `report.md` with counts per step, task type and area, critic pass rates and review results.
- The generated examples (jsonl) are gitignored, like the rest of the extracted data.
- A train/validation split by source document, so no document contributes to both.
- After generation, a report of how many dataset1 terms also appear in the benchmark. Some overlap is expected, because that is the effect being measured. The n-gram check makes sure no benchmark sentence or item text is in the data.
- Every prompt used to write or judge examples is saved under [`docs/prompts/`](../../docs/prompts/).

## Size and cost

The target is a few thousand examples. Based on Track A's measured cost per call, I estimate $15 to $30 including a pilot. This is an estimate to check in the pilot, not a measured figure.

## Relation to dataset2

dataset2, the worked reasoning data, is built separately. Its templates are written fresh, not derived from Track B, and it has step-by-step solutions whose numeric answers are all computed by code. It also gets a similarity check against Track B. See [../PLAN.md](../PLAN.md).
