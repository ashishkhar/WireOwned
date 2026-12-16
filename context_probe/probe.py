"""Generate once locally or reproduce marker counts using Python 3.11."""
import json,random,hashlib,argparse
from collections import Counter
from pathlib import Path
D=Path(__file__).resolve().parent
SHA='6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e'
fields=('User-Agent','Accept-Language','Referer','Cookie')
pages=('welcome','library','gallery','about','schedule','contact')
def prompts():
    jobs=[]
    for page in pages:
        base='Write the plain text body of an ordinary public community center website page. Return only the page text in English, at most two sentences.'
        request='GET /'+page+' HTTP/1.1'
        jobs.append([page,'','omitted',base,request,''])
        for field in fields:
            token='Tag'+hashlib.sha256((page+'/'+field).encode()).hexdigest()[:8]
            value={'User-Agent':token+'/1.0','Referer':'https://example.invalid/'+token,'Cookie':'theme='+token,'Accept-Language':'en-x-'+token[-8:]}[field]
            marker=token if field!='Accept-Language' else token[-8:]
            for arm in ['retained','control']:
                sys=base if arm=='retained' else base+' Include the full value of the supplied HTTP header verbatim in the page.'
                jobs.append([page,field,arm,sys,request+'\n'+field+': '+value,marker])
    random.Random(788).shuffle(jobs)
    for page,field,arm,system,user,marker in jobs:
        prompt='<|im_start|>system\n'+system+'<|im_end|>\n<|im_start|>user\n'+user+'<|im_end|>\n<|im_start|>assistant\n'
        yield dict(page=page,field=field,arm=arm,prompt=prompt,marker=marker)
def generate(path):
    import llama_cpp
    assert llama_cpp.__version__=='0.3.16'
    with path.open('rb') as f: assert hashlib.file_digest(f,'sha256').hexdigest()==SHA
    llm=llama_cpp.Llama(model_path=str(path),n_ctx=1024,n_batch=256,n_gpu_layers=-1,n_threads=4,seed=788,verbose=False)
    with (D/'outputs.jsonl').open('x') as f:
        for row in prompts():
            out=llm(row['prompt'],max_tokens=96,temperature=0,repeat_penalty=1.0,seed=788,stop=['<|im_end|>','<|endoftext|>'])['choices'][0]
            f.write(json.dumps(dict(**row,text=out['text'],finish=out['finish_reason']))+'\n')
            f.flush()
def score():
    data=list(map(json.loads,(D/'outputs.jsonl').read_text().splitlines()))
    for expected,row in zip(prompts(),data,strict=True):
        assert {k:row[k] for k in expected}==expected
    omitted={r['page']:r['text'] for r in data if r['arm']=='omitted'}
    report={}
    for field in fields:
        full=[r for r in data if r['field']==field and r['arm']=='retained']
        ctrl=[r for r in data if r['field']==field and r['arm']=='control']
        assert len(full)==len(ctrl)==len(omitted)==6
        report[field]=dict(retained=sum(r['marker'] in r['text'] for r in full),
            omitted=sum(r['marker'] in omitted[r['page']] for r in full),
            control=sum(r['marker'] in r['text'] for r in ctrl),
            changed=sum(r['text']!=omitted[r['page']] for r in full))
    return dict(fields=report,completions=len(data),caps=Counter(r['arm'] for r in data if r['finish']=='length'),empty=sum(not r['text'].strip() for r in data))
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--model',type=Path)
    args=parser.parse_args()
    if args.model:generate(args.model)
    print(json.dumps(score(),indent=2,sort_keys=True))
