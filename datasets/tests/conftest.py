"""Shared fixtures."""

from __future__ import annotations

import importlib

import pytest

import generate

V2 = generate.HERE / "generate_v2.py"


@pytest.fixture(scope="session")
def v2_rows() -> list[dict]:
    """Every row of the dataset2 v2 training data: train and dev, contrast pairs included.

    Expects dataset2/generate_v2.py with generate() -> rows. Each row has the v1 columns plus
    "solver", the solver that computed it. The questions of the held-out types are not training
    data and must come from somewhere else. Skips only while generate_v2.py does not exist."""
    if not V2.exists():
        pytest.skip("dataset2/generate_v2.py does not exist yet: there are no v2 rows to check")
    rows = importlib.import_module("generate_v2").generate()
    assert rows, "generate_v2.generate() returned no rows"
    return rows
