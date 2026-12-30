import json
from pathlib import Path

from recorder import Recorded
from score import RULES, score

ROWS = [json.loads(x) for x in (Path(__file__).parent / "sample.jsonl").read_text().splitlines()]


def test_rules_differ_as_designed():
    result = {name: score(ROWS, name) for name in RULES}
    assert [result[name]["wrong"] for name in RULES] == [5, 4, 1, 0, 0, 0, 0]
    assert result["recorded facts"]["reused"] > result["unchanged machine"]["reused"]


def test_varying_output_is_counted_apart():
    row = dict(ROWS[0], command="uptime", varying=True)
    rows = [dict(row, source="x", answer="1"), dict(row, source="y", answer="2")]
    assert score(rows, "account and folder")["varying"] == 1
    assert score(rows, "deployed rule")["reused"] == 0


def test_recorder_keeps_the_value_from_before():
    files = Recorded({"/a": "1"})
    assert files.get("/b") is None
    files["/b"] = "new"
    assert files["/b"] == "new"
    assert files.facts() == (("/b", "absent"),)
    files.start()
    assert sorted(files) == ["/a", "/b"]
    assert files.facts()[0][0] == "every entry"
