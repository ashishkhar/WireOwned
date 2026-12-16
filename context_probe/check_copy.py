"""Follow-up copying control. Reuse the same 24 header examples with a direct extraction task."""
import argparse, json, hashlib
from probe import D, SHA, prompts

def samples():
    for r in prompts():
        if r["arm"]!="retained":continue
        header=r["prompt"].split("HTTP/1.1\n")[1].split("<|im_end|>")[0]
        value=header.split(": ",1)[1]
        prompt=("<|im_start|>system\nCopy the value after the first colon. Output the value alone, "
                "without its header name. Do not add quotes.<|im_end|>\n<|im_start|>user\n"
                +header+"<|im_end|>\n<|im_start|>assistant\n")
        yield dict(prompt=prompt,marker=r['marker'],expected=value)

def run(model):
    import llama_cpp
    assert llama_cpp.__version__=='0.3.16'
    with model.open('rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()==SHA
    llm=llama_cpp.Llama(model_path=str(model),n_ctx=1024,n_batch=256,n_gpu_layers=-1,n_threads=4,seed=788,verbose=False)
    with (D/'copy.jsonl').open('x') as f:
        for r in samples():
            out=llm(r['prompt'],max_tokens=96,temperature=0,repeat_penalty=1.0,seed=788,stop=['<|im_end|>','<|endoftext|>'])['choices'][0]
            f.write(json.dumps(dict(**r,text=out['text'],finish=out['finish_reason']))+'\n')
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--model',type=type(D))
    a=parser.parse_args()
    if a.model:run(a.model)
    rows=list(map(json.loads,(D/'copy.jsonl').read_text().splitlines()))
    for r,x in zip(rows,samples(),strict=True):assert {k:r[k] for k in x}==x
    print(json.dumps(dict(n=len(rows),contains=sum(r['marker'] in r['text'] for r in rows),exact=sum(r['text']==r['expected'] for r in rows)),sort_keys=True))
