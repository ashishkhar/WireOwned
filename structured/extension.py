"""Recompute the extension-aware rule after the frozen five-policy comparison."""
import json,sys
from pathlib import Path
from collections import Counter
from structured import inputs,valid,policies,HERE
from fit_utf8 import _fit
from document_range import _document_range

def score():
    counts={}
    for row in inputs():
        fmt=row['fmt'];n=row['target']
        content=row['text']; path='record.'+fmt
        out=_document_range(path,content,0,65536,n)
        pieces=b''.join(_document_range(path,content,i,32,n) for i in range(0,n,32))
        assert pieces==out
        measures=policies(row)
        measures['structured']=measures['structured_'+fmt]=(out,n)
        measures.pop('whitespace')
        for name,(data,target) in measures.items():
            totals=counts.setdefault(name,Counter())
            totals['n']+=1;totals['matching']+=len(data)==target
            totals['both']+=len(data)==target and valid(fmt,data,row['record'])
    return counts
if __name__=='__main__':
    out=score()
    assert out==json.loads((HERE/'client.json').read_text())
    print(json.dumps(out,indent=2,sort_keys=True))
