"""Post hoc stress test with common byte limits independent of record size."""
from collections import Counter
import json
import replicate as r

def score():
    result = {}
    h = r.doc
    for model, source in [('qwen',h.OUTPUTS),('smol',r.HERE/'files.jsonl')]:
        with r.patch.object(h, 'OUTPUTS', source):
            records = list(h.inputs())
        result[model] = {}
        for limit in (32,64,96,128,192):
            c = Counter()
            for row in records:
                fmt,truth = row['fmt'], row['record']
                out = h.policies(row,limit)
                candidates = {key:out[key][0] for key in ('fit','structured')}
                candidates['repack'] = r.repack.repack(fmt,row['text'],limit)
                data = h.base.canonical(fmt,truth)
                candidates['scripted'] = data.ljust(limit,b'\n') if len(data)<=limit else None
                c['tests'] += 1
                for key,data in candidates.items():
                    c[key] += int(data is not None and len(data)==limit and h.base.valid(fmt,data,truth))
            result[model][str(limit)] = dict(c)
    return result

if __name__=='__main__':
    print(json.dumps(score(),sort_keys=True,indent=2))
