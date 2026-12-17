"""Rescore the same archived inventory file under different disclosure rules."""
from collections import Counter
from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent/'record_holdout'))
import holdout as h
from repack import repack

LIMITS = (32, 64, 96, 128, 192)
POLICIES = ('recompute','retain','compact','early')

def convert(fmt, text, size):
    """Return a replacement only for a lossless overrun repair."""
    if len(text.encode()) <= size:
        return text, False
    candidate = repack(fmt, text, size)
    if candidate is None:
        return text, False
    return candidate.decode(), True

def cases():
    h.verify()
    for index, row in enumerate(h.inputs()):
        for policy in POLICIES:
            for size in ((len(row['text'].encode()),) if policy=='early' else LIMITS):
                yield index, row, policy, size

def reference(row, policy, size):
    raw = row['text']
    proposed = len(raw.encode())
    opened = proposed if policy=='recompute' else size
    text, changed = convert(row['fmt'],raw,size) if policy=='compact' else (raw,False)
    data = h._document_range('data.'+row['fmt'],text,0,opened,opened)
    return size, opened, data, changed

def measures(row, listed, opened, data, changed):
    valid = h.base.valid(row['fmt'],data,row['record'])
    consistent = listed == opened == len(data)
    return Counter(tests=1, open_read=int(opened==len(data)),consistent=int(consistent),
                   valid=int(valid),joint=int(consistent and valid),repacked=int(changed))

def score():
    results = {k:{} for k in POLICIES}
    for i,row,key,size in cases():
        values=measures(row,*reference(row,key,size))
        for label in ('total',row['fmt'],str(size) if key!='early' else 'derived'):
            results[key].setdefault(label,Counter()).update(values)
    return results

if __name__=='__main__':
    print(json.dumps(score(),sort_keys=True,indent=2))
