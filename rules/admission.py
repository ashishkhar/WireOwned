"""Which answers the response store may keep.

A stored answer is served to strangers, so it may depend on nothing but its
store key. A visitor controls the headers, the body, the cookies, the session
history and, on some protocols, entries of the shared state. A model request
that carries any of them can be steered, and the answer would then reach every
later visitor of the key.

Services therefore ask the model with the key alone when the answer is meant
for the store. When the visitor's own context matters, the answer is written
for that visitor and is not kept.
"""

from __future__ import annotations

import hashlib
import json
import re
from typing import Any

# Headers that browsers, scanners and proxies send as a matter of course. A page
# that is shared by path and query cannot depend on them.
_USUAL = frozenset({
    "host", "user-agent", "accept", "accept-encoding", "accept-language", "accept-charset",
    "connection", "keep-alive", "cache-control", "pragma", "upgrade-insecure-requests", "dnt", "te",
    "referer", "origin", "from", "via", "priority", "x-requested-with", "x-real-ip", "content-length",
    "if-modified-since", "if-none-match", "range",
})
_USUAL_PREFIX = ("sec-", "x-forwarded-")
# A value that asks an interpreter to act: shell functions, lookups, templates, command substitution.
_ACTIVE = re.compile(r"\(\)\s*\{|\$\{|\$\(|\{\{|<%|`|\bjndi\b|%24%7b", re.I)
_ACCOUNT = re.compile(r"[A-Za-z_][A-Za-z0-9_.@\\$-]{0,31}")


def plain_get(method: str, headers: dict[str, Any], body: bytes, *, logged_in: bool) -> bool:
    """True when nothing but the path and the query can matter to the page."""
    if method != "GET" or body or logged_in:
        return False
    for name, value in (headers or {}).items():
        low = str(name).lower()
        if low == "cookie":
            if _ACTIVE.search(str(value)):
                return False
            continue
        if low not in _USUAL and not low.startswith(_USUAL_PREFIX):
            return False
        if _ACTIVE.search(str(value)):
            return False
    return True


def plain_command(username: str, history: list[Any], client: str, output: str) -> bool:
    """True when shell output follows from the command, the account and the directory.

    The first command of a session has no history and an unchanged state. The
    account name reaches the model too, so it must look like one, and an output
    that names the visitor's address belongs to that visitor.
    """
    return not history and _ACCOUNT.fullmatch(username or "") is not None and (not client or client not in output)


def repeat_key(method: str, headers: dict[str, Any], body: bytes, *, logged_in: bool) -> str:
    """Digest of a request with a body or a method other than GET, to recognise an exact repeat by one client.

    A scanner may send one request thousands of times. A server gives each copy the
    same page, so the first answer is repeated within that client's own session. Host
    stays out because the same request arrives on both web ports. GET needs no digest.
    """
    if method == "GET":
        return ""
    sent = sorted((str(k).lower(), str(v)) for k, v in (headers or {}).items() if str(k).lower() != "host")
    return hashlib.sha256(json.dumps([sent, bool(logged_in)]).encode() + b"\0" + (body or b"")).hexdigest()
