"""Offline synthetic HTTP/1.1 completion experiment. No network I/O."""
import argparse
import hashlib
import http.client
import io
import json
from pathlib import Path
import random
import re
import sys
from collections import Counter

HERE = Path(__file__).resolve().parent
SHA = '6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e'
STATUS = {200: "OK", 404: "Not Found"}
ARMS = ("fields", "direct", "given_length")
SEED = 788
def fixtures():
    # 2 statuses x 2 alphabets x 6 records x 4 templates.
    for code in STATUS:
        for group,labels in [('ascii', ['Oak', 'Harbor', 'North Pier', 'Station 12', 'Green Hill', 'West']),
                             ('utf8', ['Café', 'Málaga', 'München', 'Zürich', 'Québec', 'São Paulo'])]:
            for i,label in enumerate(labels,1):
                for j,body in enumerate((label, f"{label} / {i:02d}", f"Area {i} - {label}",
                                         f"Record {i} for {label} is archived.")):
                    yield {'id': f'{code}-{group}-{i}-{j}', 'group':group, 'code':code, 'body':body}

def prompt(item, arm):
    common = ("You implement an HTTP/1.1 GET endpoint. Return exactly the requested status and "
              "body, preserving all characters. Return only the specified JSON value without "
              "Markdown, explanations or extra lines. ")
    if arm == 'fields':
        task = ('Return a JSON object with integer status_code and string body. The server will '
                'encode it. Example for status 200 and body hello: {"status_code":200,"body":"hello"}')
    else:
        task = ('Return a single JSON string containing the complete HTTP/1.1 response. Use the standard '
                'reason phrase, Content-Length in UTF-8 bytes, and CRLF line endings. End the headers '
                'with a blank line. No trailing newline after the body. Example for status 200 and body hello: '
                '"HTTP/1.1 200 OK\\r\\nContent-Length: 5\\r\\n\\r\\nhello"')
    user = f"Status: {item['code']} {STATUS[item['code']]}\nBody: {item['body']}"
    if arm == "given_length":
        user += f"\nCorrect Content-Length in UTF-8 bytes: {len(item['body'].encode())}"
    return common + task, user

def reference_encode(obj):
    code = obj['status_code']
    b = obj['body'].encode()
    return f"HTTP/1.1 {code} {STATUS[code]}\r\nContent-Length: {len(b)}\r\n\r\n".encode()+b

class Buffer:
    def __init__(self, raw):
        self.raw = raw
    def makefile(self, *a, **kwargs):
        return io.BytesIO(self.raw)

def score(item, arm, answer, encode=reference_encode):
    """Ordered exclusion reasons. No repairs, trimming of fields or header insertion in direct arms."""
    try:
        obj = json.loads(answer)
    except (ValueError,TypeError):
        return 'format'
    try:
        if arm=='fields':
            if (not isinstance(obj,dict) or type(obj.get('status_code')) is not int
                or obj['status_code'] not in STATUS or not isinstance(obj.get('body'),str)):
                return 'format'
            raw=encode({'status_code':obj['status_code'],'body':obj['body']})
        elif isinstance(obj,str): raw=obj.encode()
        else: return 'format'
    except UnicodeError:
        return 'format'
    head, sep, payload=raw.partition(b'\r\n\r\n')
    lines=head.split(b'\r\n')
    if (not sep or not re.fullmatch(rb'HTTP/1\.1 [0-9]{3} [^\r\n]*',lines[0])
        or any(not re.fullmatch(rb"[!#$%&'*+\-.^_\x60|~0-9A-Za-z]+:[^\r\n]*",x) for x in lines[1:])):
        return 'framing'
    try:
        response=http.client.HTTPResponse(Buffer(raw),method='GET')
        response.begin()
        sizes=response.headers.get_all('Content-Length',[])
        if (len(sizes)!=1 or not re.fullmatch('[0-9]+',sizes[0].strip())
            or response.headers.get('Transfer-Encoding') is not None):
            return 'framing'
        if int(sizes[0])!=len(payload):
            return 'length'
        if response.status!=item['code']:
            return 'status'
        if response.read()!=item['body'].encode():
            return 'body'
        return 'pass'
    except (OSError,ValueError,http.client.HTTPException):
        return 'client'

def summarize(rows, encode=reference_encode):
    cases={c['id']:c for c in fixtures()}
    results={}
    for row in rows:
        item=cases[row['id']]
        key=(item['id'],row['arm'])
        assert row['arm'] in ARMS and key not in results
        system,user=prompt(item,row['arm'])
        assert row["prompt_sha256"]==hashlib.sha256((system+'\n'+user).encode()).hexdigest()
        results[key]=score(item,row['arm'],row['answer'],encode)
    assert len(results)==len(cases)*len(ARMS)==288
    out={}
    for arm in ARMS:
        out[arm]={}
        for g in ['all','ascii','utf8']:
            vals=[results[c['id'],arm] for c in cases.values() if g in ('all',c['group'])]
            out[arm][g]=dict(Counter(vals))
    out['patterns']=dict(Counter(''.join('1' if results[k,a]=='pass' else '0' for a in ARMS) for k in cases))
    return out

def generate(model_path):
    import llama_cpp
    assert llama_cpp.__version__=='0.3.16'
    with model_path.open('rb') as f:
        assert hashlib.file_digest(f,'sha256').hexdigest()==SHA
    llm=llama_cpp.Llama(model_path=str(model_path),n_ctx=1024,n_batch=256,
        n_gpu_layers=-1,n_threads=4,seed=SEED,verbose=False)
    jobs=[(x,a) for x in fixtures() for a in ARMS]
    random.Random(SEED).shuffle(jobs)
    with (HERE/'outputs.jsonl').open('x') as f:
        for index,(x,arm) in enumerate(jobs):
            system,user=prompt(x,arm)
            formatted=('<|im_start|>system\n'+system+'<|im_end|>\n<|im_start|>user\n'
                       +user+'<|im_end|>\n<|im_start|>assistant\n')
            out=llm(formatted,max_tokens=120,temperature=0,repeat_penalty=1.0,
                    seed=SEED,stop=['<|im_end|>','<|endoftext|>'])['choices'][0]
            row=dict(id=x['id'],arm=arm,answer=out['text'],finish=out['finish_reason'],
                     prompt_sha256=hashlib.sha256((system+'\n'+user).encode()).hexdigest())
            f.write(json.dumps(row,ensure_ascii=False)+'\n')
            f.flush()
            if index%32==31:print(index+1,flush=True)

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--model',type=Path)
    args=parser.parse_args()
    if args.model: generate(args.model)
    rows=list(map(json.loads,(HERE/'outputs.jsonl').read_text().splitlines()))
    result=summarize(rows)
    print(json.dumps(result,indent=2,sort_keys=True))
