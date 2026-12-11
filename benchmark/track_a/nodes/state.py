"""Graph state (DESIGN §5). Values are plain dicts so the SQLite checkpointer can store them."""

from __future__ import annotations

import operator
from typing import Annotated, TypedDict


class ItemState(TypedDict, total=False):
    concept: dict                      # Concept
    passage_id: str
    roles: dict                        # role -> model id
    seed: int
    attempt: int
    started_at: str
    draft: dict | None                 # MCQDraft
    writer_error: str | None
    gen_messages: list                 # the writer's conversation, reasoning_details included
    item: dict | None                  # RenderedItem
    validation: dict | None            # {"errors": [...], "warnings": [...]}
    critiques: Annotated[list, operator.add]   # CritiqueVerdict dicts, all attempts
    revision_request: dict | None      # RevisionRequest for the next attempt
    status: str | None                 # accepted | gave_up
    give_up_reason: str | None
    history: Annotated[list, operator.add]     # AttemptRecord dicts
