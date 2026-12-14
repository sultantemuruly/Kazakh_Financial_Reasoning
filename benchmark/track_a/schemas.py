"""Pydantic models for Track A (DESIGN.md §5). Every model forbids extra fields.

Item text is Kazakh; internal reasoning fields (rationale, why_wrong, explanation) are English.

Models an LLM fills (MinerOutput, MCQDraft, BlindAnswer, CritiqueOutput) must also work as
*strict* JSON schemas, so they avoid open dicts and tuples: see `strict_schema`. Where DESIGN §5
has `scores: dict[str, int]` and `excerpt_span: tuple[int, int]`, they are the `Scores` and
`ExcerptSpan` models here.
"""

from __future__ import annotations

import copy
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

Topic = Literal[
    "banking", "capital_markets", "monetary_policy", "tax", "pensions", "insurance", "mortgages", "accounting"
]
Subtype = Literal["pick_instrument", "interpret_in_context", "term_implication", "near_synonyms"]
Letter = Literal["A", "B", "C", "D"]
LETTERS: tuple[Letter, ...] = ("A", "B", "C", "D")

ERROR_CODES = (
    "GOLD_NOT_SUPPORTED", "MULTIPLE_CORRECT", "NO_CORRECT", "TERM_MISUSED", "OUTSIDE_KNOWLEDGE", "TERM_WRONG",
    "LANGUAGE_ERROR", "TRIVIA", "ANSWER_LEAK", "TERM_NOT_NEEDED", "DISTRACTOR_IMPLAUSIBLE", "AMBIGUOUS_QUESTION",
    "BLIND_MISMATCH",
)
WARNING_CODES = ("TERM_NOT_PREFERRED", "SOUNDS_TRANSLATED", "TOO_LONG", "OTHER")
IssueCode = Literal[
    "GOLD_NOT_SUPPORTED", "MULTIPLE_CORRECT", "NO_CORRECT", "TERM_MISUSED", "OUTSIDE_KNOWLEDGE", "TERM_WRONG",
    "LANGUAGE_ERROR", "TRIVIA", "ANSWER_LEAK", "TERM_NOT_NEEDED", "DISTRACTOR_IMPLAUSIBLE", "AMBIGUOUS_QUESTION",
    "BLIND_MISMATCH", "TERM_NOT_PREFERRED", "SOUNDS_TRANSLATED", "TOO_LONG", "OTHER",
]


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


# ---------------------------------------------------------------- Stage 1


class ConceptCandidate(Strict):
    term_kk: str
    concept_en: str
    evidence_quote: str = Field(description="Verbatim from the passage, at most 60 words.")
    confusable_terms_kk: list[str] = Field(
        default_factory=list, description="2-4 related Kazakh finance terms a learner could confuse with this one."
    )
    suitable_subtypes: list[Subtype]
    why_testable: str
    is_company_specific: bool


class MinerOutput(Strict):
    candidates: list[ConceptCandidate] = Field(description="0 to 3 candidates.")

    @field_validator("candidates")
    @classmethod
    def _at_most_three(cls, v):
        if len(v) > 3:
            raise ValueError("at most 3 candidates")
        return v


class Concept(Strict):
    concept_id: str
    term_kk: str
    term_stem: str
    concept_en: str
    passage_id: str
    source_id: str
    topic: Topic
    subtype: Subtype
    evidence_quote: str
    confusable_terms_kk: list[str] = Field(default_factory=list)  # from mine_v2 on; empty for older queues
    writer_hint: str = ""  # curator's note on why an earlier run failed (topup-01 on); empty otherwise


# ---------------------------------------------------------------- writer


class Distractor(Strict):
    text_kk: str
    why_wrong: str


class ExcerptSpan(Strict):
    start: int = Field(description="Index of the first sentence, from 0.")
    end: int = Field(description="Index of the last sentence, inclusive.")


class MCQDraft(Strict):
    concept_id: str
    subtype: Subtype
    question_kk: str
    correct_option_kk: str
    distractors: list[Distractor] = Field(description="Exactly 3.")
    key_terms_kk: list[str]
    evidence_quote: str = Field(description="Verbatim from the passage, at most 60 words.")
    excerpt_span: ExcerptSpan | None = Field(description="interpret_in_context only, else null.")
    rationale: str
    changes: list[str] = Field(default_factory=list, description="On a revision: what was fixed, per issue.")

    @field_validator("distractors")
    @classmethod
    def _three(cls, v):
        if len(v) != 3:
            raise ValueError(f"exactly 3 distractors required, got {len(v)}")
        return v


class RenderedItem(Strict):
    question_kk: str
    context_kk: str | None
    options_kk: dict[Letter, str]
    answer: Letter
    distractor_notes: dict[Letter, str]


# ---------------------------------------------------------------- critics


class Issue(Strict):
    code: IssueCode
    severity: Literal["ERROR", "WARNING"]
    location: Literal["question", "context", "A", "B", "C", "D", "item"]
    explanation: str
    suggested_fix: str | None


class BlindAnswer(Strict):
    answer: Literal["A", "B", "C", "D", "none", "multiple"]
    reason: str


class Scores(Strict):
    correctness: int = Field(description="1 to 3")
    single_answer: int = Field(description="1 to 3")
    naturalness: int = Field(description="1 to 3")
    term_dependence: int = Field(description="1 to 3")

    @field_validator("*")
    @classmethod
    def _range(cls, v):
        if not 1 <= v <= 3:
            raise ValueError("scores are 1 to 3")
        return v


class CritiqueOutput(Strict):
    verdict: Literal["pass", "revise", "concept_unusable"]
    term_dependent: bool
    issues: list[Issue]
    scores: Scores


class CritiqueVerdict(CritiqueOutput):
    critic: str  # role: critic_a, critic_b, reference
    model_id: str
    attempt: int
    blind: BlindAnswer


class RevisionRequest(Strict):
    attempt: int  # the attempt the writer is about to make
    must_fix: list[Issue]
    consider: list[Issue]
    blind_answers: list[BlindAnswer]
    validation_errors: list[str] = Field(default_factory=list)  # from `validate` (code checks)


# ---------------------------------------------------------------- saved records


class SourceRef(Strict):
    source_id: str
    passage_id: str
    pages: list[int | None]
    url: str | None
    license: str
    passage_sha256: str
    evidence_quote: str


class Provenance(Strict):
    run_id: str
    concept_id: str
    models: dict[str, str]
    prompt_versions: dict[str, str]
    attempts: int
    code_commit: str
    started_at: str
    finished_at: str


class Review(Strict):
    reviewer: str
    decision: Literal["accept", "edit", "reject"]
    notes: str | None = None


class TrackAItem(Strict):
    id: str
    track: Literal["A"] = "A"
    subtype: Subtype
    topic: Topic
    question_kk: str
    context_kk: str | None
    options_kk: dict[Letter, str]
    answer: Letter
    key_terms_kk: list[str]
    source: SourceRef
    provenance: Provenance
    critic_warnings: list[Issue]
    critic_scores: dict[str, Scores]
    validation_warnings: list[str] = Field(default_factory=list)
    review: Review | None = None
    split: Literal["dev", "test"] | None = None
    version: str | None = None


class AttemptRecord(Strict):
    concept_id: str
    attempt: int
    draft: MCQDraft | None
    validation_errors: list[str]
    validation_warnings: list[str]
    item: RenderedItem | None
    critiques: list[CritiqueVerdict]
    decision: Literal["accept", "retry", "give_up"]
    reason: str | None = None


class GaveUpRecord(Strict):
    concept: Concept
    reason: Literal["max_attempts", "concept_unusable"]
    attempts: list[AttemptRecord]


# ---------------------------------------------------------------- strict JSON schema


def _inline(node, defs):
    if isinstance(node, dict):
        if "$ref" in node:
            name = node["$ref"].split("/")[-1]
            return _inline(copy.deepcopy(defs[name]), defs)
        return {k: _inline(v, defs) for k, v in node.items()}
    if isinstance(node, list):
        return [_inline(v, defs) for v in node]
    return node


_DROP = {"title", "default"}


def _strictify(node):
    if isinstance(node, dict):
        node = {k: _strictify(v) for k, v in node.items() if k not in _DROP}
        if node.get("type") == "object" or "properties" in node:
            props = node.get("properties", {})
            node["type"] = "object"
            node["properties"] = props
            node["required"] = list(props)
            node["additionalProperties"] = False
        return node
    if isinstance(node, list):
        return [_strictify(v) for v in node]
    return node


def strict_schema(model: type[BaseModel]) -> dict:
    """JSON schema for strict structured output: refs inlined, every property required (optional
    ones are nullable instead), additionalProperties false, no titles or defaults."""
    raw = model.model_json_schema()
    defs = raw.pop("$defs", {})
    return _strictify(_inline(raw, defs))


def response_format(model: type[BaseModel], name: str | None = None) -> dict:
    return {
        "type": "json_schema",
        "json_schema": {"name": name or model.__name__, "strict": True, "schema": strict_schema(model)},
    }
