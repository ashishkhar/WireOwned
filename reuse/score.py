"""Score seven reuse rules on a trace of commands with a reference answer for each recipient.

    python reuse/score.py reuse/sample.jsonl

One JSON object per line, in time order:
  time              seconds
  site, source      the sensor and the address of the visitor
  session, login    the connection and the account it logged in with
  command, account, folder
  first             the line opens its session
  unchanged         the source has not altered the machine
  storable          the answer may be kept: it changes nothing, names no login-key file and shows no time (optional, true)
  answer            the reference for this visitor, null if there is none
  context_visible   the account or folder appears in the output
  facts             digest of every fact that the answer read from the machine, with its value before the command
"""
import hashlib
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


DAY = 86400


def with_history(rows):
    """Add what each source did before the line, on the machine it had then.

    A visitor's changes last for one day after the latest login. Older commands no longer count, except that a login key
    added late may outlive the files. The mark "day" keeps such a history apart from one without a pause.
    """
    past = {}
    for r in rows:
        p = past.setdefault((r["site"], r["source"]), {"login": 0, "used": 0, "session": None, "seen": set(), "done": ""})
        if r["session"] != p["session"]:
            if r["session"] not in p["seen"]:
                if r["time"] - p["used"] > DAY:
                    p["done"] = ""
                elif r["time"] - p["login"] > DAY:
                    p["done"] = link(p["done"], "day")
                p["login"] = r["time"]
                p["seen"].add(r["session"])
            p["session"] = r["session"]
            p["done"] = link(p["done"], "connection", r["login"])
        yield {**r, "history": p["done"]}
        p["done"], p["used"] = link(p["done"], "command", r["command"]), r["time"]


def link(done, *event):
    """Digest of a history with one more event, so that a long history stays short."""
    return hashlib.md5(json.dumps([done, *event]).encode("utf8")).hexdigest()


def score(rows, name, keep_days=None):
    """Totals of one rule. Each site has its own store. Recipients are addresses, counted once even if they visit two sites."""
    store, count, served, reached = {}, Counter(reused=0, new=0, wrong=0), set(), set()
    for r in with_history(rows):
        if r["answer"] is None:
            continue
        look, put = keys(name, r)
        hit = next((store[r["site"], k] for k in look if (r["site"], k) in store), None)
        if hit and keep_days and r["time"] - hit[2] > keep_days * DAY:
            hit = None
        if hit is None:
            count["new"] += 1
            if put:
                store[r["site"], put] = r["answer"], r["source"], r["time"]
            continue
        count["reused"] += 1
        if hit[1] != r["source"]:
            served.add(r["source"])
        if hit[0] != r["answer"]:
            count["wrong"] += 1
            if hit[1] != r["source"]:
                reached.add(r["source"])
    return dict(count, recipients=len(served), recipients_of_wrong=len(reached))


if __name__ == "__main__":
    trace = [json.loads(line) for line in open(sys.argv[1])]
    for rule in RULES:
        print(f"{rule:20}", score(trace, rule))
