from __future__ import annotations

import operator
from typing import Annotated, TypedDict


class TemplateState(TypedDict, total=False):
    task: dict                       # TemplateTask
    template_id: str
    roles: dict                      # writer / critic_a / critic_b model IDs
    seed: int
    attempt: int
    started_at: str
    draft: dict | None               # StepsDraft
    writer_error: str | None
    gen_messages: list               # writer conversation for revision continuity
    steps_yaml: list | None          # templates_v2_kk.yaml steps representation
    validation: dict | None          # errors, warnings, max_jaccard, n_rows
    left_out_fills: list[int]        # verified rounding-tie fills excluded on this template
    review_rows: list[dict]          # compact rendered items shown to critics
    critiques: Annotated[list, operator.add]
    revision_request: dict | None
    status: str | None               # accepted | gave_up
    give_up_reason: str | None
    history: Annotated[list, operator.add]
