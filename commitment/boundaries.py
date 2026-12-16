"""Check both document policies on the saved completions and a UTF-8 boundary grid."""
from fit import _fit as raw
from fit_utf8 import _fit as fit
from itertools import product
from rescore import load_outputs, cases
import json

def run():
    totals=dict(valid_unchanged=0,cut=0,repeat=0,affected_completions=0)
    for n in range(4):
        for chars in product("aé中🧭",repeat=n):
            s="".join(chars)
            for size in range(97):
                old=raw(s,0,size,size)
                new=fit(s,0,size,size)
                assert len(new)==size and new.decode().encode()==new
                assert b''.join(fit(s,i,1,size) for i in range(size))==new
                assert old.decode(errors="ignore").encode().ljust(size)==new
                totals['valid_unchanged' if old==new else 'cut' if size<len(s.encode()) else 'repeat']+=1
    outputs=load_outputs()
    for c in cases():
        data=outputs[c['id'],'fixed'][0]
        k=c['target']
        totals['affected_completions']+=int(fit(data,0,k,k)!=raw(data,0,k,k))
    return totals

if __name__=='__main__':
    print(json.dumps(run(),indent=2,sort_keys=True))
