"""The scorer on seven constructed answers, each with one property."""

from __future__ import annotations

import json
from pathlib import Path

from score import LEVELS, judge, score

HERE = Path(__file__).resolve().parent
ROWS = [json.loads(x) for x in (HERE / "sample.jsonl").read_text().splitlines()]
SETTINGS = json.loads((HERE / "settings.json").read_text())


def test_levels_of_the_sample() -> None:
    found = [sum(judge(r, SETTINGS)[level] for level in LEVELS) for r in ROWS]
    # valid, wrong row width, unlisted label, wrong packet type, unlisted status, plain text, failed call
    assert found == [4, 2, 3, 2, 1, 0, 0]
    assert judge(ROWS[1], SETTINGS)["why"] == ["row width differs from columns"]


def test_totals_of_the_sample() -> None:
    out = score(ROWS, SETTINGS)
    assert [out[level]["passed"] for level in LEVELS] == [5, 4, 2, 1]
    assert out["readable"]["n"] == 7 and out["readable"]["sessions"] == 6


def test_reply_code_matches_identity_contract() -> None:
    from score import usable

    for identity in ("linux", "windows"):
        for value in (200, 206, 404):
            assert usable("http", identity, {"status_code": value})
        for value in (100, 304, 418, True, "200", [], None):
            assert not usable("http", identity, {"status_code": value})
        assert usable("smtp", identity, {"code": 250})
        assert not usable("smtp", identity, {"code": 600})
    assert not usable("smtp", "linux", {"code": 299})
    assert usable("smtp", "windows", {"code": 299})
