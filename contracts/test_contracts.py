"""Check the 14 contracts against the harness cases and the sample persona."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
import yaml
from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[1]
FILES = sorted((ROOT / "contracts").glob("*/*.schema.json"))
CASES = json.loads((ROOT / "harness" / "cases.json").read_text())["services"]
PERSONA = yaml.safe_load((ROOT / "persona" / "windows_mysql.sample.yaml").read_text())


def contract(identity: str, service: str) -> dict:
    return json.loads((ROOT / "contracts" / identity / f"{service}.schema.json").read_text())


def check(answer: dict, schema: dict) -> None:
    assert set(answer) <= set(schema["x-requested"])
    Draft202012Validator(schema).validate(answer)


def test_there_are_14_contracts() -> None:
    assert len(FILES) == 14


@pytest.mark.parametrize("path", FILES, ids=lambda p: f"{p.parent.name}-{p.name.split('.')[0]}")
def test_contract_is_valid(path: Path) -> None:
    schema = json.loads(path.read_text())
    Draft202012Validator.check_schema(schema)
    assert schema["x-requested"] == list(schema["properties"])
    assert 5 <= len(schema["properties"]) <= 10


@pytest.mark.parametrize("case", CASES, ids=lambda c: f"{c['identity']}-{c['service']}")
def test_harness_answers_follow_the_contract(case: dict) -> None:
    schema = contract(case["identity"], case["service"])
    for change in ({}, case["control"] or {}):
        check({**case["base"], **change}, schema)


def test_persona_follows_the_contract() -> None:
    schema = contract("windows", "mysql")
    answers = [json.loads(PERSONA["response_structure"]["template"])]
    answers += [example["assistant"] for example in PERSONA["few_shot"]["examples"]]
    for answer in answers:
        assert list(answer) == schema["x-requested"]
        check(answer, schema)
    for change in PERSONA["response_structure"]["state_changes_schema"]["examples"]:
        check({"status": "OK", "state_changes": [json.loads(change)]}, schema)
    assert PERSONA["execution_rules"]["intent_taxonomy"]["allowed_values"] == schema["properties"]["intent_detected"]["enum"]
