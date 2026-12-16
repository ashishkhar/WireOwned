"""Post hoc, resource-agnostic repair baseline for saved synthetic replies.

The transformation sees no expected status or body. This diagnostic is not
an HTTP server, and cannot reliably recognize a body with a header-like prefix.
"""
from collections import Counter
import json
import re
import experiment as exp
import matched
from rescore import load

HEADER = re.compile(r"[!#$%&'*+\-.^_\x60|~0-9A-Za-z]+:[^\r\n]*")

def rebuild(text):
    lines = re.split(r"\r?\n", text)
    split = 1
    while split < len(lines) and HEADER.fullmatch(lines[split]):
        split += 1
    headers = [s for s in lines[1:split] if not s.lower().startswith("content-length:")]
    if split < len(lines) and lines[split] == "":
        split += 1
    body = "\n".join(lines[split:])
    return "\r\n".join([lines[0], *headers, f"Content-Length: {len(body.encode('utf-8'))}", "", body])

def unwrap(text,arm):
    if arm == "fields":
        return text.removeprefix("\x60\x60\x60json\n").removesuffix("\n\x60\x60\x60")
    return text.replace("\\r\\n", "\r\n")

def audit():
    cases = {x['id']: x for x in exp.fixtures()}
    result = {}
    for name,filename in [('prefix','matched.jsonl'), ('wrapper','outputs.jsonl')]:
        rows = load(filename)
        if name=='prefix':
            matched.summary(rows)
        else:
            exp.summarize(rows)
        by_arm = {}
        for arm in exp.ARMS:
            counts = Counter()
            for row in rows:
                if row['arm']!=arm:
                    continue
                x = cases[row['id']]
                text = row['answer']
                if name=='wrapper':
                    text = unwrap(text,arm)
                counts['readable'] += matched.check(x,arm,text)=='pass'
                counts['normalized'] += matched.check(x,arm,text,True)=='pass'
                counts['length'] += matched.check(x,arm,text,True,True)=='pass'
                repaired = text if arm=='fields' else rebuild(text)
                counts['rebuilt'] += matched.check(x,arm,repaired)=='pass'
                counts['cases'] += 1
                if arm!='fields':
                    counts['no_separator'] += not bool(re.search(r'\r?\n\r?\n',text))
            by_arm[arm] = dict(counts)
        result[name]=by_arm
    return result

if __name__=='__main__':
    assert rebuild("HTTP/1.1 200 OK\nContent-Length: 2\nCafé")=="HTTP/1.1 200 OK\r\nContent-Length: 5\r\n\r\nCafé"
    assert rebuild("HTTP/1.1 200 OK\nX: a\n\nBody: b").endswith("\r\n\r\nBody: b")
    print(json.dumps(audit(),indent=2,sort_keys=True))
