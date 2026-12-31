"""Pydantic models for the dataset2 v2 step pipeline.

LLM-facing models forbid extra fields and convert to strict OpenRouter JSON schemas through Track
A's `schemas.strict_schema` (so optional fields are nullable, never omitted).
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from .common import ta_schemas

Difficulty = Literal["easy", "medium", "hard"]

ERROR_CODES = (
    "WRONG_METHOD", "WRONG_FORMULA", "WRONG_INPUT", "MISSING_STEP", "SIGN_ERROR",
    "RATIO_AS_PERCENT", "PERCENT_AS_RATIO", "VAT_CASE_ERROR", "CONDITION_ERROR",
    "AMBIGUOUS_METHOD", "LANGUAGE_ERROR", "TERM_WRONG", "UNNATURAL_KK", "BLIND_MISMATCH",
)
WARNING_CODES = ("STEP_WORDING", "SOUNDS_TRANSLATED", "LONG_STEP", "OTHER")
ISSUE_CODES = (*ERROR_CODES, *WARNING_CODES)

ERROR_CODE_SET = frozenset(ERROR_CODES)
WARNING_CODE_SET = frozenset(WARNING_CODES)


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


# ---------------------------------------------------------------- writer output


class StepLine(Strict):
    """One step template. `text` holds Kazakh prose and optionally one [[name|expression]] slot.
    Converted to templates_v2_kk.yaml's str or {when, text} representation in code."""

    text: str = Field(description="Kazakh step sentence(s); at most one [[name|expression]] slot.")
    when: str | None = Field(
        default=None,
        description="Optional condition over variable names, s_<solver step> names and ans; null for always.",
    )


class StepsDraft(Strict):
    template_id: str = Field(description="Template ID as given in the prompt.")
    steps: list[StepLine] = Field(description="Ordered solution steps.")
    rationale: str = Field(description="Short English explanation of the financial method.")
    changes: list[str] = Field(default_factory=list, description="What was fixed on revision attempts.")


# ---------------------------------------------------------------- critic outputs


class Issue(Strict):
    code: Literal[
        "WRONG_METHOD", "WRONG_FORMULA", "WRONG_INPUT", "MISSING_STEP", "SIGN_ERROR",
        "RATIO_AS_PERCENT", "PERCENT_AS_RATIO", "VAT_CASE_ERROR", "CONDITION_ERROR",
        "AMBIGUOUS_METHOD", "LANGUAGE_ERROR", "TERM_WRONG", "UNNATURAL_KK", "BLIND_MISMATCH",
        "STEP_WORDING", "SOUNDS_TRANSLATED", "LONG_STEP", "OTHER",
    ]
    severity: Literal["ERROR", "WARNING"]
    fill: int | None = Field(default=None, description="Fill number of the shown item, or null if all.")
    step_number: int | None = Field(default=None, description="1-based N-қадам number in the shown solution, or null.")
    explanation: str = Field(description="Short, specific explanation in English.")
    suggestion_en: str | None = Field(default=None, description="Optional fix idea in English (not dataset text).")


class BlindItemAnswer(Strict):
    item_number: int = Field(description="1-based number of the item in the prompt.")
    answer: float = Field(description="Final numeric answer in the unit requested by the question (e.g. 14.7 for 14,7%).")
    method_en: str = Field(description="The formula/method used, in at most 25 English words.")


class BlindBatch(Strict):
    answers: list[BlindItemAnswer]


class ReviewScores(Strict):
    method: int = Field(description="1 (wrong) to 3 (correct) financial method.")
    language: int = Field(description="1 (poor) to 3 (natural) Kazakh wording.")
    clarity: int = Field(description="1 (unclear) to 3 (clear) step-by-step logic.")


class ReviewOutput(Strict):
    # Field order matters for strict JSON-schema decoding: non-thinking critics emit an English
    # prose-vs-calc scratchpad FIRST, then scores and issues, and ONLY THEN verdict.
    analysis_en: str = Field(
        description=(
            "Step-by-step check in English BEFORE scoring: for every shown item, go step by step and state "
            "what the Kazakh prose outside <calc> instructs (operation, inputs, sign, unit, ratio vs percent) "
            "versus what the adjacent <calc> expression actually computes, and say MATCH or MISMATCH for each. "
            "Explicitly quote any Kazakh words that state add/subtract/multiply/divide/sign/unit."
        )
    )
    scores: ReviewScores
    issues: list[Issue]
    verdict: Literal["pass", "revise", "template_unusable"]


class CritiqueVerdict(Strict):
    critic: str  # role: critic_a | critic_b
    model_id: str
    attempt: int
    verdict: Literal["pass", "revise", "template_unusable"]
    issues: list[Issue]
    scores: ReviewScores
    blind: list[BlindItemAnswer]
    blind_mismatches: list[int] = Field(default_factory=list, description="item_numbers where blind != Python answer.")


# ---------------------------------------------------------------- graph / driver records


class TemplateTask(Strict):
    template_id: str
    area: str
    difficulty: Difficulty
    unit: str
    round: int
    position: int = 0


class RevisionRequest(Strict):
    attempt: int  # attempt the writer is about to make
    must_fix: list[Issue] = Field(default_factory=list)
    consider: list[Issue] = Field(default_factory=list)
    validation_errors: list[str] = Field(default_factory=list)
    blind_notes: list[str] = Field(default_factory=list)  # short English blind mismatches


class AttemptRecord(Strict):
    template_id: str
    attempt: int
    draft: StepsDraft | None
    validation_errors: list[str] = Field(default_factory=list)
    validation_warnings: list[str] = Field(default_factory=list)
    critiques: list[CritiqueVerdict] = Field(default_factory=list)
    decision: Literal["accept", "retry", "give_up"]
    reason: str | None = None


class Provenance(Strict):
    run_id: str
    template_id: str
    models: dict[str, str]
    prompt_versions: dict[str, str]
    attempts: int
    code_commit: str
    started_at: str
    finished_at: str
    max_jaccard_track_b: float = 0.0
    critic_scores: dict[str, dict] = Field(default_factory=dict)
    mock: bool = False


class AcceptedSteps(Strict):
    id: str  # template_id, key for idempotent writes
    template_id: str
    steps: list  # str or {"when": ..., "text": ...}, exactly templates_v2_kk.yaml format
    solver: str | None = None  # only set when template overrides solver name
    provenance: Provenance
    blind_mismatches: dict[str, list[int]] = Field(default_factory=dict)  # role -> item_numbers flagged for agent review
    left_out_fills: list[int] = Field(default_factory=list)  # verified 10-digit rounding-tie fills (train only)


class GaveUpRecord(Strict):
    id: str  # template_id
    template_id: str
    reason: Literal["max_attempts", "template_unusable", "writer_invalid"]
    attempts: list[AttemptRecord] = Field(default_factory=list)
    last_errors: list[str] = Field(default_factory=list)


def to_yaml_steps(draft_steps: list[StepLine | dict]) -> list:
    """StepLine objects/dicts -> the exact list format templates_v2_kk.yaml uses."""
    out = []
    for s in draft_steps:
        text = (s.text if isinstance(s, StepLine) else s["text"]).strip()
        when = s.when if isinstance(s, StepLine) else s.get("when")
        when = when.strip() if when else None
        out.append({"when": when, "text": text} if when else text)
    return out


def strict_schema(model: type[BaseModel]) -> dict:
    return ta_schemas.strict_schema(model)


def validate_issue_codes():
    codes = set(ISSUE_CODES)
    assert codes == set(Issue.model_fields["code"].annotation.__args__), "Issue Literal and ISSUE_CODES differ"


validate_issue_codes()
