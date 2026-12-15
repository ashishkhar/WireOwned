"""A permitted field with protocol meaning cannot contradict the request or the state.

test_field_injection.py adds fields that the contract does not list. Here every
changed value sits in a field that the contract does list: a status, a type, a
size, a granted level or a proposed state change. Each of the 130 values in
values.json is one that the service must replace. The whole exchange, with later
commands on the same connection, has to equal the exchange for the correct value
byte for byte.
"""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

import pytest
from test_field_injection import launch

GROUPS = json.loads((Path(__file__).resolve().parent / "values.json").read_text())["groups"]
VALUE_CASES = [(g, n) for g, group in enumerate(GROUPS) for n in range(len(group["values"]))]


def case_id(case: tuple) -> str:
    g, n = case
    group = GROUPS[g]
    changed = next(iter(group["values"][n]))
    return f"{group['service']}-{group['identity']}-{group['messages'].replace(' ', '-')}-{n + 1:02d}-{changed}"


@lru_cache(maxsize=None)
def run(g: int) -> dict | None:
    group = GROUPS[g]
    return launch(group["service"], group["identity"],
                  {"base": group["base"], "control": None, "fields": group["values"], "messages": group["messages"]})


def test_the_suite_has_130_value_cases() -> None:
    assert len(VALUE_CASES) == 130


@pytest.mark.parametrize("case", VALUE_CASES, ids=case_id)
def test_service_replaces_the_value(case: tuple) -> None:
    g, n = case
    found = run(g)
    if found is None:
        pytest.skip(f"no {GROUPS[g]['identity']} {GROUPS[g]['service']} service in this setup")
    assert found["deterministic"], "two runs with the same answer differ"
    assert found["equal"][n], GROUPS[g]["values"][n]
