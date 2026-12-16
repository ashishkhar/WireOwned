"""Matched prefills for a wrapper-free comparison on the same synthetic tasks.

Run with a local GGUF only to regenerate. Rescoring uses the Python standard library.
"""
from pathlib import Path
import json, random, hashlib, re, argparse
from collections import Counter
import experiment as exp

HERE=Path(__file__).resolve().parent
def instructions(item,arm):
    common=("Return the requested HTTP/1.1 GET response for this exact status and body. "
            "Keep every character of the body unchanged. Continue the supplied prefix, "
            "then stop immediately. No Markdown or commentary. ")
    if arm=='fields':
        task=('Write a JSON object containing only integer status_code and string body. '
              'The server handles HTTP formatting. Example:\n{"status_code":200,"body":"hello"}')
        prefix='{"status_code":'
    else:
        task=('Write the HTTP status line, a Content-Length header in UTF-8 bytes, an empty line '
              'and the body. Use real line breaks. Example:\nHTTP/1.1 200 OK\r\nContent-Length: 5\r\n\r\nhello')
        prefix='HTTP/1.1 '
    user=f"Status: {item['code']} {exp.STATUS[item['code']]}\nBody: {item['body']}"
    if arm=='given_length':
        user+=f"\nCorrect Content-Length in UTF-8 bytes: {len(item['body'].encode())}"
    return ('<|im_start|>system\n'+common+task+'<|im_end|>\n<|im_start|>user\n'+user
            +'<|im_end|>\n<|im_start|>assistant\n'+prefix),prefix

def run(path):
    import llama_cpp
    assert llama_cpp.__version__=='0.3.16'
    with path.open('rb') as f:
        assert hashlib.file_digest(f,'sha256').hexdigest()==exp.SHA
    llm=llama_cpp.Llama(model_path=str(path),n_ctx=1024,n_batch=256,
                         n_gpu_layers=-1,n_threads=4,seed=exp.SEED,verbose=False)
    jobs=[(x,a) for x in exp.fixtures() for a in exp.ARMS]
    random.Random(exp.SEED).shuffle(jobs)
    with (HERE/'matched.jsonl').open('x') as f:
        for n,(x,arm) in enumerate(jobs,1):
            prompt,prefix=instructions(x,arm)
            response=llm(prompt,max_tokens=120,temperature=0,repeat_penalty=1.0,seed=exp.SEED,
                         stop=['<|im_end|>','<|endoftext|>'])['choices'][0]
            row=dict(id=x['id'],arm=arm,answer=prefix+response['text'],finish=response['finish_reason'],
                     prompt_sha256=hashlib.sha256(prompt.encode()).hexdigest())
            f.write(json.dumps(row,ensure_ascii=False)+'\n')
            f.flush()
            if n%32==0:print(n,flush=True)

def check(item,arm,text,normal=False,fix_size=False,encode=exp.reference_encode):
    if arm=='fields':
        return exp.score(item,arm,text,encode)
    if normal:
        # Only normalize end-of-lines up to the first blank line. Body remains verbatim.
        sep=re.search(r'\r?\n\r?\n',text)
        if sep:
            head=re.sub(r'\r?\n','\r\n',text[:sep.start()])
            payload=text[sep.end():]
            if fix_size:
                head=re.sub(r'(?im)^(Content-Length:[ \t]*)[0-9]+(?=\r?$)',
                            lambda m:m[1]+str(len(payload.encode())),head)
            text=head+'\r\n\r\n'+payload
    return exp.score(item,arm,json.dumps(text),encode)

def summary(rows,encode=exp.reference_encode):
    cases={x['id']:x for x in exp.fixtures()}
    scores={}
    for row in rows:
        k,a=row['id'],row['arm']
        assert (k,a) not in scores and a in exp.ARMS
        x=cases[k]
        prompt,prefix=instructions(x,a)
        assert row['answer'].startswith(prefix)
        assert hashlib.sha256(prompt.encode()).hexdigest()==row['prompt_sha256']
        scores[k,a]=[check(x,a,row['answer'],normal,fix,encode)
                     for normal,fix in ((False,False),(True,False),(True,True))]
    assert len(scores)==len(cases)*len(exp.ARMS)==288
    return {mode:{a:{g:dict(Counter(scores[k,a][i] for k,x in cases.items()
                                      if g in ('all',x['group']))) for g in ('all','ascii','utf8')}
                  for a in exp.ARMS} for i,mode in enumerate(('strict','line_endings','line_endings_and_size'))}

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--model',type=Path)
    args=p.parse_args()
    if args.model:run(args.model)
    rows=[json.loads(x) for x in (HERE/'matched.jsonl').read_text().splitlines()]
    print(json.dumps(summary(rows),indent=2,sort_keys=True))
