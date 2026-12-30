import json
from pathlib import Path

from recorder import Recorded
from score import DAY, RULES, score, with_history

ROWS = [json.loads(x) for x in (Path(__file__).parent / "sample.jsonl").read_text().splitlines()]


def test_rules_differ_as_designed():
    result = {name: score(ROWS, name) for name in RULES}
    assert [result[name]["wrong"] for name in RULES] == [5, 4, 1, 0, 0, 0, 0]
    assert result["recorded facts"]["reused"] > result["unchanged machine"]["reused"]


def test_an_answer_that_may_not_be_kept_is_never_reused():
    rows = [dict(ROWS[0], source=name, storable=False) for name in "xyz"]
    assert score(rows, "deployed rule")["reused"] == 0
    assert score(rows, "account and folder")["reused"] == 2


def visit(time, session, command="id", source="s", site="a", **more):
    return dict(ROWS[0], time=time, session=session, command=command, source=source, site=site, login="admin", **more)


def test_a_history_starts_again_when_nothing_of_the_visitor_is_left():
    before = lambda *rows: [r["history"] for r in with_history(rows)]
    first, second = before(visit(DAY * 9, "1"), visit(DAY * 11, "2"))
    assert first == second
    first, second = before(visit(DAY * 9, "1"), visit(DAY * 9 + 60, "2"))
    assert first != second


def test_a_connection_is_part_of_the_history():
    rows = [visit(DAY * 9, "1"), visit(DAY * 9 + 1, "1", "pwd"), visit(DAY * 9, "1", source="t"), visit(DAY * 9 + 1, "2", "pwd", source="t")]
    marks = [r["history"] for r in with_history(rows)]
    assert marks[0] == marks[2] and marks[1] != marks[3]


def test_an_address_at_two_sites_is_one_recipient():
    rows = [visit(1, "1", site=site, source=source, answer=answer) for site in "ab" for source, answer in (("x", "1"), ("y", "2"))]
    assert score(rows, "command") == dict(reused=2, new=2, wrong=2, recipients=1, recipients_of_wrong=1)


def test_an_old_answer_can_expire():
    rows = [visit(1, "1", source="x"), visit(2 + DAY, "2", source="y")]
    assert score(rows, "command")["reused"] == 1 and score(rows, "command", keep_days=1)["reused"] == 0


def test_recorder_keeps_the_value_from_before():
    files = Recorded({"/a": "1"})
    assert files.get("/b") is None
    files["/b"] = "new"
    assert files["/b"] == "new"
    assert files.facts() == (("/b", "absent"),)
    files.start()
    assert sorted(files) == ["/a", "/b"]
    assert files.facts()[0][0] == "every entry"
