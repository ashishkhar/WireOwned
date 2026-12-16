"""Reconstruct the complete synthetic HTTP comparison without a model or any network access."""
from pathlib import Path
import json
from collections import Counter
import experiment as exp
import matched

ROOT=Path(__file__).resolve().parent

def load(name):
    rows=list(map(json.loads,(ROOT/name).read_text(encoding="utf-8").splitlines()))
    assert len(rows)==288 and {r["arm"] for r in rows}==set(exp.ARMS)
    return rows

def results():
    wrapped=load("outputs.jsonl")
    prefix=load("matched.jsonl")
    out={"json_wrapper":exp.summarize(wrapped),
         "prefix":matched.summary(prefix),
         "finish":{tag:dict(Counter(row["finish"] for row in rows)) for tag,rows in [('wrapper',wrapped),('prefix',prefix)]}}
    cases={it["id"]:it for it in exp.fixtures()}
    # Pair the two full-message prompts by fixture, preserving all 96 inputs.
    direct={r["id"]:r for r in prefix if r["arm"]=="direct"}
    given={r["id"]:r for r in prefix if r["arm"]=="given_length"}
    paired=Counter()
    for k,x in cases.items():
        paired[tuple(matched.check(x,r['arm'],r['answer'],True)=="pass" for r in (direct[k],given[k]))]+=1
    out["normalized_pairs"]={"both":paired[True,True],"neither":paired[False,False],
                              "direct_only":paired[True,False],"given_only":paired[False,True]}
    return out

if __name__=="__main__":
    data=results()
    expected=ROOT/"results.json"
    if expected.exists() and json.loads(expected.read_text())!=data:
        raise ValueError("The recovered results differ from the recorded summary")
    print(json.dumps(data,indent=2,sort_keys=True))
