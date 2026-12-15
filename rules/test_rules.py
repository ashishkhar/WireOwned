"""Tests of the rules for stored answers and for proposed state changes."""

from __future__ import annotations

import re

import pytest
from freshness import fresh_response, names_the_moment, volatile_command
from proposals import proposals

THEN, NOW = "2026-07-08T12:00:00+00:00", "2026-07-08T15:30:00+00:00"


@pytest.mark.parametrize("command", [
    "date", "uptime", "ps aux", "cat /proc/uptime", "uuidgen", "echo $RANDOM", "openssl rand -hex 8", "head -c 8 /dev/urandom | xxd",
    "ifconfig", "ip -s link", "tail /var/log/auth.log", "Get-Process", "tasklist", "systeminfo", "free -m; id"])
def test_volatile_commands_are_not_stored(command: str) -> None:
    assert volatile_command(command)


@pytest.mark.parametrize("command", ["id", "cat /etc/passwd", "ls -la /opt", "lscpu", "ip addr", "cat /etc/update-motd.d/00-header", "dir C:\\"])
def test_stable_commands_are_stored(command: str) -> None:
    assert not volatile_command(command)


def test_output_with_the_present_time_is_not_stored() -> None:
    assert names_the_moment("started 12:01:07", THEN)
    assert not names_the_moment("backup window 03:00:00", THEN)


def page(session: str, **options) -> dict:
    stored = {
        "status_code": 200, "headers": {"X-Request-Id": "7f3a9c21d4e8b650"}, "cookies": [],
        "body": "<input name='csrf_token' value='a81f03c97be2'><p>2026-07-08T12:00:00Z</p><p>Installed 2025-01-02 10:00:00</p>"}
    return fresh_response(stored, session_id=session, made_iso=THEN, now_iso=NOW, **options)


def token(answer: dict) -> str:
    return re.search(r"value='(\w+)'", answer["body"])[1]


def test_a_stored_page_gets_the_tokens_and_the_clock_of_its_session() -> None:
    first, again, other = page("a"), page("a"), page("b")
    assert token(first) == token(again) != token(other)
    assert len(token(first)) == 12 and token(first) != "a81f03c97be2"
    assert first["headers"]["X-Request-Id"] != again["headers"]["X-Request-Id"]
    assert "2026-07-08T15:30:00Z" in first["body"] and "2025-01-02 10:00:00" in first["body"]


def test_a_repeated_reply_keeps_its_tokens() -> None:
    assert token(page("a", same_session=True)) == "a81f03c97be2"


def test_an_answer_cannot_propose_connection_state() -> None:
    login = {"action": "set_authenticated", "value": True}
    assert proposals("smtp", [login, {"action": "note_sender", "value": "a@a.example"}]) == [{"action": "note_sender", "value": "a@a.example"}]
    assert proposals("mqtt", [login, {"action": "set_retained"}, "x"]) == [] == proposals("pop3", None)
    assert proposals("mysql", [{"action": "set_session_field", "field": "charset", "value": 63}]) == []
    autocommit = {"action": "set_session_field", "field": "autocommit", "value": False}
    assert proposals("mysql", [autocommit]) == [autocommit]
