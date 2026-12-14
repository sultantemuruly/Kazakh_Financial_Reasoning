"""Load versioned prompts from docs/prompts/track_a/<version>.md and fill their fields.

A prompt file has `## <part>` headings (system, user, ...) each followed by one ```text block.
Fields are `{name}`; only known names are replaced, and a missing value is an error, so a
prompt can't go out half-filled. Values are inserted as-is (Kazakh text is never changed).
"""

from __future__ import annotations

import re
from functools import lru_cache
from pathlib import Path

FIELD = re.compile(r"\{([A-Za-z][A-Za-z0-9_]*)\}")
PART = re.compile(r"^## (\w+)\s*\n+```text\n(.*?)\n```", re.S | re.M)


@lru_cache(maxsize=32)
def load_prompt(prompts_dir: str, version: str) -> dict[str, str]:
    text = (Path(prompts_dir) / f"{version}.md").read_text(encoding="utf-8")
    parts = {m.group(1): m.group(2) for m in PART.finditer(text)}
    if "system" not in parts:
        raise ValueError(f"{version}: no '## system' text block")
    return parts


def fields(template: str) -> set[str]:
    return set(FIELD.findall(template))


def fill(template: str, **values: object) -> str:
    missing = fields(template) - set(values)
    if missing:
        raise KeyError(f"prompt fields without a value: {sorted(missing)}")
    return FIELD.sub(lambda m: str(values[m.group(1)]), template)
