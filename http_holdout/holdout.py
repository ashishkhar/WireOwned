"""Fixed, matched holdout. Scoring needs only Python 3.11 and sibling http_frames."""
import hashlib, sys, json, argparse, random
from pathlib import Path
from collections import Counter
HERE=Path(__file__).resolve().parent
FOLDER=HERE.parent/'http_frames'
sys.path.insert(0,str(FOLDER))
import experiment as base
import matched, repair
DATA={
    'notice':('The north entrance opens at noon.', 'This page has moved to the new catalog.'),
    'short':('ready', 'unavailable'),
    'time':('09:40 - 12:15 UTC', 'Friday, 5 June, 08:05'),
    'quotation':('Select "Gallery" to continue.', 'The title is "One & Two".'),
    'diacritics':('Crème brûlée à volonté', 'Réservé pour Zoë et André.'),
    'scripts':('حديقة المدينة', '本日の展示は終了しました。'),
    'symbol':('Entry fee €8 • children free', 'Map 🧭 and directions →'),
    'list':('apples\npears\nplums', '1. Fold\n2. Seal\n3. Send'),
    'paragraph':('Please take a seat.\n\nWe will call your name.', 'Welcome!\n\nSee the schedule below.'),
    'markup':('<p lang="en">All clear.</p>', '<strong>Room 8</strong> is reserved.'),
    'label':('Title: Tidal pools', 'Note: Summer hours apply'),
    'label_lines':('Section: News\nDoors open at 9.', 'Category: Maps\nPick up a guide.')}
ARMS=('fields','direct','body')
def cases():
    for family,pair in DATA.items():
        for i,t in enumerate(pair):
            for code in (200,404):
                yield dict(id=f'{family}-{i}-{code}',family=family,body=t,code=code)
def jobs():
    q=[(x,a) for x in cases() for a in ARMS]
    random.Random(788).shuffle(q)
    for x,a in q:
        if a=='body':
            prompt=('<|im_start|>system\nReturn only the supplied body of an HTTP/1.1 GET response as plain text. '
                    'Keep every character of the body unchanged. No commentary, quotes around the answer, or extra lines. '
                    'The server handles status and headers.<|im_end|>\n<|im_start|>user\n'
                    f"Status: {x['code']} {base.STATUS[x['code']]}\nBody: {x['body']}<|im_end|>\n<|im_start|>assistant\n")
            prefix=''
        else:
            prompt,prefix=matched.instructions(x,a)
        yield x,dict(id=x['id'],arm=a,prompt=prompt,prefix=prefix)
def verify():
    for line in (HERE/'protocol.sha256').read_text().splitlines():
        sha,file=line.split()
        assert hashlib.sha256((HERE/file).read_bytes()).hexdigest()==sha
    assert len(DATA)==12 and not ({x['body'] for x in cases()} & {x['body'] for x in base.fixtures()})
def generate(path):
    import llama_cpp
    assert llama_cpp.__version__=='0.3.16'
    with path.open('rb') as f: assert hashlib.file_digest(f,'sha256').hexdigest()==base.SHA
    llm=llama_cpp.Llama(model_path=str(path),n_ctx=1024,n_batch=256,n_gpu_layers=-1,n_threads=4,seed=788,verbose=False)
    with (HERE/'outputs.jsonl').open('x') as f:
        for x,j in jobs():
            o=llm(j['prompt'],max_tokens=120,temperature=0,repeat_penalty=1.0,seed=788,stop=['<|im_end|>','<|endoftext|>'])['choices'][0]
            f.write(json.dumps(dict(**j,answer=j['prefix']+o['text'],finish=o['finish_reason']))+'\n')
            f.flush()
def score(encode=base.reference_encode):
    result={x['id']:{} for x in cases()}
    def field(x,t):return base.score(x,'fields',json.dumps(dict(status_code=x['code'],body=t)),encode)
    finishes=Counter()
    for (x,j),line in zip(jobs(),(HERE/'outputs.jsonl').read_text().splitlines(),strict=True):
        row=json.loads(line); answer=row.pop('answer'); finishes[row.pop('finish')]+=1
        assert row==j and answer.startswith(j['prefix'])
        k=x['id'];a=j['arm']; scores=result[k]
        if a=='direct':
            for tag,normal,size in [('strict',False,False),('lines',True,False),('count',True,True)]:
                scores[tag]=matched.check(x,a,answer,normal,size)
            scores['repaired']=matched.check(x,a,repair.rebuild(answer))
        elif a=='fields':scores[a]=base.score(x,a,answer,encode)
        else:scores[a]=field(x,answer)
        scores['template']=field(x,x['body'])
    def summary(keys):
        return {tag:sum(result[k][tag]=='pass' for k in keys) for tag in ('fields','strict','lines','count','repaired','body','template')}
    groups={g:summary([x['id'] for x in cases() if x['family']==g]) for g in DATA}
    paired=Counter(''.join(str(int(r[t]=='pass')) for t in ('fields','repaired','body')) for r in result.values())
    assert sum(finishes.values())==144 and len(result)==48
    return dict(passed=summary(list(result)),by_family=groups,paired=paired,finish=finishes,by_case=result)
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--model',type=Path)
    args=parser.parse_args()
    verify()
    if args.model:generate(args.model)
    print(json.dumps(score(),indent=2,sort_keys=True))
