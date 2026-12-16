"""Score recorded model answers against the answer contracts.

Usage: python score.py ANSWERS.jsonl [--settings SETTINGS.json]

Each line of ANSWERS.jsonl is one object:

  service   http, ssh, smtp, pop3, mysql, mqtt, smb or rdp
  identity  linux or windows
  session   any session identifier
  command   the client command, statement or packet type
  negotiated  RDP only: the security protocol already selected, if any
  text      the raw answer of the model, or null when the call failed

Four levels are reported, each including the one before it:

  readable  the answer parses as one JSON object
  accepted  the field that the service needs holds a permitted value
  contract  every field that can shape the reply or the session is present with
            its type, and the protocol rules in rules() hold
  complete  the annotations (intent, confidence, notes, download list) are valid
            too. They never reach the client.

Intervals are 95% percentile intervals over 10,000 resamples of whole sessions.
Settings hold the two facts that the rules take from a persona: the server
banner and the kernel release.
"""

from __future__ import annotations

import argparse
import collections
import json
import random
import re
from functools import lru_cache
from pathlib import Path

CONTRACTS = Path(__file__).resolve().parents[1] / "contracts"
LEVELS = ("readable", "accepted", "contract", "complete")
NOTES = {"intent_detected", "confidence", "notes", "sandbox_downloads"}
MQTT_REPLY = {"PINGREQ": "PINGRESP", "CONNECT": "CONNACK", "SUBSCRIBE": "SUBACK", "UNSUBSCRIBE": "UNSUBACK", "PUBREL": "PUBCOMP"}
MQTT_SILENT = {"PUBACK", "PUBREC", "PUBCOMP", "DISCONNECT", "PINGRESP"}
TYPES = {"string": str, "array": list, "object": dict, "boolean": bool, "null": type(None)}


@lru_cache(maxsize=None)
def contract(identity: str, service: str) -> dict:
    return json.loads((CONTRACTS / identity / f"{service}.schema.json").read_text())


def permitted(identity: str, service: str, field: str) -> set[str | int]:
    return set(contract(identity, service)["properties"][field].get("enum", ()))


def parse(text: str | None) -> dict | None:
    """Read an answer as the services do: reasoning and a code fence around the object are ignored."""
    text = (text or "").strip()
    if "</think>" in text:
        text = text.split("</think>", 1)[-1].strip()
    if text.startswith("```"):
        text = text.split("\n", 1)[-1].rsplit("```", 1)[0].strip()
    for part in (text, text[text.find("{"):text.rfind("}") + 1]):
        try:
            value = json.loads(part)
            return value if isinstance(value, dict) else None
        except json.JSONDecodeError:
            pass
    return None


def number(value: object) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def has_type(schema: dict, value: object) -> bool:
    kinds = schema.get("type", "string")
    kinds = kinds if isinstance(kinds, list) else [kinds]
    return any(number(value) if kind in ("integer", "number") else isinstance(value, TYPES[kind]) for kind in kinds)


def usable(service: str, identity: str, answer: dict) -> bool:
    """Does the field that the service needs hold a permitted value?"""
    if service == "http":
        return type(answer.get("status_code")) is int and answer["status_code"] in permitted(identity, service, "status_code")
    if service == "smtp":
        code = answer.get("code")
        codes = permitted(identity, service, "code")
        return type(code) is int and (code in codes if codes else 200 <= code <= 559)
    if service == "ssh":
        return isinstance(answer.get("output"), str)
    field = "packet_type" if service == "mqtt" else "status"
    value = answer.get(field)
    return isinstance(value, str) and value in permitted(identity, service, field)


def rules(service: str, identity: str, answer: dict, row: dict, persona: dict) -> list[str]:
    """Protocol rules that a type cannot express."""
    bad, command = [], str(row.get("command") or "").upper()
    verb = command.split(" ", 1)[0]
    if service == "http":
        headers = {str(k).lower(): str(v) for k, v in answer["headers"].items()} if isinstance(answer.get("headers"), dict) else {}
        body = answer["body"] if isinstance(answer.get("body"), str) else json.dumps(answer.get("body"))
        banner = persona.get("server_banner")
        if banner and headers.get("server", banner) != banner:
            bad.append("other server banner")
        if "content-length" in headers and headers["content-length"].strip() != str(len(body.encode("utf-8", "replace"))):
            bad.append("content length differs from body")
        if "transfer-encoding" in headers:
            bad.append("transfer encoding proposed")
    elif service == "mysql":
        code = answer.get("error_code" if identity == "linux" else "errno")
        rows, columns = answer.get("rows") or [], answer.get("columns") or []
        if (answer["status"] == "ERR") != bool(code):
            bad.append("error code disagrees with status")
        if code == 1045:
            bad.append("login outcome disclosed")
        if answer["status"].startswith("RESULT") and any(not isinstance(r, list) or len(r) != len(columns) for r in rows):
            bad.append("row width differs from columns")
    elif service == "mqtt":
        want, got = MQTT_REPLY.get(command), answer["packet_type"]
        if (want and got not in (want, "NONE")) or (command in MQTT_SILENT and got != "NONE"):
            bad.append("packet type does not answer request")
    elif service == "pop3":
        refusal = r"(?i)already|unsupported|not supported|unrecognized|no username|authenticate first"
        if verb in {"PASS", "APOP", "AUTH"} and answer["status"] == "-ERR" and not re.search(refusal, str(answer.get("text"))):
            bad.append("login outcome disclosed")
    elif service == "smtp":
        if answer["code"] == 535:
            bad.append("login outcome disclosed")
        if answer.get("close") is True and answer["code"] not in (221, 421):
            bad.append("close without 221 or 421")
    elif service == "smb":
        content = answer.get("content") or ""
        if answer.get("entry_type") not in permitted(identity, service, "entry_type"):
            bad.append("unlisted entry type")
        if content and answer.get("size") != len(str(content).encode("utf-8", "replace")):
            bad.append("size differs from content")
        if any(str(x.get("name") if isinstance(x, dict) else x) in {".", ".."} for x in answer.get("entries") or []):
            bad.append("dot entry listed")
    elif service == "rdp":
        protocols = {"hybrid", "ssl", "rdp"} | (set() if row.get("negotiated") else {"none yet"})
        if answer.get("auth_result") not in permitted(identity, service, "auth_result") or (answer.get("selected_protocol") or "none yet") not in protocols:
            bad.append("unlisted classification")
        if command == "NTLM_AUTH" and (answer["status"], answer.get("auth_result")) != ("STATUS_LOGON_FAILURE", "captured"):
            bad.append("login outcome disclosed")
    elif service == "ssh":
        output = answer["output"]
        silent = re.match(r"(?i)^(?:cd|Set-Location|chdir)\b[^;&|\n]*$", str(row.get("command") or "").strip())
        if silent and output.strip() and not re.search(r"(?i)no such file|not a directory|cannot find|permission denied|does not exist", output):
            bad.append("output on silent command")
        release = persona.get("kernel_release")
        if release and set(re.findall(r"\b\d\.\d+\.\d+-\d+-generic", output)) - {release}:
            bad.append("other kernel release")
        if identity == "windows" and re.search(r"(?m)^Linux ", output):
            bad.append("other operating system")
    return bad


def judge(row: dict, settings: dict) -> dict:
    """The four levels for one answer, with the reasons for a rejection."""
    service, identity = row["service"], row["identity"]
    answer, why, notes = parse(row.get("text")), [], []
    if answer is None:
        return dict.fromkeys(LEVELS, False) | {"why": ["not one JSON object"], "notes": []}
    if not usable(service, identity, answer):
        return dict.fromkeys(LEVELS, False) | {"readable": True, "why": ["required field missing or unlisted"], "notes": []}
    for name, schema in contract(identity, service)["properties"].items():
        found = notes if name in NOTES else why
        if name not in answer:
            found.append(f"field missing: {name}")
        elif not has_type(schema, answer[name]) and not (service == "http" and name == "body" and isinstance(answer[name], (dict, list))):
            found.append(f"field type: {name}")
    if "intent_detected" in answer and answer["intent_detected"] not in contract(identity, service)["properties"]["intent_detected"]["enum"]:
        notes.append("unlisted intent label")
    if number(answer.get("confidence")) and not 0 <= answer["confidence"] <= 1:
        notes.append("confidence out of range")
    why += rules(service, identity, answer, row, settings.get(identity, {}))
    return {"readable": True, "accepted": True, "contract": not why, "complete": not why and not notes, "why": why, "notes": notes}


def interval(rows: list[dict], level: str, draws: int = 10000) -> dict:
    sessions = collections.defaultdict(lambda: [0, 0])
    for r in rows:
        cell = sessions[r["identity"], r["service"], r.get("session")]
        cell[0] += r["verdict"][level]
        cell[1] += 1
    values, pick, rates = list(sessions.values()), random.Random(7), []
    for _ in range(draws):
        some = pick.choices(values, k=len(values))
        rates.append(sum(x[0] for x in some) / sum(x[1] for x in some))
    rates.sort()
    passed = sum(r["verdict"][level] for r in rows)
    return {"passed": passed, "n": len(rows), "sessions": len(values), "rate": round(100 * passed / len(rows), 1),
            "ci": [round(100 * rates[int(draws * 0.025) - 1], 1), round(100 * rates[int(draws * 0.975) - 1], 1)]}


def score(rows: list[dict], settings: dict) -> dict:
    rows = [r | {"verdict": judge(r, settings)} for r in rows]
    names = sorted({f"{r['service']}/{r['identity']}" for r in rows})
    return {level: interval(rows, level) for level in LEVELS} | {
        "by_service": {n: interval([r for r in rows if f"{r['service']}/{r['identity']}" == n], "contract") for n in names},
        "rejected": dict(collections.Counter(f"{r['service']}/{r['identity']}: {w}" for r in rows for w in r["verdict"]["why"]).most_common()),
        "annotations": dict(collections.Counter(f"{r['service']}: {w}" for r in rows for w in r["verdict"]["notes"]).most_common())}


if __name__ == "__main__":
    args = argparse.ArgumentParser(description="Score recorded answers against the contracts.")
    args.add_argument("answers", type=Path)
    args.add_argument("--settings", type=Path, default=Path(__file__).with_name("settings.json"))
    args = args.parse_args()
    lines = [json.loads(x) for x in args.answers.read_text().splitlines() if x.strip()]
    print(json.dumps(score(lines, json.loads(args.settings.read_text())), indent=1))
