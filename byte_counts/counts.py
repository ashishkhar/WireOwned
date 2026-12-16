"""No network or listeners. These byte sequences are in-memory test fixtures."""
import json, hashlib, random, argparse
from pathlib import Path
from collections import Counter
D=Path(__file__).resolve().parent
def tasks():
    jobs=[]
    for kind in ['mysql','mqtt']:
        rule=('MySQL text row: return one field. Count only the UTF-8 bytes of its value. For abc the count is 3.'
              if kind=='mysql' else 'MQTT 3.1.1 PUBLISH at QoS 0 with topic lab. Remaining length equals 5 plus the number of UTF-8 bytes in the payload. For abc the count is 8.')
        for name,unit in [('ASCII','abc'),('Latin','café'),('CJK','水田'),('emoji','🧭')]:
            for copies in (1,2,4,8):
                t=unit*copies
                prompt=('<|im_start|>system\n'+rule+' Copy the supplied text exactly. Return only a JSON object with keys text and count (integer). No Markdown.<|im_end|>\n<|im_start|>user\nText: '+t+'<|im_end|>\n<|im_start|>assistant\n{"text":')
                jobs.append(dict(protocol=kind,group=name,repeats=copies,text=t,prompt=prompt))
    random.Random(788).shuffle(jobs)
    return jobs
def generate(path):
    import llama_cpp
    assert llama_cpp.__version__=='0.3.16'
    with path.open('rb') as f: assert hashlib.file_digest(f,'sha256').hexdigest()=='6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e'
    llm=llama_cpp.Llama(model_path=str(path),n_ctx=1024,n_batch=256,n_gpu_layers=-1,n_threads=4,seed=788,verbose=False)
    with (D/'outputs.jsonl').open('x') as f:
        for job in tasks():
            o=llm(job['prompt'],max_tokens=120,temperature=0,repeat_penalty=1.0,seed=788,stop=['<|im_end|>','<|endoftext|>'])['choices'][0]
            f.write(json.dumps(dict(**job,answer='{"text":'+o['text'],finish=o['finish_reason']))+'\n'); f.flush()

def check(kind,body,k):
    if kind=='mysql':
        if k>=251: return False
        row=bytes([k])+body
        # Exactly one field, no short data or trailing bytes.
        return row[0]+1==len(row) and row[1:1+row[0]]==body
    if k>=128:return False
    packet=bytes([0x30,k,0,3])+b'lab'+body
    declared=packet[1]
    if declared!=len(packet)-2:return False
    width=int.from_bytes(packet[2:4],'big')
    return packet[4:4+width]==b'lab' and packet[4+width:]==body

def score():
    result={}
    for j,r in zip(tasks(),map(json.loads,(D/'outputs.jsonl').read_text().splitlines()),strict=True):
        assert all(r[a]==b for a,b in j.items())
        kind=j['protocol']; c=result.setdefault(kind,Counter())
        c['n']+=1
        try:
            answer=json.loads(r['answer'])
            value,k=answer['text'],answer['count']
            if type(k)!=int or k<0 or not isinstance(value,str):raise ValueError
            body=value.encode()
        except (ValueError,KeyError,TypeError):
            c['format_failure']+=1
            continue
        correct=value==j['text']
        c['copied']+=correct
        for arm,count in [('proposed',k),('recomputed',len(body)+(5 if kind=='mqtt' else 0))]:
            ok=check(kind,body,count)
            c[arm]+=ok
            c[arm+'_and_copied']+=ok and correct
    return result
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--model',type=Path)
    a=p.parse_args()
    if a.model:generate(a.model)
    print(json.dumps(score(),indent=2,sort_keys=True))
