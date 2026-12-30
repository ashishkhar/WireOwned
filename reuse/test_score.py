import json
from pathlib import Path

from score import score

ROWS = [json.loads(x) for x in (Path(__file__).parent / "sample.jsonl").read_text().splitlines()]


def test_rules_differ_as_designed():
    wrong = [score(ROWS, n).get("wrong", 0) for n in ("command", "output check", "account and folder", "unchanged machine", "recorded facts")]
    assert wrong == [5, 4, 1, 0, 0]
    assert score(ROWS, "recorded facts")["reused"] > score(ROWS, "unchanged machine")["reused"]
