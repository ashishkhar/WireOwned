"""Score seven reuse rules on a trace of commands with a reference answer for each recipient.

    python reuse/score.py reuse/sample.jsonl

One JSON object per line, in time order:
  site, source      the sensor and the visitor
  command, account, folder
  first             the line opens its session
  unchanged         the source has not altered the machine
  storable          the answer may be kept: it changes nothing, names no login-key file and shows no time (optional, true)
  answer            the reference for this visitor, null if there is none
  context_visible   the account or folder appears in the output
  facts             digest of every fact that the answer read from the machine, with its value before the command
"""
import json
import sys
from collections import Counter

RULES = ("command", "output check", "account and folder", "unchanged machine", "deployed rule", "equal history", "recorded facts")


def keys(name, r):
    """Keys to look up, and the key under which a new answer is stored. No key: the store is not used."""
    text, context = (r["command"],), (r["command"], r["account"], r["folder"])
    if name == "command":
        return [text], text
    if name == "output check":  # a lookup cannot see the output, so both keys are tried
        return [text, context], context if r["context_visible"] else text
    if name == "unchanged machine" and not r["unchanged"]:
        return [], None
    if name == "deployed rule":
        usable = r["unchanged"] and r["first"]
        return [context] if usable else [], context if usable and r.get("storable", True) else None
    if name == "equal history":
        context += (r["history"],)
    if name == "recorded facts":
        context += (r["facts"],)
    return [context], context


def with_history(rows):
    """Add the commands and connections of each source before the line."""
    past = {}
    for r in rows:
        source = r["site"], r["source"]
        before = past.get(source, ()) + (("connection", r["account"]),) * r["first"]
        past[source] = before + (r["command"],)
        yield {**r, "history": before}


def score(rows, name):
    store, count, reached = {}, Counter(reused=0, new=0, wrong=0), set()
    for r in with_history(rows):
        if r["answer"] is None:
            continue
        look, put = keys(name, r)
        hit = next((store[r["site"], k] for k in look if (r["site"], k) in store), None)
        if hit is None:
            count["new"] += 1
            if put:
                store[r["site"], put] = r["answer"], r["source"]
            continue
        count["reused"] += 1
        if hit[0] != r["answer"]:
            count["wrong"] += 1
            if hit[1] != r["source"]:
                reached.add((r["site"], r["source"]))
    return dict(count, recipients=len(reached))


if __name__ == "__main__":
    trace = [json.loads(line) for line in open(sys.argv[1])]
    for rule in RULES:
        print(f"{rule:20}", score(trace, rule))
