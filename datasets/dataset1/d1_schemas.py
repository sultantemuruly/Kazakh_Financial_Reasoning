"""Pydantic models the dataset1 LLM calls fill (miner, writer, critic). Every model forbids extra
fields and works as a strict JSON schema through Track A's `schemas.response_format`."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

FieldName = Literal[
    "banking", "insurance", "capital_markets", "monetary_macro", "public_finance_tax", "pensions_social",
    "accounting_ifrs", "corporate_finance_risk",
]
TaskType = Literal["distinguish", "name_term", "explain_in_context", "passage_question", "define"]
TASK_TYPES: tuple[str, ...] = ("distinguish", "name_term", "explain_in_context", "passage_question", "define")
RejectCode = Literal["NOT_SUPPORTED", "WRONG_ANSWER", "WRONG_TERM", "BROKEN"]


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


# ---------------------------------------------------------------- miner


class MinedTerm(Strict):
    term_kk: str = Field(description="The term in dictionary form, with the passage's words, in Kazakh.")
    field: FieldName


class MinerOutput(Strict):
    terms: list[MinedTerm] = Field(description="0 to 5 terms.")

    @field_validator("terms")
    @classmethod
    def _at_most_five(cls, v):
        if len(v) > 5:
            raise ValueError("at most 5 terms")
        return v


# ---------------------------------------------------------------- writer


class WrittenTask(Strict):
    task_type: TaskType
    term2_kk: str | None = Field(description="distinguish only: the second term. Else null.")
    user: str = Field(description="The user turn in Kazakh. For explain_in_context and passage_question only "
                                  "the question: code puts the excerpt before it.")
    assistant: str = Field(description="The answer in Kazakh: 1 to 4 sentences of prose.")


class WriterOutput(Strict):
    term_kk: str
    tasks: list[WrittenTask]


# ---------------------------------------------------------------- critic


class TaskVerdict(Strict):
    task_index: int = Field(description="The task's number as given, from 1.")
    verdict: Literal["accept", "reject"]
    code: RejectCode | None = Field(description="Required for reject; null for accept.")
    reason: str = Field(description="One short English sentence.")


class CriticOutput(Strict):
    verdicts: list[TaskVerdict]
