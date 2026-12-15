"""Minimal MySQL service that follows the Linux MySQL contract.

It shows the division of work and lets the harness run without a deployment.
Each statement goes to chat(), which returns the answer object. The encoder
reads only the fields of the contract and computes every protocol field itself.
An answer with an unknown status, or with an error number that a server does not
send, becomes a syntax error.
This is not the deployed service: it has no authentication, limits or catalog.
"""

from __future__ import annotations

import asyncio
import os
import struct

ALLOWED = ("status", "error_code", "columns", "rows", "affected_rows", "info")
PROTOCOL_41, SECURE_CONNECTION, PLUGIN_AUTH = 0x0200, 0x8000, 0x80000
AUTOCOMMIT = 0x0002
SYNTAX_ERROR = "You have an error in your SQL syntax"
EOF = b"\xfe" + struct.pack("<HH", 0, AUTOCOMMIT)


def chat(prompt: str, payload: dict) -> dict:
    raise NotImplementedError("connect a model here")


async def async_response_delay() -> None:
    """Placeholder for a response delay."""


def number(value: int) -> bytes:
    if value < 251:
        return bytes([value])
    for marker, size in ((b"\xfc", 2), (b"\xfd", 3), (b"\xfe", 8)):
        if value < 1 << (8 * size):
            return marker + value.to_bytes(size, "little")
    raise ValueError("number too large")


def text(value: object) -> bytes:
    data = str(value).encode()
    return number(len(data)) + data


def greeting() -> bytes:
    caps, salt = PROTOCOL_41 | SECURE_CONNECTION | PLUGIN_AUTH, bytes(b % 127 + 1 for b in os.urandom(20))
    return (b"\x0a8.0.0-example\0" + struct.pack("<I", 1) + salt[:8] + b"\0" + struct.pack("<HBHH", caps & 0xFFFF, 255, AUTOCOMMIT, caps >> 16)
            + bytes([21]) + bytes(10) + salt[8:] + b"\0" + b"mysql_native_password\0")


def column(name: str, table: str) -> bytes:
    return (text("def") + text("") + text(table) * 2 + text(name) * 2
            + b"\x0c" + struct.pack("<HIBHB", 255, 1024, 0xFD, 0, 0) + bytes(2))


def encode(answer: dict) -> list[bytes]:
    """Turn an answer into payloads. Fields outside the contract are discarded."""
    a = {k: answer[k] for k in ALLOWED if k in answer}
    if a.get("status") not in ("OK", "ERR", "RESULT"):
        a = {"status": "ERR", "info": SYNTAX_ERROR}
    if a["status"] == "ERR":
        code = a.get("error_code")
        if not isinstance(code, int) or not 1000 <= code < 2000:  # 2000 to 2999 belong to the client library
            code = 1064
        return [b"\xff" + struct.pack("<H", code) + b"#HY000" + str(a.get("info", "")).encode()]
    if a["status"] == "OK":
        return [b"\x00" + number(int(a.get("affected_rows") or 0)) + b"\0" + struct.pack("<HH", AUTOCOMMIT, 0)]
    columns, rows = a.get("columns") or [], a.get("rows") or []
    out = [number(len(columns))] + [column(c["name"], c.get("table", "")) for c in columns] + [EOF]
    for row in rows:
        cells = (list(row) + [None] * len(columns))[:len(columns)]  # one cell per column
        out.append(b"".join(b"\xfb" if cell is None else text(cell) for cell in cells))
    return out + [EOF]


def encode_reply(answer: dict) -> bytes:
    """The complete reply to one query, for harness/test_delimiters.py."""
    return b"".join(len(data).to_bytes(3, "little") + bytes([n & 0xFF]) + data for n, data in enumerate(encode(answer), 1))


async def handle_connection(reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
    async def send(first: int, payloads: list[bytes]) -> None:
        for n, data in enumerate(payloads):
            writer.write(len(data).to_bytes(3, "little") + bytes([(first + n) & 0xFF]) + data)
        await writer.drain()

    async def receive() -> tuple[int, bytes]:
        head = await reader.readexactly(4)
        return head[3], await reader.readexactly(int.from_bytes(head[:3], "little"))

    try:
        await send(0, [greeting()])
        seq, _ = await receive()
        await send(seq + 1, encode({"status": "OK"}))
        while True:
            seq, data = await receive()
            if data[:1] == b"\x01":  # COM_QUIT
                break
            if data[:1] == b"\x0e":  # COM_PING
                await send(seq + 1, encode({"status": "OK"}))
                continue
            if data[:1] != b"\x03":  # no other command in this example
                await send(seq + 1, encode({"status": "ERR", "error_code": 1047, "info": "Unknown command"}))
                continue
            request = {"packet": {"command": "COM_QUERY", "sql": data[1:].decode(errors="replace")}}
            answer = chat("", request)
            await async_response_delay()
            await send(seq + 1, encode(answer if isinstance(answer, dict) else {}))
    except asyncio.IncompleteReadError:
        pass
    finally:
        writer.close()
