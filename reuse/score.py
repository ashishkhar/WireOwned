"""Score five reuse rules on a trace of commands with a reference answer for each recipient.

    python reuse/score.py reuse/sample.jsonl

One JSON object per line, in time order: site, source, command, account, folder, unchanged (the source has
not altered the machine), answer (any comparable value, null if there is no reference), context_visible
(the account or folder appears in the output) and facts (a digest of every fact that the answer read from the
machine, with the values these facts had before the command).
"""
import json
import sys
from collections import Counter

RULES = {
    "command": lambda r: (r["command"],),
    "output check": lambda r: (r["command"], r["account"], r["folder"]) if r["context_visible"] else (r["command"],),
    "account and folder": lambda r: (r["command"], r["account"], r["folder"]),
    "unchanged machine": lambda r: (r["command"], r["account"], r["folder"]) if r["unchanged"] else None,
    "recorded facts": lambda r: (r["command"], r["account"], r["folder"], r["facts"]),
}


def score(rows, name):
    rule, store, count, reached = RULES[name], {}, Counter(), set()
    for r in rows:
        if r["answer"] is None:
            continue
        if name == "output check":  # a lookup cannot see the output, so both keys are tried
            keys = [(r["command"],), (r["command"], r["account"], r["folder"])]
        else:
            keys = [rule(r)]
        if keys == [None]:
            count["new"] += 1
            continue
        hit = next((store[r["site"], k] for k in keys if (r["site"], k) in store), None)
        if hit is None:
            count["new"] += 1
            store[r["site"], rule(r)] = (r["answer"], r["source"])
            continue
        count["reused"] += 1
        if hit[0] != r["answer"]:
            count["wrong"] += 1
            if hit[1] != r["source"]:
                count["wrong for another source"] += 1
                reached.add(r["source"])
    return dict(count, sources_reached=len(reached))


if __name__ == "__main__":
    trace = [json.loads(line) for line in open(sys.argv[1])]
    for name in RULES:
        print(f"{name:20}", score(trace, name))
