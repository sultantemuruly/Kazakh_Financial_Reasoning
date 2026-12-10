# Track A: MCQ generation pipeline (design)

**Status:** design for review, 2026-12-10 (models and cost revised the same day for a smaller budget). Nothing here is built yet. Decisions still open are in §13.

Track A is about 150 four-option multiple-choice questions (MCQs) in Kazakh. Each one tests a financial term or concept, and each is grounded in a real passage from the extracted Kazakh sources (`benchmark/extract/passages.jsonl`). This document explains how a LangGraph pipeline makes those questions: one agent writes a question, two independent critics from other model families check it against the passage, and a feedback loop lets the writer fix it or give up after three attempts.

Read with: `BENCHMARK_PLAN.md` §6 (in the project folder, not in the repo), [docs/kazakh_style_guide.md](../../docs/kazakh_style_guide.md) (all Kazakh text rules, and the Track A critic block in §8), [extract/README.md](../extract/README.md) (passage fields).

---

## 1. The idea in one page

The pipeline has two stages.

**Stage 1, find concepts (once per run).** Code filters the Kazakh passages down to usable ones. A cheap model reads each one and lists the financial terms or concepts it explains well enough to test ("concept candidates"). Code removes duplicates and picks a balanced queue, for example 300 concepts spread across topics, subtypes and sources. Choosing *what* to ask about before writing anything is what makes balancing and the "give up on a concept" rule simple.

**Stage 2, one small graph per concept.** For each concept in the queue:

1. **Generate.** The generator agent gets the concept and its passage. It can call tools (read neighbouring passages, search other passages, look up the style-guide term, read the aligned English section for reference). It returns an `MCQDraft`: question, the correct option, three distractors, the verbatim quote that proves the answer, and why each distractor is wrong.
2. **Validate (code, no LLM).** Cheap deterministic checks: the quote really is in the passage, four distinct options, no Latin letters inside Kazakh words, the correct option isn't conspicuously the longest, and so on. Code then shuffles the options into A to D with a fixed seed, so the gold letter is balanced and the generator can't bias it.
3. **Critique, twice, in parallel.** Two critics, each from a different model family than the generator and than each other. Each critic first answers the question **blind** (no gold letter shown), then reviews the item with the gold letter and the passage, and returns a `CritiqueVerdict` with a list of typed issues (ERROR or WARNING).
4. **Aggregate (code).** Accept only if both critics pass, both blind answers match the gold letter, and there are no ERROR issues. Otherwise build a `RevisionRequest` from the issues.
5. **Revise or give up.** If fewer than 3 attempts were made, the generator gets its previous draft plus the `RevisionRequest` and tries again (back to step 2). After the third failed attempt, or if both critics say the passage can't support a good question, the concept is saved as `gave_up` with the full history.
6. **Save.** Accepted items go to `candidates.jsonl` with full provenance. Every attempt and every critique is logged.

Afterwards, code deduplicates and balances the accepted items, and a native speaker reviews them (§11). Nothing reaches the frozen benchmark without human review.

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
    SA --> POST["dedup + balance → review sheet<br/>(after the run)"]
```

The same graph in words: `load_concept → generate → validate → (critic_a ∥ critic_b) → aggregate → {save_accepted | generate again | save_gave_up}`.

### Why this shape

- **Fixed graph, one agentic node.** Only the generator decides its own steps (which tools to call). Everything that decides *pass or fail* is either code or a single structured LLM call with fixed inputs. That keeps the run reproducible and the critics independent: a critic never sees the other critic's verdict, the generator's identity, or earlier attempts.
- **Code where code is enough.** Quote checking, option shuffling, script checks, dedup and quotas are code. LLMs are only used for judgement.
- **Structured outputs everywhere.** Every LLM call returns a Pydantic model (§5). The loop routes on fields (`verdict`, `issues[].severity`, `blind_answer`), never on free text.

---

## 2. What a Track A item tests

### 2.1 Subtypes (from the plan, §6.1)

| Subtype id | What the item asks | Does the item include passage text? |
|---|---|---|
| `pick_instrument` | A short situation; which instrument, ratio or account fits | No |
| `interpret_in_context` | A short excerpt; what the term means here | Yes, a short excerpt (≤ 60 words, cited) |
| `term_implication` | If indicator X changes, what follows | No |
| `near_synonyms` | Two often-confused Kazakh terms (кіріс / түсім / пайда …) | No |

**Important: the passage is evidence, not the question.** Except for `interpret_in_context`, the model being evaluated never sees the passage. The passage proves that the gold answer is right and shows how Kazakh professional text actually uses the term. So:

- The item must test the **concept**, not a fact about the company. "What was Halyk's ROE in 2023?" is trivia and is rejected (`TRIVIA`). "If net income stays the same and average equity grows, what happens to ROE?" is a concept item.
- The gold answer must be correct by general financial knowledge **and** consistent with the passage. The passage settles the term's meaning in Kazakh usage.
- `interpret_in_context` excerpts must stay short because most report sources are `quote_with_citation`. The excerpt is cut by code from the passage (never retyped by an LLM), and the item stores the citation.

### 2.2 Term dependence

From the plan: if the key term is replaced by a placeholder, the item should become unanswerable. Each critic judges this (`term_dependent: bool`). An optional cheap probe (§4.6) also tests it mechanically.

### 2.3 Example (illustrative only, not reviewed)

```json
{
  "subtype": "term_implication",
  "question_kk": "Банктің таза пайдасы өзгеріссіз қалып, орташа меншікті капиталы өссе, меншікті капиталдың рентабельділігі (ROE) қалай өзгереді?",
  "options_kk": {"A": "Өседі", "B": "Төмендейді", "C": "Өзгермейді", "D": "Тек активтердің рентабельділігі (ROA) өзгереді"},
  "answer": "B",
  "key_terms_kk": ["меншікті капиталдың рентабельділігі", "орташа меншікті капитал"]
}
```

---

## 3. Stage 1: finding concepts

### 3.1 `filter_passages` (code)

Keeps a passage when all hold:

- `lang == "kk"` and `source_id` is in the Track A source pool (§13, decision 1).
- 80 ≤ words ≤ 450, and at least 70% of letters are Cyrillic (drops chart soup and English sections).
- Not mostly numbers: digit share under 25% (statement tables are Track B material).
- Section title doesn't look like a chart label (short, no verb, mostly digits). This is a heuristic; the extractor README says 10–25% of titles are chart labels.

Output: a list of passage IDs with their topic. Deterministic.

### 3.2 `mine_concepts` (LLM, one call per passage)

A cheap model reads one passage and returns `ConceptCandidates` (§5.2): zero to three concepts the passage explains or uses clearly enough to write a concept question, each with a verbatim evidence quote and the subtypes it would suit. "Zero" is a normal answer: most annual-report passages are narrative with no teachable concept.

Code checks every evidence quote is a substring of the passage and drops candidates that fail.

To save cost, mining runs on a seeded sample of passages per topic rather than all ~3,800 (for example, up to 120 per topic, about 800 calls in total).

### 3.3 `build_concept_queue` (code)

1. **Normalise the term**: lowercase, NFC, strip quotes and abbreviations in parentheses, then a simple Kazakh suffix-stripping stem (a short list of case and possessive endings) so «өтімділігі» and «өтімділік» group together. Group candidates by stem.
2. **One concept, one queue entry.** For each group, keep the candidate with the clearest evidence (longest quote under 60 words, passage with the fewest digits). Ties are broken by passage ID.
3. **Quotas.** Fill a topic × subtype grid in round-robin with a fixed seed. Targets for a 300-concept queue: equal shares across the 8 topics where supply allows (monetary policy and insurance have few passages, so they get what they have and the rest is redistributed); about 25% per subtype; no single source over 20% of the queue (otherwise the Tax Code, a third of all kk passages, dominates).
4. Write `concept_queue.jsonl`. This file is the run's input for Stage 2 and is what makes a run resumable and auditable.

---

## 4. Stage 2: the item graph

### 4.1 State

LangGraph state is a `TypedDict`. One graph run handles one concept, and the LangGraph `thread_id` is the `concept_id`, so a crashed run resumes where it stopped (SQLite checkpointer).

```python
class ItemState(TypedDict):
    # input
    concept: Concept                  # from concept_queue.jsonl
    passage: Passage                  # full kk passage record
    roles: RoleAssignment             # generator, critic_a, critic_b model ids for this concept
    seed: int                         # per-concept seed for option shuffling

    # loop
    attempt: int                      # 1, 2 or 3
    draft: MCQDraft | None            # latest generator output
    item: RenderedItem | None         # draft after validation + shuffle (letters A–D)
    validation: ValidationReport | None
    critiques: Annotated[list[CritiqueVerdict], operator.add]   # all attempts; filter by .attempt
    revision_request: RevisionRequest | None

    # output
    status: Literal["running", "accepted", "gave_up"]
    give_up_reason: str | None
    history: Annotated[list[AttemptRecord], operator.add]       # one per attempt, for the log
```

`critiques` and `history` use an append reducer, because the two critic nodes write in the same step. `aggregate` reads only the critiques whose `attempt` equals the current attempt.

### 4.2 Nodes

| Node | Kind | Reads | Writes | Notes |
|---|---|---|---|---|
| `load_concept` | code | concept | passage, roles, seed, attempt=1 | Looks up the passage; assigns models (§8) |
| `generate` | LLM agent with tools | concept, passage, draft, revision_request | draft | Tool loop capped at 4 tool calls; final answer is `MCQDraft` via structured output |
| `validate` | code | draft, passage, seed | validation, item | Deterministic checks (§4.3), then seeded shuffle into A–D |
| `critic_a`, `critic_b` | 2 LLM calls each | item, passage (+ English reference) | critiques | Call 1 blind solve, call 2 review (§4.4) |
| `aggregate` | code | critiques of this attempt, item | revision_request, status | Decision rule (§4.5) |
| `save_accepted` | code | everything | `candidates.jsonl`, `attempts.jsonl` | Builds `TrackAItem` (§5.7) |
| `save_gave_up` | code | everything | `gave_up.jsonl`, `attempts.jsonl` | Builds `GaveUpRecord` |

### 4.3 `validate`: deterministic checks

Errors (go back to the generator as a `RevisionRequest`, counted as an attempt, critics are not called):

- `evidence_quote` is an exact substring of the passage (after whitespace normalisation).
- Four options, pairwise distinct after normalisation; none empty; none of «Барлығы дұрыс» / «Ешқайсысы дұрыс емес» type ("all/none of the above").
- No Latin letters inside Cyrillic words (style guide §8 regex). Kazakh «і», not Latin `i` (§3.1).
- Question ends with «?» or a style-guide imperative (§3.6).
- The key term appears in the question or in the options (otherwise the item can't be term-dependent).
- The correct option does not repeat a distinctive word from the question that no distractor contains (a common answer leak).
- For `interpret_in_context`: the excerpt is cut by code from the passage, ≤ 60 words.

Warnings (logged for the reviewer, don't block):

- The correct option is the longest by more than 30% (length bias).
- Question over ~35 words (style guide §8).
- Key term not in style guide §2 (fine, but the reviewer should check it).

After checks pass, code shuffles the correct option and the three distractors into A–D with `random.Random(seed + attempt)`. Over the whole run, the gold letters come out balanced; `save_accepted` also checks balance at the end and the post-processing step can re-shuffle to exact balance.

### 4.4 The critics

Each critic is **two** structured calls to the same model:

1. **Blind solve.** Input: the question and options (and the excerpt for `interpret_in_context`), plus the passage. No gold letter, no rationale. Output: `BlindAnswer` (letter, or `none`, or `multiple`, with a one-line reason). This catches items with two defensible answers or none, and is the most reliable signal we have.
2. **Review.** Input: the passage, the aligned English section (reference only, may be absent), the rendered item **with** gold letter and the generator's distractor notes, and the critic's own blind answer. Output: `CritiqueVerdict` with typed issues.

Critics see only the current attempt. They don't see earlier drafts, the other critic, or which model wrote the item. Critics have **no tools**: every critic call gets the same fixed inputs, which keeps verdicts reproducible and cheap.

### 4.5 `aggregate`: decision rule

```
blind_ok   = both critics' blind answers == gold letter
no_errors  = no issue with severity ERROR from either critic
both_pass  = both verdicts == "pass"

if blind_ok and no_errors and both_pass:          → accept
elif both verdicts == "concept_unusable":          → give up (reason: concept_unusable)
elif attempt < 3:                                   → revise
else:                                               → give up (reason: max_attempts)
```

Notes:

- **Disagreement is a revise**, not a vote. With two critics, "majority" would mean one critic can approve alone; requiring both is the conservative choice for a benchmark.
- A blind-answer mismatch alone is enough to revise, even if both reviews pass. It is added to the `RevisionRequest` as a `BLIND_MISMATCH` issue ("critic chose C because …").
- Warnings never block. They are attached to the accepted item for the human reviewer.
- `attempt` counts generator outputs: the first draft is attempt 1, so there are at most two revisions. A draft rejected by `validate` counts as an attempt too.

### 4.6 Optional: masked-term probe

A cheap extra check of term dependence: code replaces every key term in the question and options with «[ТЕРМИН]», and a cheap model answers the masked item 3 times. If it still picks the gold letter 3/3, the item gets a `TERM_NOT_NEEDED` warning. Cost is negligible. I'd run it as a warning (not an error) in the pilot and decide from what it catches.

### 4.7 Routing code (sketch)

```python
g = StateGraph(ItemState)
g.add_node("load_concept", load_concept)
g.add_node("generate", generate)            # subgraph: tool-using agent
g.add_node("validate", validate)
g.add_node("critic_a", make_critic("critic_a"))
g.add_node("critic_b", make_critic("critic_b"))
g.add_node("aggregate", aggregate)
g.add_node("save_accepted", save_accepted)
g.add_node("save_gave_up", save_gave_up)

g.add_edge(START, "load_concept")
g.add_edge("load_concept", "generate")
g.add_edge("generate", "validate")
g.add_conditional_edges("validate", after_validate,
    {"critics": ["critic_a", "critic_b"], "retry": "generate", "give_up": "save_gave_up"})
g.add_edge(["critic_a", "critic_b"], "aggregate")      # waits for both
g.add_conditional_edges("aggregate", after_aggregate,
    {"accept": "save_accepted", "retry": "generate", "give_up": "save_gave_up"})
g.add_edge("save_accepted", END)
g.add_edge("save_gave_up", END)

graph = g.compile(checkpointer=SqliteSaver.from_conn_string("runs/<run_id>/checkpoints.sqlite"))
```

`after_validate` returns `"critics"` (fan-out to both), `"retry"` (attempt < 3) or `"give_up"`; the retry path increments `attempt` and builds the `RevisionRequest` from validation errors. The outer driver is a plain loop over `concept_queue.jsonl` that calls `graph.invoke(...)` per concept, a few concepts in parallel, and stops early once the accepted count reaches the target per quota cell.

---

## 5. Structured outputs (Pydantic)

All models use `extra="forbid"` so providers' strict JSON-schema modes accept them. Field descriptions double as instructions to the model. Internal reasoning fields (`rationale`, `explanation`) are in **English** so both critics and Sultan can audit them; everything that goes into the item is Kazakh (§13, decision 6).

### 5.1 Shared

```python
Topic = Literal["banking", "capital_markets", "monetary_policy", "tax",
                "pensions", "insurance", "mortgages", "accounting"]
Subtype = Literal["pick_instrument", "interpret_in_context", "term_implication", "near_synonyms"]
Letter = Literal["A", "B", "C", "D"]

class Passage(BaseModel):              # loaded from passages.jsonl, never produced by an LLM
    passage_id: str; source_id: str; topic: Topic; license: str
    section_title: str; page_start: int | None; page_end: int | None
    text: str; en_ref: list[str] | None
    sha256: str                        # of text, computed at load time
```

### 5.2 Stage 1

```python
class ConceptCandidate(BaseModel):
    term_kk: str = Field(description="The term exactly as written in the passage, base form if possible")
    concept_en: str = Field(description="Short English gloss, for dedup and the reviewer only")
    evidence_quote: str = Field(description="Verbatim sentence(s) from the passage that use or explain the term, max 60 words")
    suitable_subtypes: list[Subtype]
    why_testable: str = Field(description="One sentence: what a student must understand about this term")
    is_company_specific: bool = Field(description="True if the passage only reports a figure or event, not the concept")

class ConceptCandidates(BaseModel):
    passage_id: str
    candidates: list[ConceptCandidate] = Field(max_length=3)

class Concept(BaseModel):              # built by code from a chosen candidate
    concept_id: str                    # e.g. "C-0042"
    term_kk: str; term_stem: str; concept_en: str
    passage_id: str; topic: Topic; subtype: Subtype
    evidence_quote: str
```

### 5.3 Generator output

```python
class Distractor(BaseModel):
    text_kk: str
    why_wrong: str = Field(description="English: why this option is wrong, and which misconception makes it tempting")

class MCQDraft(BaseModel):
    concept_id: str
    subtype: Subtype
    question_kk: str
    correct_option_kk: str
    distractors: list[Distractor] = Field(min_length=3, max_length=3)
    key_terms_kk: list[str] = Field(min_length=1, description="Terms the item depends on, as written in the item")
    evidence_quote: str = Field(description="Verbatim from the passage; the text that proves the correct option")
    excerpt_span: tuple[int, int] | None = Field(None, description="interpret_in_context only: sentence indices of the passage to show")
    rationale: str = Field(description="English: why the correct option is right, citing the evidence quote")
    changes: list[str] = Field(default_factory=list, description="On a revision: one line per issue code saying what was changed")
```

The generator never assigns letters. `validate` turns a draft into a `RenderedItem`:

```python
class RenderedItem(BaseModel):
    question_kk: str
    context_kk: str | None             # excerpt cut by code, interpret_in_context only
    options_kk: dict[Letter, str]
    answer: Letter
    distractor_notes: dict[Letter, str]
```

### 5.4 Validation

```python
class ValidationReport(BaseModel):
    ok: bool
    errors: list[Issue]
    warnings: list[Issue]
```

### 5.5 Critic outputs

```python
IssueCode = Literal[
    # errors: style guide §8 Track A critic block, plus MCQ-specific
    "GOLD_NOT_SUPPORTED",    # the passage + general finance don't support the gold option
    "MULTIPLE_CORRECT",      # two options can be defended
    "NO_CORRECT",            # no option is correct
    "TERM_MISUSED",          # term used with a different meaning than in the passage (style guide §8, rule 1)
    "OUTSIDE_KNOWLEDGE",     # needs facts beyond the passage and general finance (style guide §8, rule 2)
    "TERM_WRONG",            # term factually wrong for the concept (style guide §8, rule 5)
    "LANGUAGE_ERROR",        # ungrammatical Kazakh, Latin letters in words (style guide §8, rule 4)
    "TRIVIA",                # tests a company-specific fact, not a concept
    "ANSWER_LEAK",           # correct option guessable from wording, length or overlap
    "TERM_NOT_NEEDED",       # answerable without knowing the key term
    "DISTRACTOR_IMPLAUSIBLE",# a distractor is obviously wrong to anyone
    "AMBIGUOUS_QUESTION",
    "BLIND_MISMATCH",        # set by aggregate only
    # warnings: style guide §8, rules 6–8
    "TERM_NOT_PREFERRED", "SOUNDS_TRANSLATED", "TOO_LONG", "OTHER",
]

class Issue(BaseModel):
    code: IssueCode
    severity: Literal["ERROR", "WARNING"]
    location: Literal["question", "context", "A", "B", "C", "D", "item"]
    explanation: str = Field(description="English, specific: what is wrong and why")
    suggested_fix: str | None = Field(None, description="Kazakh wording or concrete change, if obvious")

class BlindAnswer(BaseModel):
    answer: Literal["A", "B", "C", "D", "none", "multiple"]
    reason: str = Field(description="English, one or two sentences")

class CritiqueVerdict(BaseModel):
    critic: Literal["critic_a", "critic_b"]          # filled by code
    model_id: str                                     # filled by code
    attempt: int                                      # filled by code
    blind: BlindAnswer                                # filled by code from call 1
    verdict: Literal["pass", "revise", "concept_unusable"]
    term_dependent: bool
    issues: list[Issue]
    scores: dict[Literal["correctness", "single_answer", "naturalness", "term_dependence"], int] \
        = Field(description="1–3 each, same rubric as the human reviewer")
```

The LLM produces only `verdict`, `term_dependent`, `issues` and `scores` (a smaller `CritiqueOutput` model); code fills the rest. That stops a model from "forgetting" its blind answer or mislabelling itself.

### 5.6 Feedback to the generator

```python
class RevisionRequest(BaseModel):
    attempt: int                     # the attempt that failed
    must_fix: list[Issue]            # all ERRORs, deduplicated across critics and validation
    consider: list[Issue]            # WARNINGs
    blind_answers: list[BlindAnswer] # what the critics chose without seeing the gold
    keep_passage: bool = True        # always: the concept and passage stay fixed
```

Built by code in `aggregate` (or `validate`). Issues from the two critics with the same `code` and `location` are merged, keeping both explanations. Critic identities are dropped.

### 5.7 Saved records

```python
class AttemptRecord(BaseModel):
    attempt: int; draft: MCQDraft; item: RenderedItem | None
    validation: ValidationReport; critiques: list[CritiqueVerdict]
    decision: Literal["accept", "revise", "give_up"]

class TrackAItem(BaseModel):          # one line of candidates.jsonl; matches the plan's item schema
    id: str                           # "A-0001", assigned at save time in order
    track: Literal["A"] = "A"
    subtype: Subtype; topic: Topic
    question_kk: str; context_kk: str | None
    options_kk: dict[Letter, str]; answer: Letter
    key_terms_kk: list[str]
    source: SourceRef                 # source_id, passage_id, page_start/end, url, license,
                                      # passage_sha256, evidence_quote, en_ref
    provenance: Provenance            # run_id, concept_id, generator, critics, attempts,
                                      # prompt versions, model ids, timestamps, code commit
    critic_warnings: list[Issue]
    critic_scores: dict[str, dict[str, int]]
    review: Review | None = None      # filled after native-speaker review (§11)
    split: Literal["dev", "test"] | None = None
    version: str | None = None

class GaveUpRecord(BaseModel):
    concept: Concept; reason: Literal["max_attempts", "concept_unusable"]
    attempts: list[AttemptRecord]
```

---

## 6. The `tools/` folder

Plain Python functions with docstrings and type hints, in `benchmark/track_a/tools/`. The same functions serve code nodes (filtering, validation) and, wrapped as LangChain tools, the generator. No network, no LLM calls, unit-tested.

| Module | Function | Used by | What it does |
|---|---|---|---|
| `passages.py` | `load_passages(lang="kk") -> PassageStore` | code | Reads `extract/passages.jsonl`, adds `sha256`, keeps the Track A source pool |
| | `get_passage(passage_id) -> str` | generator tool | Full passage text with section title and pages |
| | `get_neighbors(passage_id, before=1, after=1) -> str` | generator tool | Adjacent passages in the same section, for context |
| | `search_passages(query, topic=None, k=5) -> list[hit]` | generator tool | BM25 over kk passages in the pool (`rank-bm25`). Lets the generator see how other sources use a term before writing distractors |
| `terms.py` | `lookup_term(term) -> TermEntry \| None` | generator tool, `validate` | Parses style guide §2 tables: Preferred, Acceptable, Avoid, notes |
| | `term_stem(term) -> str` | queue, dedup | Normalisation and suffix stripping (§3.3) |
| `alignment.py` | `get_en_reference(passage_id) -> str \| None` | generator tool, critics | English section text aligned to the passage (`alignment.jsonl`, `en_ref`). Marked "REFERENCE ONLY, do not translate". Only links with confidence ≥ 0.5 |
| `coverage.py` | `list_covered_concepts(topic=None) -> list[str]` | generator tool | Terms already accepted in this run, so the generator avoids near-duplicates and writes distractors that don't collide with other items |
| `checks.py` | `run_checks(draft, passage) -> ValidationReport` | `validate` | §4.3 checks; reuses the regexes from `track_b/checks.py` where possible |
| `shuffle.py` | `render(draft, passage, seed) -> RenderedItem` | `validate` | Seeded option shuffle and excerpt cutting |

Generator tool calls are capped (4 per attempt). Tool results are truncated to ~1,500 tokens each so the context stays small.

---

## 7. Prompts (drafts)

Instructions are in English (models follow them more reliably, and the plan allows it). All Kazakh content (passages, items, style-guide blocks) is passed as-is. The **[prompt]** sections of the style guide are pasted in by code, not retyped, so the prompts and the guide never drift apart. On implementation, each prompt moves to `docs/prompts/track_a/<name>.md` with a version header, as `CLAUDE.md` requires.

### 7.1 Concept miner (`mine_v1`)

```text
You help build a Kazakh-language financial benchmark. You will read one passage from a
Kazakh financial document (annual report, central bank report, tax code, regulator text).

Task: list up to 3 financial terms or concepts that this passage uses or explains clearly
enough that a good multiple-choice question about the CONCEPT could be grounded in it.

Rules:
- Return zero candidates if the passage only reports figures, events, names or dates.
  Zero is a normal answer.
- A good concept is something a finance student must understand (a ratio, instrument,
  account, tax notion, policy mechanism), not a fact about this company.
- term_kk: copy the term exactly as the passage writes it.
- evidence_quote: copy one or two sentences verbatim from the passage (max 60 words).
  Never paraphrase. Never translate.
- Mark is_company_specific=true if the only thing to ask would be a company fact.

Passage ({passage_id}, {source_id}, section «{section_title}»):
<passage>
{text}
</passage>
```

### 7.2 Generator (`gen_v1`, system prompt)

```text
You write one multiple-choice question in Kazakh for a benchmark that tests financial
understanding in Kazakh. Your question will be checked by two independent reviewers who
will first try to answer it without seeing your answer key.

You are given a CONCEPT (a Kazakh financial term), the SUBTYPE of question to write,
and the PASSAGE where the term appears. The passage is your evidence: the correct option
must be supported by it together with standard financial knowledge.

What makes a good item:
1. It tests the concept, not a fact about the company or document. Never ask for a
   figure, date or name from the passage.
2. Exactly one option is correct. Each distractor is wrong for a clear reason that a
   finance expert would agree with, but tempting to someone who confuses the term with
   a related one (use real confusions: revenue vs income vs profit, coupon vs yield,
   liquidity vs solvency, nominal vs effective rate, percent vs percentage point).
3. Knowing the term is necessary. If the key term were replaced by "[TERM]", the item
   should become unanswerable.
4. All options have similar length and grammatical form. The correct option must not be
   the longest, the most hedged, or the only one that repeats words from the question.
5. No "all of the above" / "none of the above" options.
6. Natural, concise Kazakh as a Kazakh-speaking finance lecturer would write it. Write it
   in Kazakh from scratch; never translate from English or Russian. Use the term as the
   passage uses it; within the item, one concept keeps one term.

Subtype instructions:
- pick_instrument: a short realistic situation (1–2 sentences, tenge amounts if any),
  then ask which instrument/ratio/account fits.
- interpret_in_context: choose 1–3 consecutive passage sentences as the excerpt
  (give their indices in excerpt_span; code will cut them). Ask what the term means here.
- term_implication: "if X rises/falls, what happens to Y" with a single direction answer.
- near_synonyms: ask which of two commonly confused terms fits a described quantity.

Tools: you may read neighbouring passages, search other passages for how the term is
used, look up the style-guide entry for a term, read the aligned English section
(REFERENCE ONLY, to check meaning; never copy or translate it), and list concepts
already covered. Use only what you need; at most 4 tool calls.

Output: an MCQDraft. evidence_quote must be copied verbatim from the passage. Give the
correct option and the three distractors separately; do not assign letters. Write
rationale and why_wrong in English.

Kazakh style rules (from the project style guide):
{style_guide_section_2_terms}
{style_guide_section_3_1_script}
{style_guide_section_3_6_question_endings}
{style_guide_section_8_track_a_critic_block}
```

User message, first attempt:

```text
CONCEPT: {term_kk} ({concept_en})
SUBTYPE: {subtype}
TOPIC: {topic}
PASSAGE {passage_id} («{section_title}», pp. {page_start}–{page_end}):
<passage>
{text}
</passage>
Evidence noted when the concept was chosen: «{evidence_quote}»
```

User message, revision (appended to the same conversation, so the generator sees its own draft):

```text
Attempt {attempt} did not pass review. Fix every MUST FIX issue; consider the others.
Return a complete new MCQDraft and list what you changed in `changes`.
If you think no good question can be written from this passage, say so in rationale
and still return your best attempt.

MUST FIX:
{for issue in must_fix: "- [{code}] at {location}: {explanation} Suggested: {suggested_fix}"}

CONSIDER:
{...}

Reviewers answering blind chose: {blind answers with reasons}. Your key was: {gold_text}.
```

### 7.3 Critic, call 1: blind solve (`critic_blind_v1`)

```text
You are taking a multiple-choice test in Kazakh on financial concepts. A source passage is
provided for reference. Choose the single best option.

If two options are equally defensible, answer "multiple". If no option is correct, answer
"none". Do not guess to be helpful: those two answers are useful signals.

<passage>{text}</passage>
{context_kk, if any}
Question: {question_kk}
A) {A}
B) {B}
C) {C}
D) {D}

Return the letter (or none/multiple) and a one or two sentence reason in English.
```

### 7.4 Critic, call 2: review (`critic_review_v1`)

```text
You review one Kazakh multiple-choice item for a financial benchmark before it goes to a
native-speaker reviewer. You are strict: a flawed item in a benchmark is worse than a
missing one. You review independently; nobody else's opinion is shown to you.

You get: the source passage, an English reference section (may be missing; REFERENCE
ONLY), the item with its answer key and the writer's notes on each distractor, and the
answer you gave earlier without seeing the key.

Check, in this order:
1. Correctness: is the keyed option correct, given the passage and standard finance? Is
   every distractor actually wrong? If your blind answer differed from the key, decide who
   is right and explain.
2. Single answer: could an expert defend a second option?
3. Grounding: does the item use the term with the meaning it has in the passage? Does it
   need knowledge beyond the passage and general finance? Is it company trivia?
4. Term dependence: if the key term were replaced by "[TERM]", could the item still be
   answered? Set term_dependent accordingly.
5. Answer leaks: is the key guessable from length, hedging, or word overlap?
6. Distractors: is each one plausible to someone who confuses related concepts?
7. Kazakh: grammar, script (Kazakh letters only), natural wording, terminology.

Label each problem ERROR or WARNING using the rules below, with a specific explanation
and, where obvious, a suggested Kazakh fix. Do not report problems you are not sure of
as ERROR.

verdict:
- pass: no ERROR.
- revise: at least one ERROR that a rewrite could fix.
- concept_unusable: the passage cannot support a good concept question at all (for
  example it only reports figures). Use rarely.

Score 1–3 each: correctness, single_answer, naturalness, term_dependence.

{style_guide_section_8_track_a_critic_block}
{style_guide_section_2_terms}

<passage>{text}</passage>
<english_reference>{en_text or "none"}</english_reference>
Item ({subtype}):
{context_kk}
Question: {question_kk}
A) … B) … C) … D) …
Key: {answer}
Writer's rationale: {rationale}
Writer's distractor notes: {letter: why_wrong}
Your blind answer: {blind.answer}, because {blind.reason}
```

---

## 8. Models

Budget-first setup (revised 2026-12-10): a frontier model only where quality matters most, the generator, because it writes the Kazakh. The critics and the concept step use cheap models from two other families. Prices are per 1M tokens, input / output, from the vendors' pricing pages on 2026-12-10, and they change often: check them again before the full run.

### 8.1 Roles

| Role | Model | Price (in / out) | Why |
|---|---|---|---|
| Generator | **Claude Opus 5.5** (`claude-opus-5-5`), effort `medium` | $4 / $20, cached input $0.20 | Best Kazakh writing and tool use of the options; most of the item's quality comes from here. Cheaper alternative: **GPT-6.2 Sol** (`gpt-6.2-sol`, $2 / $10) or **Claude Sonnet 5.5** (`claude-sonnet-5-5`, $2 / $10), about half the generator cost |
| Critic A | **DeepSeek V4 Pro** (`deepseek-v4-pro`), thinking mode | $0.66 / $1.98 off-peak, $1.32 / $3.96 peak | A real reasoning model at a fraction of flagship prices; a different family from the generator |
| Critic B | **Gemini 3.8 Flash** (`gemini-3.8-flash`) | $0.75 / $3.75 until 31 Dec 2026, then $1.50 / $7.50 | Google's current Flash. Cheaper fallback: **Gemini 3.1 Flash-Lite** (`gemini-3.1-flash-lite`, $0.25 / $1.50) |
| Concept miner | **DeepSeek Flash** (`deepseek-flash`) | $0.15 / $0.60 off-peak | Extraction task: read one passage, list terms with quotes. Code checks every quote |
| Masked-term probe (optional) | DeepSeek Flash, non-thinking | same | Tiny calls |

Rules that still hold: the generator and the two critics come from three different families (Anthropic, DeepSeek, Google), so no model judges its own family's work; the evaluated models (KazLLM, Qwen variants) are never used here.

**DeepSeek off-peak.** DeepSeek charges half price outside 01:00–04:00 and 06:00–10:00 UTC on weekdays. In Almaty time (UTC+5) the peak hours are 06:00–09:00 and 11:00–15:00 on weekdays; evenings, nights and weekends are off-peak. `run.py` can refuse to start during peak hours.

**Structured output.** Claude and Gemini enforce a JSON schema. DeepSeek's JSON mode returns valid JSON but does not enforce our schema, so its replies are validated with Pydantic and retried once on failure (logged).

**Data.** The sources are public reports and laws, so sending passages to any of these APIs is fine for licensing, but note that DeepSeek's API is operated in China and Gemini's free tier may use inputs to improve Google's products. Use paid tiers for the full run.

### 8.2 The risk of cheap critics, and how the pilot measures it

Cheap critics are the main quality risk of this setup. I have no measurements of DeepSeek or Gemini Flash on Kazakh financial text, and smaller or cheaper models usually do worse on lower-resource languages. Two things can go wrong:

- **Missed flaws** (a wrong key, two defensible answers, bad Kazakh slips through). This is the dangerous one.
- **False alarms** (good items sent back for revision). This only costs money and attempts.

Native-speaker review of every item is the safety net for the first problem: a flaw a critic misses still has to get past the reviewer. But a weak critic means more work for the reviewer, so the pilot checks the critics before the full run:

1. **Planted flaws.** Take 10 pilot items the reviewer accepted and make a flawed copy of each: the key swapped to a distractor (code), a distractor rewritten to also be correct, a Kazakh grammar or suffix error, a term used with the wrong meaning (the last three written by Sultan or the reviewer). Run both critics on all 20. Each critic should flag at least 8 of the 10 flawed copies and pass at least 8 of the 10 good ones.
2. **Blind-solve accuracy** on reviewer-accepted items: at least 90% correct. A critic that can't answer good items can't judge them.
3. **Agreement with the native reviewer** on the ~20 pilot items: how often a critic's ERROR matches the reviewer's reject or edit, and how often the reviewer rejects an item both critics passed. Target: the critics' pass/revise call matches the reviewer on at least 75% of items.
4. **Reference check (about $1).** Run one flagship critic (Gemini 3.1 Pro, `gemini-3.1-pro-preview`, $2 / $12) once on the pilot items and compare its verdicts with the cheap critics'.

If a cheap critic misses the targets, upgrade **only that slot**: DeepSeek V4 Pro → GPT-6.2 Sol, or Gemini 3.8 Flash → Gemini 3.1 Pro. Each upgraded critic adds roughly $15–25 to the full run (§10).

### 8.3 Reproducibility

Current reasoning models reject or ignore `temperature` (Claude Opus 5.5 rejects it outright; DeepSeek ignores it in thinking mode), so "temperature 0 for critics" from the plan is not available. Instead: pin exact model IDs in `config.yaml`, log every request and response in `llm_calls.jsonl` keyed by a hash of (model, prompt version, inputs), and replay from that cache on reruns. The cache, not resampling, is what makes a run reproducible.

### 8.4 One generator, so report it

With one generator model, every item has the same writer, so the benchmark may suit that model family's style. This is cheaper and simpler than the plan's three-way rotation, and it's a limitation to state in the paper. A cheap middle ground: alternate the generator between Claude Opus 5.5 and GPT-6.2 Sol by concept (`RoleAssignment`, no graph change). Both differ from the critics' families, and it cuts generator cost by about a quarter.

---

## 9. How it runs (driver and files)

```
benchmark/track_a/
  DESIGN.md                 this file
  config.yaml               models, prompt versions, quotas, seeds, caps
  schemas.py                all Pydantic models (§5)
  tools/                    §6
  nodes/                    load_concept.py, generate.py, validate.py, critic.py, aggregate.py, save.py
  graph.py                  builds the StateGraph (§4.7)
  mine.py                   Stage 1: filter → mine → queue
  run.py                    Stage 2 driver: loops the queue, resumable
  postprocess.py            dedup + balance → review sheet
  tests/                    tools, checks, shuffle, aggregate rule, routing (with fake LLMs)
  candidates.jsonl          accepted items, pre-review            (in git)
  gave_up.jsonl             concepts given up, with reasons        (in git)
  runs/<run_id>/            config snapshot, concept_queue.jsonl, attempts.jsonl,
                            llm_calls.jsonl, checkpoints.sqlite    (gitignored: contains passage text)
```

Commands, from `benchmark/`:

```bash
uv run python track_a/mine.py --run pilot-01 --per-topic 10
uv run python track_a/run.py  --run pilot-01 --limit 20
uv run python track_a/postprocess.py --run pilot-01
```

New dependencies: `langchain-anthropic`, `langchain-deepseek`, `langchain-google-genai` (plus `langchain-openai` if a GPT model is used) (structured output and tool calling for each vendor through one interface), `pydantic`, `rank-bm25`. `langgraph` is already in `pyproject.toml`. API keys come from environment variables, never from files in the repo.

**Provenance in every accepted item:** run id, concept id, passage id and SHA-256 of its text, source id, pages, URL and license from `sources.yaml`, the evidence quote, generator and critic model IDs, prompt versions, attempt count, each critic's scores and warnings, the git commit of the pipeline code, and timestamps. Anyone with the sources can rebuild the passage and check the quote.

**Licensing.** Items are ours and go in git. Passage text does not (CLAUDE.md). The only source text inside an item is the evidence quote (≤ 60 words, kept in `source`, not shown to evaluated models) and, for `interpret_in_context`, a cited excerpt of the same size. Every source used by an accepted item is added to `benchmark/sources/benchmark_blocklist.yaml` by `postprocess.py`.

---

## 10. Cost estimate

Assumptions, to be replaced by pilot measurements: a Kazakh passage of ~300 words is ~1,200 tokens; the generator's system prompt includes only the style-guide entries for the concept's topic; reasoning tokens are billed as output; an average of 1.8 attempts per concept; 300 concepts in the queue (→ ~200 accepted → 150 after review and balancing).

| Call | Input tokens | Output tokens (incl. reasoning) |
|---|---|---|
| Mining, per passage | 2,500 | 800 |
| Generator, per attempt (≤ 4 tool calls) | 12,000, of which ~8,000 cached | 3,000 |
| Each critic, per attempt (blind solve + review) | 11,000 | 3,500 |

Full run (540 attempts):

| Part | Model | Cost |
|---|---|---|
| Concept mining, 800 passages | DeepSeek Flash, off-peak | ~$1 |
| Generator | Claude Opus 5.5 | ~$42 |
| Critic A | DeepSeek V4 Pro, off-peak | ~$8 |
| Critic B | Gemini 3.8 Flash (2026 price) | ~$12 |
| Masked-term probe | DeepSeek Flash | < $1 |
| **Total** | | **~$63** |

Variants:

| Setup | Full run | Pilot (20 concepts) |
|---|---|---|
| Opus 5.5 generator + DeepSeek V4 Pro + Gemini 3.8 Flash (recommended) | ~$63 | ~$5 |
| GPT-6.2 Sol or Sonnet 5.5 generator, same critics | ~$42 | ~$3 |
| Cheapest: GPT-6.2 Sol + DeepSeek V4 Pro + Gemini 3.1 Flash-Lite | ~$34 | ~$3 |
| Previous design (three flagships, rotation) | ~$140 | ~$10 |

The pilot figure includes the ~$1 reference check in §8.2. The generator is now about two thirds of the cost, and almost all of that is output (reasoning plus the item), so the levers that matter are:

- **Prompt caching** (already counted): the system prompt and style-guide block are identical across calls, and each tool-loop turn re-sends the previous turns, so most generator input is read from cache at 5% of the price. Gemini and DeepSeek cache repeated prefixes automatically.
- **DeepSeek off-peak** (already counted): run in the evening or at the weekend, Almaty time. At peak prices critic A costs ~$15.
- **Gemini price rise:** Gemini 3.8 Flash doubles on 1 January 2027 (critic B ~$24). Running before then, or using Flash-Lite, avoids it.
- **Stop early:** the driver stops filling a topic × subtype cell once it has enough accepted items, so a good acceptance rate shortens the run. Each extra 10 percentage points of first-attempt acceptance saves roughly $5.
- **Cap tool calls at 4** and send only the topic's style-guide entries (counted above).
- **Batch APIs** (50% off) are not worth it here: the loop needs each critique before the next step, and the critics now cost ~$20 in total.
- **Fewer attempts.** Dropping the cap from 3 to 2 would save ~10%, but it gives up items that the third attempt would fix. I'd keep 3.

---

## 11. After the run: dedup, balance, human review

### 11.1 Dedup and balance (`postprocess.py`, code)

1. **Concept duplicates**: two accepted items with the same `term_stem` and subtype → keep the one with higher critic scores.
2. **Text near-duplicates**: character 5-gram TF-IDF cosine over question + options; pairs above 0.8 are shown to the reviewer side by side and one is dropped. Deterministic, no embedding model needed.
3. **Balance**: pick the final ~170 (150 + spare for review rejections) to fill the topic × subtype grid, max 20% per source, and balance gold letters exactly (re-shuffle options with a fixed seed if needed; this doesn't change content).
4. **Dev split**: ~10 items, drawn first, used only for prompt building and answer parsing (plan §3).

### 11.2 Native-speaker review

`postprocess.py` writes a review sheet (CSV that opens in Google Sheets or Excel), one row per item:

- item: question, context, options, gold letter
- evidence: source, pages, evidence quote, link to the PDF page
- pipeline signals: critic warnings, critic scores, attempts, masked-term probe result
- reviewer columns (same rubric as the critics, 1–3 each): correctness, single answer, naturalness, term dependence; decision `accept` / `edit` / `reject`; edited question / options; comment

Reviewer 1 does every item. Reviewer 2 does a seeded 20% sample, blind to reviewer 1. `review/import.py` reads the sheets back, applies edits (edited items rerun the deterministic checks only; human edits win over critics), fills `review` in each item, and `review/agreement.py` computes percent agreement and Cohen's κ on accept/reject, plus edit and rejection rates per stage (pipeline vs human) and per generator.

Critic issues that reviewers confirm or overrule are also the data for tuning the critic prompts between the pilot and the full run.

---

## 12. Build order

1. `schemas.py`, `tools/` and their tests (no LLM). Stage 1 code steps.
2. Graph with fake LLMs: tests for routing (accept, revise, give up at 3, concept_unusable, validation failure).
3. Real models, 20-concept pilot (~$5). Measure cost, acceptance rate and attempts; have Sultan or the reviewer look at all 20 items and the gave-ups; run the critic checks in §8.2 and upgrade a critic slot only if it misses the targets.
4. Tune prompts; save the final versions to `docs/prompts/track_a/` with version headers.
5. Full run, postprocess, review sheet.

---

## 13. Open decisions for Sultan

1. **Which sources Track A may use.** Every document used in an item goes on the training blocklist. Track B already blocklisted Halyk, Otbasy, KazTransOil and ENPF, so reusing those costs the training corpus nothing extra. Adding the Tax Code (a third of all Kazakh text) would remove it from training entirely. *Recommendation:* the four already blocklisted + the NBK monetary policy reports + the ARDFM insurance texts + KASE, and keep the Tax Code, KMG, KEGOC and KDIF for training. Tax topics then come from the NBK/ARDFM texts or are dropped from Track A.
2. **Target size.** 150 final items (from ~300 concepts, ~200 accepted). *Recommendation:* yes, matching Track B's 150.
3. **Generator model.** Claude Opus 5.5 (~$63 full run) or GPT-6.2 Sol / Sonnet 5.5 (~$42). *Recommendation:* Opus 5.5, since the generator writes the Kazakh and most of the quality comes from it. Optionally alternate Opus and Sol by concept (style guide §8, rule 4).
4. **Cheap critics.** DeepSeek V4 Pro and Gemini 3.8 Flash, kept only if they pass the pilot checks in §8.2. *Recommendation:* yes, and run the full run before 1 January 2027 (Gemini Flash price rise) in DeepSeek off-peak hours.
5. **Masked-term probe**: warning (recommended) or hard error.
6. **Language of internal fields** (rationale, issue explanations). *Recommendation:* English, so you and the critics can audit them; they are not part of the released items. The alternative is Kazakh throughout.
7. **Does `interpret_in_context` stay?** It is the only subtype that puts source text in the item, which needs short cited excerpts from `quote_with_citation` sources. *Recommendation:* keep it, with code-cut excerpts ≤ 60 words.
8. **Reviewers.** Who reviews, and when. Review is on the critical path (plan §11).
