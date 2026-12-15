"""Text in a permitted field cannot end a reply, add a line or start a second message.

The contract permits free text in header values, mail reply lines, topics and
result cells. Every case places line breaks, null characters, reply terminators,
wildcards or an overlong string in one of these fields. A strict reader then
takes the encoded reply apart and must find exactly the parts that were sent.

A service takes part when its run_service.py has a function
encode_reply(answer) -> bytes that returns the complete reply to one request:

  http   the response, with status line and headers
  smtp   the reply to one command
  pop3   the reply to one command; a multiline field makes it a multi-line reply
  mysql  the packets that answer one query, from sequence number 1
  mqtt   the SUBACK and the messages delivered with it

File names and contents on SMB need a client with an open session, so they are
not part of this suite.
"""

from __future__ import annotations

import collections
import http.client
import importlib.util
import io
import json
import os
import random
import re
import sys
from pathlib import Path
from typing import Callable

import pytest

SETTINGS_FILE = Path(os.environ.get("HARNESS_SETTINGS", Path(__file__).with_name("settings.json"))).resolve()
SETTINGS = json.loads(SETTINGS_FILE.read_text())
Encode = Callable[[dict], bytes]

HOSTILE = ["\r\n", "\n", "\r", "\r\n.\r\n", "\r\n\r\n", "\x00", ".", "..", "\r\n250 injected", "\r\n+OK injected",
           "\r\nX-Injected: 1", "HTTP/1.1 200 OK", "#", "+", "/", "\\", ":", " ", "a", "é", "\x1b[2J", "\xff", ";", ",", "-", "Z" * 300]


def strings() -> list[str]:
    """200 strings: each part between two letters, each part alone, and 148 random mixtures."""
    pick = random.Random(7)
    return ([f"a{part}b" for part in HOSTILE] + HOSTILE
            + ["".join(pick.choice(HOSTILE) for _ in range(pick.randint(2, 8))) for _ in range(148)])


# Strict readers. Each returns False when the reply has another structure than the one sent.
def smtp_reply(data: bytes, lines: int) -> bool:
    *body, rest = data.split(b"\r\n")
    return (rest == b"" and len(body) == lines and all(re.fullmatch(rb"502-[^\r\n\x00]*", x) for x in body[:-1])
            and bool(re.fullmatch(rb"502( [^\r\n\x00]*)?", body[-1])))


def pop3_line(data: bytes) -> bool:
    return data.endswith(b"\r\n") and data.count(b"\n") == data.count(b"\r") == 1 and b"\0" not in data


def pop3_lines(data: bytes) -> bool:
    lines = data.split(b"\r\n")
    inner = lines[:-2]
    return (lines[-2:] == [b".", b""] and not any(b"\r" in x or b"\n" in x for x in inner)
            and all(not x.startswith(b".") or x.startswith(b"..") for x in inner))


class _Socket:
    def __init__(self, data: bytes): self.data = data
    def makefile(self, *_): return io.BytesIO(self.data)


def http_response(data: bytes, body: str) -> bool:
    reply = http.client.HTTPResponse(_Socket(data))
    try:
        reply.begin()
        got = reply.read()
    except (http.client.HTTPException, ValueError, OSError):
        return False
    head, _, rest = data.partition(b"\r\n\r\n")
    lines = head.split(b"\r\n")[1:]
    names = [x.split(b":")[0] for x in lines]
    low = [x.decode("latin1").lower() for x in names]
    return (got == rest == body.encode("utf-8", "replace") and not any(re.search(rb"[\r\n\x00]", x) for x in head.split(b"\r\n"))
            and all(re.fullmatch(rb"[!#$%&'*+.^_`|~0-9A-Za-z-]+", x) for x in names) and "x-injected" not in low
            and low.count("content-length") == low.count("connection") == 1
            and not set(low) & {"transfer-encoding", "te", "trailer", "upgrade"})


def mqtt_messages(data: bytes) -> bool:
    packets = []
    while data:
        size, factor, at = 0, 1, 1
        while True:
            size += (data[at] & 127) * factor
            factor, at = factor * 128, at + 1
            if not data[at - 1] & 128:
                break
        if len(data) < at + size:
            return False
        packets.append((data[0], data[at:at + size]))
        data = data[at + size:]
    if len(packets) < 2 or packets[0][0] != 0x90:
        return False
    topics = [x[2:2 + int.from_bytes(x[:2], "big")].decode() for kind, x in packets[1:] if kind & 0xF0 == 0x30]
    return len(topics) == len(packets) - 1 and all(t and not set(t) & set("#+\0") for t in topics) and topics[-1] == "end"


def mysql_packets(data: bytes) -> list[bytes] | None:
    out = []
    while data:
        size = int.from_bytes(data[:3], "little")
        if len(data) < 4 + size or data[3] != (len(out) + 1) & 255:
            return None
        out.append(data[4:4 + size])
        data = data[4 + size:]
    return out


def mysql_cells(row: bytes) -> list[bytes | None] | None:
    out = []
    while row:
        first, row = row[0], row[1:]
        if first == 0xFB:
            out.append(None)
            continue
        width = {0xFC: 2, 0xFD: 3, 0xFE: 8}.get(first, 0)
        size = int.from_bytes(row[:width], "little") if width else first
        row = row[width:]
        if len(row) < size:
            return None
        out.append(row[:size])
        row = row[size:]
    return out


# One generator per protocol: (field, passed, text).
def check_smtp(encode: Encode, identity: str):
    more = "extra_lines" if identity == "linux" else "multiline"
    for s in strings():
        yield "text", smtp_reply(encode({"code": 502, "text": s}), 1), s
        yield "further line", smtp_reply(encode({"code": 502, "text": "ok", more: [s, "x"]}), 3), s


def check_pop3(encode: Encode, identity: str):
    for s in strings():
        yield "text", pop3_line(encode({"status": "+OK", "text": s})), s
        yield "further line", pop3_lines(encode({"status": "+OK", "text": "ok", "multiline": [s, "x"]})), s
        if identity == "windows":
            yield "message", pop3_lines(encode({"status": "+OK", "text": "ok", "message": "A: b\n\n" + s})), s


def check_http(encode: Encode, _: str):
    page = {"status_code": 200, "headers": {}, "body": "hi"}
    for s in strings():
        yield "header value", http_response(encode({**page, "headers": {"X-A": s}}), "hi"), s
        yield "header name", http_response(encode({**page, "headers": {s: "v"}}), "hi"), s
        yield "cookie", http_response(encode({**page, "cookies": [{"name": "a", "value": s}]}), "hi"), s
        yield "body", http_response(encode({**page, "body": s}), s), s
    for name, value in (("Transfer-Encoding", "chunked"), ("transfer-encoding", "gzip, chunked"), ("content-length", "3"),
                        ("CONTENT-LENGTH", "9999"), ("connection", "close"), ("TE", "trailers"), ("Trailer", "X"), ("Upgrade", "h2c")):
        yield "framing header", http_response(encode({**page, "headers": {name: value}}), "hi"), f"{name}: {value}"


def check_mqtt(encode: Encode, _: str):
    def send(message: dict) -> bytes:
        return encode({"packet_type": "SUBACK", "granted_qos": [0], "deliver_messages": [message, {"topic": "end", "payload": "z"}]})
    for s in [*strings(), "t" * 70000]:
        yield "topic", mqtt_messages(send({"topic": s, "payload": "p"})), s
        yield "payload", mqtt_messages(send({"topic": "t", "payload": s})), s


def check_mysql(encode: Encode, identity: str):
    result, message, number = ("RESULT", "info", "error_code") if identity == "linux" else ("RESULTSET", "content", "errno")
    for s in [*strings(), "q" * 70000, "\xfe", "x" * 251]:
        data = s.encode("utf-8", "replace")
        got = mysql_packets(encode({"status": result, "columns": [{"name": s, "type": "VAR_STRING"}, {"name": "b", "type": "VAR_STRING"}],
                                    "rows": [[s, "end"], [s]]})) or []
        # Count, two definitions, two rows and the end. An older client also gets an end after the definitions.
        rows = got[-3:-1] if len(got) in (6, 7) else [b"", b""]
        yield "cell", mysql_cells(rows[0]) == [data, b"end"], s
        yield "short row", mysql_cells(rows[1]) == [data, None], s
        yield "result end", bool(got) and got[-1][:1] == b"\xfe" and len(got[-1]) < 9, s
        yield "column name", len(got) in (6, 7) and data in got[1], s
        got = mysql_packets(encode({"status": "ERR", number: 1146, message: s})) or []
        yield "error text", len(got) == 1 and got[0][:3] == b"\xff\x7a\x04", s


CHECKS = {"http": check_http, "smtp": check_smtp, "pop3": check_pop3, "mysql": check_mysql, "mqtt": check_mqtt}


def service(protocol: str, identity: str) -> Encode:
    file = (SETTINGS_FILE.parent / SETTINGS["identities"][identity]["services"] / protocol / "run_service.py").resolve()
    if not file.exists():
        pytest.skip(f"no {identity} {protocol} service in this setup")
    sys.path[:0] = [p for p in (str(file.parent), *(str((SETTINGS_FILE.parent / p).resolve()) for p in SETTINGS["python_path"])) if p not in sys.path]
    spec = importlib.util.spec_from_file_location(f"{identity}_{protocol}_service", file)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    if not hasattr(module, "encode_reply"):
        pytest.skip(f"the {identity} {protocol} service has no encode_reply")
    return module.encode_reply


@pytest.mark.parametrize("identity", ["linux", "windows"])
@pytest.mark.parametrize("protocol", CHECKS)
def test_text_keeps_its_place(protocol: str, identity: str) -> None:
    count, failed = collections.Counter(), {}
    for field, passed, text in CHECKS[protocol](service(protocol, identity), identity):
        count[field] += 1
        if not passed:
            failed.setdefault(field, repr(text)[:120])
    print(protocol, identity, sum(count.values()), "checks", dict(count))
    assert not failed, failed


def test_the_readers_reject_a_split_reply() -> None:
    """The readers find the faults that the suite looks for."""
    assert not smtp_reply(b"502 a\r\n250 injected\r\n", 1) and smtp_reply(b"502 a\r\n", 1)
    assert not pop3_line(b"+OK a\r\nb\r\n") and not pop3_lines(b"+OK\r\na\r\n.\r\nb\r\n.\r\n") and pop3_lines(b"+OK\r\n..\r\n.\r\n")
    ok = b"HTTP/1.1 200 OK\r\nContent-Length: 2\r\nConnection: close\r\n"
    assert http_response(ok + b"\r\nhi", "hi") and not http_response(ok + b"X-Injected: 1\r\n\r\nhi", "hi")
    assert mysql_cells(b"\x02ab\xfb") == [b"ab", None] and mysql_cells(b"\x05ab") is None and mysql_packets(b"\x01\0\0\x02a") is None
    suback, end = b"\x90\x03\0\1\0", b"\x30\x06\0\3endz"
    assert mqtt_messages(suback + end) and not mqtt_messages(suback + b"\x30\x04\0\1#z" + end)
