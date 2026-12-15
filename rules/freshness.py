"""What must differ between requests, sessions or moments.

The response store returns one answer to every client that sends the same key. That is right
for content a real host would repeat. It is wrong for a clock, a counter, a process table or
a value that is random by definition. Two rules follow:

  shell   commands whose output depends on the moment or on chance are never stored, and a
          stored answer for one is never served.
  http    the stored page stays, but its tokens and its clock do not. Tokens are derived from
          the session, so a client sees one value in its own session and no other client sees
          the same one. Times near the moment of generation move with the host clock.
"""

from __future__ import annotations

import hashlib
import hmac
import re
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any, Callable

_KEY = secrets.token_bytes(32)  # one per process; sessions do not outlive the process

_VOLATILE_SHELL = re.compile(
    r"""(?ix)
    (?<![\w.-])(?:date|uptime|w|who|last|lastb|top|htop|atop|ps|pstree|pgrep|pidof|free|vmstat|iostat|mpstat|
      sar|dmesg|journalctl|uuidgen|mktemp|shuf|pwgen|mcookie|hwclock|timedatectl|chronyc|ntpq|netstat|ss|lsof|
      ifconfig|tasklist|systeminfo|quser|qwinsta|get-date|get-random|get-process|get-nettcpconnection|get-uptime|
      get-eventlog|get-winevent|new-guid|wmic|nvidia-smi)(?:\.exe)?(?![\w.-])
    | (?<![\w.-])ip\s+(?:-\w+\s+)*-s(?:tat\w*)?(?![\w-]) | (?:cat|tail|head|less|more|grep|type)\s[^|;&]*/var/log/
    | \$\{?(?:RANDOM|SRANDOM|EPOCHSECONDS|EPOCHREALTIME|SECONDS|BASHPID)\b | \$\$
    | /dev/u?random | /proc/(?:uptime|loadavg|stat|meminfo|interrupts|self|net|sys/kernel/random) | /proc/\d+
    | openssl\s+(?:rand|gen\w+) | ssh-keygen | gpg\s+--gen | (?:%time%|%date%|%random%)
    | \[guid\] | \[datetime\] | lastbootuptime | random\.|urandom|time\.time
    | (?:srand|rand)\(
    """
)


def volatile_command(command: str) -> bool:
    """True when two runs of this command on a real host would not print the same text."""
    return _VOLATILE_SHELL.search(command) is not None


def names_the_moment(output: str, now_iso: str, *, window: int = 3) -> bool:
    """True when the output carries the clock time at which it was produced."""
    now = datetime.fromisoformat(now_iso.replace("Z", "+00:00")).astimezone(timezone.utc)
    marks = {(now + timedelta(minutes=m)).strftime("%H:%M:") for m in range(-window, window + 1)}
    return any(mark in output for mark in marks)


# ---- HTTP -------------------------------------------------------------------------------

_NAME = (r"[\w.-]*(?:csrf|xsrf|nonce|token|authenticity|request[_-]?id|trace[_-]?id|correlation[_-]?id|"
         r"session[_-]?id|sess[_-]?id|sid|viewstate(?!generator)|eventvalidation|requestverification)[\w.-]*")
_PAIRS = (
    re.compile(rf"""(?is)<(?:input|meta)\b[^>]*?\b(?:name|id)\s*=\s*["']{_NAME}["'][^>]*?\b(?:value|content)\s*=\s*["']([^"']+)["']"""),
    re.compile(rf"""(?is)<(?:input|meta)\b[^>]*?\b(?:value|content)\s*=\s*["']([^"']+)["'][^>]*?\b(?:name|id)\s*=\s*["']{_NAME}["']"""),
    re.compile(rf"""(?i)["']?{_NAME}["']?\s*[:=]\s*["']([^"'\s<>]+)["']"""),
    re.compile(rf"""(?i)<{_NAME}>([^<\s]+)</"""),
)
_TOKEN_HEADER = re.compile(r"(?i)csrf|xsrf|nonce|token|request-?id|trace-?id|correlation-?id|session-?id")
_PER_REQUEST = re.compile(r"(?i)request-?id|trace-?id|correlation-?id")
_UUID = re.compile(r"[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}")


def looks_random(value: str) -> bool:
    """A value a person would not have typed: long enough and mixed."""
    if _UUID.fullmatch(value):
        return True
    core = value.rstrip("=")
    if len(core) < 8 or not re.fullmatch(r"[A-Za-z0-9+/_.~-]+", core):
        return False
    return any(c.isdigit() for c in core) and any(c.isalpha() for c in core)


def _same_shape(old: str, seed: str) -> str:
    """A new value with the length, alphabet and punctuation of the old one."""
    digest = hmac.new(_KEY, f"{seed}\0{old}".encode(), hashlib.sha512).digest()
    stream = int.from_bytes(digest * (1 + len(old) // 40), "big")
    if re.fullmatch(r"[0-9a-f-]+", old):
        lower, upper = "0123456789abcdef", ""
    elif re.fullmatch(r"[0-9A-F-]+", old):
        lower, upper = "", "0123456789ABCDEF"
    else:
        lower = upper = ""
    out = []
    for i, c in enumerate(old):
        if lower or upper:
            alphabet = "" if c == "-" else (lower or upper)
        else:
            alphabet = ("0123456789" if c.isdigit() else "abcdefghijklmnopqrstuvwxyz" if c.islower()
                        else "ABCDEFGHIJKLMNOPQRSTUVWXYZ" if c.isupper() else "")
        if not alphabet:
            out.append(c)
            continue
        stream, k = divmod(stream, len(alphabet))
        out.append(alphabet[k])
    if _UUID.fullmatch(old):
        out[14] = old[14]
        out[19] = "89ab"[int(out[19], 16) % 4] if old[19] in "89abAB" else old[19]
    return "".join(out)


_CLOCKS = (
    (re.compile(r"\b\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d+)?(?:Z|\+00:00)?"), None),
    (re.compile(r"\b\d{4}-\d\d-\d\d \d\d:\d\d:\d\d\b"), "%Y-%m-%d %H:%M:%S"),
    (re.compile(r"\b\d{4}-\d\d-\d\d \d\d:\d\d\b(?!:)"), "%Y-%m-%d %H:%M"),
    (re.compile(r"\b(?:Mon|Tue|Wed|Thu|Fri|Sat|Sun), \d\d [A-Z][a-z]{2} \d{4} \d\d:\d\d:\d\d(?= GMT)"),
     "%a, %d %b %Y %H:%M:%S"),
    (re.compile(r"\b(?:Mon|Tue|Wed|Thu|Fri|Sat|Sun) [A-Z][a-z]{2} [ \d]\d \d\d:\d\d:\d\d \d{4}\b"),
     "%a %b %d %H:%M:%S %Y"),
)


def _move_clocks(text: str, made: datetime, now: datetime) -> str:
    shift = now - made
    if abs(shift) < timedelta(seconds=1):
        return text

    def one(fmt: str | None) -> Callable[[re.Match], str]:
        def sub(m: re.Match) -> str:
            raw = m.group(0)
            try:
                if fmt is None:
                    frac = re.search(r"\.(\d+)", raw)
                    when = datetime.fromisoformat(re.sub(r"\.\d+", "", raw).removesuffix("Z").removesuffix("+00:00"))
                else:
                    when = datetime.strptime(raw, fmt)
            except ValueError:
                return raw
            when = when.replace(tzinfo=timezone.utc)
            if abs(when - made) > timedelta(hours=24):
                return raw  # a date in the content, not the time of the reply
            new = when + shift
            if fmt is not None:
                return new.strftime(fmt)
            tail = raw[19 + (len(frac.group(0)) if frac else 0):]
            digits = f".{new.microsecond or int.from_bytes(secrets.token_bytes(3), 'big') % 10**6:06d}"[:1 + len(frac.group(1))] if frac else ""
            return new.strftime("%Y-%m-%dT%H:%M:%S") + digits + tail
        return sub

    for pattern, fmt in _CLOCKS:
        text = pattern.sub(one(fmt), text)
    return text


def fresh_response(
    response: dict[str, Any], *, session_id: str, made_iso: str | None, now_iso: str,
    uptime: Callable[[str], str] | None = None, same_session: bool = False,
) -> dict[str, Any]:
    """The same page with this session's tokens and the present time.

    `same_session` marks a reply this session has had before: its tokens are kept.
    """
    out = dict(response)
    body = str(out.get("body") or "") if not isinstance(out.get("body"), bytes) else ""
    headers = dict(out.get("headers") or {})
    cookies = list(out.get("cookies") or [])
    swap: dict[str, str] = {}

    def token(value: str, seed: str = session_id) -> str:
        if not looks_random(value):
            return value
        return swap.setdefault(value, _same_shape(value, seed))

    for pattern in () if same_session else _PAIRS:
        for m in pattern.finditer(body):
            token(m.group(1))
    for name, value in headers.items():
        if _PER_REQUEST.search(str(name)):
            token(str(value), secrets.token_hex(8))
        elif _TOKEN_HEADER.search(str(name)) and not same_session:
            token(str(value))
    new_cookies = []
    for cookie in cookies:
        if isinstance(cookie, dict):
            value = str(cookie.get("value") or "")
            new_cookies.append(cookie if same_session else {**cookie, "value": token(value)})
        else:
            name, eq, rest = str(cookie).partition("=")
            value, semi, attrs = rest.partition(";")
            new_cookies.append(cookie if same_session else f"{name}{eq}{token(value)}{semi}{attrs}")

    def apply(text: str) -> str:
        for old in sorted(swap, key=len, reverse=True):
            text = text.replace(old, swap[old])
        return text

    made = now = None
    if made_iso:
        try:
            made = datetime.fromisoformat(made_iso.replace("Z", "+00:00")).astimezone(timezone.utc)
            now = datetime.fromisoformat(now_iso.replace("Z", "+00:00")).astimezone(timezone.utc)
        except ValueError:
            made = None
    body = apply(body)
    if made is not None:
        if uptime is not None:
            body = body.replace(uptime(made_iso), uptime(now_iso))
        body = _move_clocks(body, made, now)
    out["body"] = body
    out["headers"] = {k: apply(str(v)) for k, v in headers.items()}
    out["cookies"] = new_cookies
    return out
