# Track A: MCQ generation pipeline (design)

**Status:** design, 2026-12-10. Nothing is built yet. Models and budget are decided (§6); open decisions are in §10.

Track A is ~135–150 four-option multiple-choice questions in Kazakh. Each tests a financial term or concept and is grounded in a real Kazakh passage (`benchmark/extract/passages.jsonl`). One agent writes each question. Two critics from other model families check it against the passage. The writer revises, or gives up after 3 attempts. A native speaker then reviews every accepted item.

Rules for all Kazakh text: [docs/kazakh_style_guide.md](../../docs/kazakh_style_guide.md) (Track A critic block in §8). Model evidence: [MODEL_RESEARCH.md](../../docs/archive/MODEL_RESEARCH.md). Prompt drafts: [docs/prompts/track_a/drafts_v0.md](../../docs/prompts/track_a/drafts_v0.md).

## 1. The graph

```mermaid
flowchart TD
    subgraph S1["Stage 1: find concepts (once per run)"]
        P[("passages.jsonl<br/>kk only")] --> F["filter_passages<br/>(code)"]
        F --> M["mine_concepts<br/>(cheap LLM, one call per passage)"]
        M --> Q["build_concept_queue<br/>(code: dedup + quotas)"]
    end
    subgraph S2["Stage 2: item graph (one run per concept)"]
        L["load_concept"] --> G["generate<br/>(tool-using agent)"]
        G --> V["validate + shuffle<br/>(code)"]
        V -- "checks fail" --> D{"attempt < 3?"}
        V -- "checks pass" --> CA["critic_a<br/>blind solve → review"]
        V -- "checks pass" --> CB["critic_b<br/>blind solve → review"]
        CA --> AG["aggregate<br/>(code)"]
        CB --> AG
        AG -- "accept" --> SA[("save: accepted")]
        AG -- "revise" --> D
        AG -- "concept unusable" --> SG[("save: gave_up")]
        D -- "yes: RevisionRequest" --> G
        D -- "no" --> SG
    end
    Q --> L
    SA --> POST["dedup + balance → review sheet"]
```

Concepts are chosen **before** any question is written. That makes balancing a quota problem and makes "give up on a concept" a clear rule. Only the generator chooses its own steps. Every pass/fail decision is made by code or by a single structured LLM call with fixed inputs, so runs are reproducible and the critics stay independent: a critic never sees the other critic, earlier attempts, or which model wrote the item.

**The passage is evidence, not the question.** The evaluated model sees only the question and options (plus a short cited excerpt for `interpret_in_context`). Items must test the concept, never a company fact ("Halyk's 2023 ROE" is rejected as `TRIVIA`). Every item must also be term-dependent: replacing the key term with «[ТЕРМИН]» should make it unanswerable. When an issue is an ERROR or a WARNING is defined once, in the Track A critic block of `docs/kazakh_style_guide.md` §8.

| Subtype (~25% each) | Asks | Passage text in item? |
|---|---|---|
| `pick_instrument` | short situation → which instrument, ratio or account fits | no |
| `interpret_in_context` | what the term means in this excerpt | yes, ≤ 60 words, cut by code, cited |
| `term_implication` | if X rises or falls, what happens to Y | no |
| `near_synonyms` | which of two often-confused terms fits | no |

## 2. Nodes

**Stage 1**

- `filter_passages` (code): kk only, source in the Track A pool (§10.1), 80–450 words, ≥ 70% Cyrillic letters, < 25% digits, section title not a chart label.
- `mine_concepts` (LLM): returns up to 3 `ConceptCandidate`s per passage. Zero is a normal answer. Code drops any candidate whose quote isn't in the passage. It runs on a seeded sample of passages (~120 per topic).
- `build_concept_queue` (code): stem terms (lowercase, NFC, strip common Kazakh case and possessive suffixes) and keep one candidate per stem. Fill topics round-robin with a fixed seed toward the target subtype mix in `config.yaml` `subtype_weights` (near_synonyms 50%, pick_instrument 30%, interpret_in_context 20%, term_implication dropped after pilot-03), with no source above 20% (otherwise the Tax Code dominates). Writes `concept_queue.jsonl`.

**Stage 2** (one graph run per concept; LangGraph `thread_id` = `concept_id`, SQLite checkpointer, so a crashed run resumes)

| Node | Kind | Does |
|---|---|---|
| `load_concept` | code | loads the passage, assigns models, per-concept seed, `attempt = 1` |
| `generate` | LLM agent, ≤ 4 tool calls | returns `MCQDraft`; on a revision it also gets its previous draft and the `RevisionRequest` |
| `validate` | code | the checks below, then a seeded shuffle of the correct option and 3 distractors into A–D, so gold letters are balanced and the writer can't bias them |
| `critic_a`, `critic_b` | 2 LLM calls each, in parallel | call 1: blind solve (no key shown) → `BlindAnswer`. Call 2: review with the key, the writer's notes and the critic's own blind answer → `CritiqueOutput`. No tools |
| `aggregate` | code | routing rule (§4) |
| `save_accepted` / `save_gave_up` | code | writes `TrackAItem` or `GaveUpRecord`, plus every attempt to `attempts.jsonl` |

`validate` errors (they count as an attempt and go back to the writer):
- the evidence quote is not an exact substring of the passage
- options not distinct, or an "all/none of the above" option
- Latin letters inside Kazakh words (style guide §8 regex)
- a bad question ending (§3.6)
- the key term appears in neither the question nor the options
- the correct option alone repeats a distinctive word from the question
- an excerpt over 60 words

Warnings (passed to the reviewer):
- the correct option is more than 30% longer than the others
- the question is over ~35 words
- the term is not in style guide §2

Optional **masked-term probe**: code masks the key terms, and a cheap model answers 3 times. Getting it right 3/3 adds a `TERM_NOT_NEEDED` warning.

## 3. Tools (`benchmark/track_a/tools/`)

Plain, tested Python functions with no network or LLM calls. Code nodes use them directly, and the generator calls them as LangChain tools. Tool results are truncated to ~1,500 tokens.

| Module | Functions | Used by |
|---|---|---|
| `passages.py` | `load_passages`, `get_passage(id)`, `get_neighbors(id, before, after)`, `search_passages(query, topic, k)` (BM25) | code, generator |
| `terms.py` | `lookup_term(term)` (parses style guide §2), `term_stem(term)` | generator, validate, queue |
| `alignment.py` | `get_en_reference(id)`: aligned English section, confidence ≥ 0.5, marked REFERENCE ONLY | generator, critics |
| `coverage.py` | `list_covered_concepts(topic)` | generator |
| `checks.py`, `shuffle.py` | `run_checks(draft, passage)`, `render(draft, passage, seed)` | validate |

## 4. Routing

```
validate fails:      attempt < 3 → generate (RevisionRequest from validation errors), else give up
after both critics:
  accept   if both blind answers == key AND no ERROR from either AND both verdicts == pass
  give up  if both verdicts == concept_unusable
  revise   if attempt < 3          (any disagreement counts as revise, not a vote)
  give up  otherwise               (reason: max_attempts)
```

Warnings never block; they travel with the item to the reviewer. `aggregate` merges issues with the same code and location from both critics and drops critic identities. A blind-answer mismatch alone triggers a revision (`BLIND_MISMATCH`).

```python
g.add_conditional_edges("validate", after_validate,
    {"critics": ["critic_a", "critic_b"], "retry": "generate", "give_up": "save_gave_up"})
g.add_edge(["critic_a", "critic_b"], "aggregate")          # waits for both
g.add_conditional_edges("aggregate", after_aggregate,
    {"accept": "save_accepted", "retry": "generate", "give_up": "save_gave_up"})
```

## 5. Schemas (Pydantic, `extra="forbid"`)

Item text is Kazakh. Internal reasoning fields (`rationale`, `why_wrong`, `explanation`) are English so they can be audited.

```python
Topic   = Literal["banking", "capital_markets", "monetary_policy", "tax", "pensions", "insurance", "mortgages", "accounting"]
Subtype = Literal["pick_instrument", "interpret_in_context", "term_implication", "near_synonyms"]
Letter  = Literal["A", "B", "C", "D"]

class ConceptCandidate(BaseModel):     # mine_concepts output, up to 3 per passage
    term_kk: str; concept_en: str
    evidence_quote: str                # verbatim, ≤ 60 words
    suitable_subtypes: list[Subtype]; why_testable: str; is_company_specific: bool

class Concept(BaseModel):              # built by code
    concept_id: str; term_kk: str; term_stem: str; concept_en: str
    passage_id: str; topic: Topic; subtype: Subtype; evidence_quote: str

class Distractor(BaseModel):
    text_kk: str; why_wrong: str

class MCQDraft(BaseModel):             # generator output; no letters
    concept_id: str; subtype: Subtype
    question_kk: str; correct_option_kk: str
    distractors: list[Distractor]      # exactly 3
    key_terms_kk: list[str]
    evidence_quote: str                # verbatim from the passage
    excerpt_span: tuple[int, int] | None   # sentence indices, interpret_in_context only
    rationale: str
    changes: list[str] = []            # on revision: what was fixed, per issue

class RenderedItem(BaseModel):         # validate output
    question_kk: str; context_kk: str | None
    options_kk: dict[Letter, str]; answer: Letter; distractor_notes: dict[Letter, str]

class Issue(BaseModel):
    code: IssueCode    # ERROR codes: GOLD_NOT_SUPPORTED, MULTIPLE_CORRECT, NO_CORRECT, TERM_MISUSED,
                       # OUTSIDE_KNOWLEDGE, TERM_WRONG, LANGUAGE_ERROR, TRIVIA, ANSWER_LEAK, TERM_NOT_NEEDED,
                       # DISTRACTOR_IMPLAUSIBLE, AMBIGUOUS_QUESTION, BLIND_MISMATCH (set by aggregate)
                       # WARNING codes: TERM_NOT_PREFERRED, SOUNDS_TRANSLATED, TOO_LONG, OTHER
    severity: Literal["ERROR", "WARNING"]
    location: Literal["question", "context", "A", "B", "C", "D", "item"]
    explanation: str; suggested_fix: str | None

class BlindAnswer(BaseModel):          # critic call 1
    answer: Literal["A", "B", "C", "D", "none", "multiple"]; reason: str

class CritiqueOutput(BaseModel):       # critic call 2 (the LLM fills only this)
    verdict: Literal["pass", "revise", "concept_unusable"]
    term_dependent: bool; issues: list[Issue]
    scores: dict[str, int]             # correctness, single_answer, naturalness, term_dependence: 1–3

class CritiqueVerdict(CritiqueOutput): # code adds who, when and the blind answer
    critic: str; model_id: str; attempt: int; blind: BlindAnswer

class RevisionRequest(BaseModel):      # built by code
    attempt: int; must_fix: list[Issue]; consider: list[Issue]; blind_answers: list[BlindAnswer]

class TrackAItem(BaseModel):           # candidates.jsonl; matches the plan's item schema
    id: str; track: Literal["A"]; subtype: Subtype; topic: Topic
    question_kk: str; context_kk: str | None; options_kk: dict[Letter, str]; answer: Letter
    key_terms_kk: list[str]
    source: SourceRef                  # source_id, passage_id, pages, url, license, passage_sha256, evidence_quote
    provenance: Provenance             # run_id, concept_id, model ids, prompt versions, attempts, code commit, timestamps
    critic_warnings: list[Issue]; critic_scores: dict[str, dict[str, int]]
    review: Review | None; split: Literal["dev", "test"] | None; version: str | None

class GaveUpRecord(BaseModel):
    concept: Concept; reason: Literal["max_attempts", "concept_unusable"]; attempts: list[AttemptRecord]
```

**State** (`TypedDict`): `concept`, `passage`, `roles`, `seed`, `attempt`, `draft`, `item`, `validation`, `critiques` (append reducer; `aggregate` reads only the current attempt), `revision_request`, `status`, `give_up_reason`, `history` (append reducer).

## 6. Models and cost (decided 2026-12-10)

Budget: **about $31 for 300 concepts**, approved by Sultan on 2026-12-12 (the original cap was $20), all through **OpenRouter** (one key, `langchain-openai` client). Why these models: [MODEL_RESEARCH.md](../../docs/archive/MODEL_RESEARCH.md).

| Role | Model (OpenRouter ID) | $ per 1M in / out |
|---|---|---|
| Generator | Gemini 3.1 Pro, **Flex** tier (`google/gemini-3.1-pro-preview`, `service_tier: "flex"`), thinking `medium` | 1 / 6 |
| Critic A | Claude Haiku 5.5 (`anthropic/claude-haiku-5.5`), thinking capped at 4,000 tokens. Changed 2026-12-12 after the pilot: DeepSeek V4.1 Flash (pinned to DeepInfra) passed 30 of 32 reviews while the reference critic passed 3 of 16 items | 0.10 / 0.50 |
| Critic B | GPT-6.1 Terra (`openai/gpt-6.1-terra`), reasoning `medium`. Changed 2026-12-12: pilot-01 to pilot-03 used GPT-6 Luna (0.10 / 0.50), which was too lenient | 1 / 5 |
| Concept miner, masked-term probe | DeepSeek V4.1 Flash, same host | 0.14 / 0.42 |
| Pilot reference critic | Claude Sonnet 5.5 (`anthropic/claude-sonnet-5.5`) | 2 / 10 |

- The writer and the critics come from three different families. Critic A and the reference critic are both Anthropic models, so the reference critic is less independent of critic A than it was in `pilot-01`; read their agreement with that in mind. The evaluated models (KazLLM, Sherkala, AlemLLM, Qwen variants) are never used to build the benchmark.
- **Every prompt's instructions are in English**; all Kazakh content stays in Kazakh. The generator also gets 2–3 Kazakh example questions and the style guide's preferred terms for the topic.
- Structured output: `response_format: json_schema` with `provider.require_parameters: true`. Every reply is validated with Pydantic and retried once on failure.
- Flex failures are retried on Flex and never fall back to the standard tier (2× price). If Flex is unusable, the fallback writer is Gemini 4 Hydrogen on Flex.
- Reproducibility: these models reject or ignore `temperature`, so pin model IDs and hosts, log every call in `llm_calls.jsonl` keyed by a hash of (model, prompt version, inputs), and replay from that cache.
- Limitation to report: with one writer family, items may suit Google's style.

**Cost** (measured in `pilot-03`, 2026-12-12, with Terra priced from the same token counts):
- 1.9 attempts per concept; per attempt the writer makes ~1.6 calls (18k tokens in, 7.4k cached, 4.8k out) and each critic 2 calls (8k in, 5.4k cached, 1.9k out). These are the `estimate` values in `config.yaml`.
- Per concept: writer ~$0.076, Haiku ~$0.002, Terra ~$0.024, so ~$0.10.

| | 300 concepts |
|---|---|
| Generation and critics (`run.py --dry-run` estimate) | ~$30.7 |
| Mining | ~$0.3 |
| **Paid by card, with OpenRouter's 5.5% fee** | **~$32.6** |

The writer's reasoning tokens are still the main risk. The concept count is set from credits: `floor((credits left − $1.50) / measured cost per concept)`, at most 300. `max_spend_usd` in `config.yaml` (now $3 for pilots) stops the run cleanly between concepts, so raise it for the full run. If money runs short, in this order: thinking `low` on first attempts, call critic B only when A passes, fewer concepts.

## 7. Pilot checks (20 concepts, before the full run)

Cheap critics are the main quality risk: no current model has a published Kazakh score, and small tiers did worse in Kazakh in earlier generations. Native review catches what the critics miss, but the critics must still earn their place:

1. **Planted flaws.** Take 10 reviewer-accepted items and make a flawed copy of each: key swapped (by code), a second correct option, a Kazakh grammar or suffix error, a misused term. Each critic should flag ≥ 8/10 flawed copies and pass ≥ 8/10 good ones.
2. **Blind-solve accuracy** on reviewer-accepted items ≥ 90%.
3. **Agreement with the native reviewer** on pass/revise ≥ 75% of pilot items.
4. **Reference check:** Claude Sonnet 5.5 reviews the same 20 items once (~$1).
5. **Writer check:** the reviewer reads all 20 items. Measure real tokens, cost per concept, acceptance rate and attempts.

If a critic fails, upgrade only that slot: Luna → Claude Haiku 5.5 (same price), or DeepSeek V4.1 Flash → V4 Pro. Pay for it by cutting concepts, never by exceeding $20.

## 8. Files and provenance

```
benchmark/track_a/
  config.yaml  schemas.py  graph.py  mine.py  run.py  postprocess.py
  tools/  nodes/  tests/            # tests: tools, checks, shuffle, routing with fake LLMs
  candidates.jsonl  gave_up.jsonl   # in git
  runs/<run_id>/                    # gitignored (contains passage text): config snapshot,
                                    # concept_queue, attempts, llm_calls, checkpoints.sqlite
```

Run from `benchmark/`: `uv run python track_a/mine.py --run pilot-01`, `run.py --run pilot-01 --limit 20`, `postprocess.py --run pilot-01`. The API key comes from `OPENROUTER_API_KEY`.

Every accepted item records its passage id and SHA-256, source, pages, URL, license, evidence quote, model IDs, prompt versions, attempts and code commit. The only source text in an item is the ≤ 60-word evidence quote (kept in `source`, not shown to evaluated models) and the cited excerpt for `interpret_in_context`. `postprocess.py` adds every source used to `benchmark/sources/benchmark_blocklist.yaml`.

## 9. After the run

- **Dedup:** same `term_stem` and subtype → keep the higher-scored item. Character 5-gram TF-IDF cosine > 0.8 → reviewer picks one.
- **Balance:** fill the topic × subtype grid, max 20% per source, exact gold-letter balance (seeded re-shuffle), ~10 dev items drawn first.
- **Native review:** a CSV sheet with the item, evidence, critic warnings and scores. Reviewer columns use the critics' 1–3 rubric plus accept / edit / reject. Reviewer 1 does every item; reviewer 2 does a seeded 20% sample, blind. Edits rerun the code checks only, and human edits win. Report agreement, Cohen's κ, and rejection rates per stage.

Build order: schemas and tools with tests → graph with fake LLMs → 20-concept pilot → tune prompts into `docs/prompts/track_a/` → full run → review.

## 10. Open decisions

1. **Source pool.** Every source used goes on the training blocklist. *Recommendation:* the four Track B already blocklisted (Halyk, Otbasy, KazTransOil, ENPF), plus NBK monetary policy reports, ARDFM insurance texts and KASE. Keep the Tax Code, KMG, KEGOC and KDIF for training.
2. **Target size:** ~135 final items from 270 concepts, or 150 if the pilot's cost allows.
3. **Masked-term probe:** warning (recommended) or hard error.
4. **Keep `interpret_in_context`** with code-cut excerpts ≤ 60 words (recommended).
5. **Reviewers:** who reviews, and when. Review is on the critical path.
