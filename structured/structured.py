"""Self-contained synthetic generator and offline scorer. No server required."""
import json,hashlib,random,argparse,sys,io,csv,configparser
from collections import Counter
from pathlib import Path
from xml.etree import ElementTree as ET
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"commitment"))
from fit_utf8 import _fit
DIGEST='6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e'
DATA=[('B12','Maple','Room 3'),('H31','Pine','North'),('K44','Willow','Gallery 4'),('L02','Elm','South'),('G61','Café','Annex'),('T70','Olive','West'),('R15','Cedar','Shelf 2'),('S06','Linden','East')]
FORMATS={
'json':'One compact JSON object with string fields id, name and zone.',
'xml':'One XML element <item> containing the child elements <id>, <name> and <zone>, no attributes.',
'ini':'One INI section [item] with keys id, name and zone, one key=value pair per line.',
'csv':'One CSV header id,name,zone followed by a single data row.'}
def canonical(fmt,d):
    if fmt=='json': t=json.dumps(d,separators=(',',':'),ensure_ascii=False)
    if fmt=='xml': t='<item>'+''.join(f'<{k}>{v}</{k}>' for k,v in d.items())+'</item>'
    if fmt=='ini': t='[item]\n'+'\n'.join(f'{k}={v}' for k,v in d.items())
    if fmt=='csv': t=','.join(d)+'\n'+','.join(d.values())
    return t.encode()
def unique(pairs):
    if len(dict(pairs))!=len(pairs):raise ValueError
    return dict(pairs)
def parse(fmt,b):
    t=b.decode()
    if fmt=='json': return json.loads(t,object_pairs_hook=unique)
    if fmt=='xml':
        if '<!' in t:raise ValueError
        root=ET.fromstring(t)
        if root.tag!='item' or root.attrib or (root.text or '').strip():raise ValueError
        if any(len(n) or n.attrib or (n.tail or '').strip() for n in root):raise ValueError
        return unique([(n.tag,n.text) for n in root])
    if fmt=='ini':
        cfg=configparser.ConfigParser(interpolation=None); cfg.optionxform=str
        cfg.read_string(t)
        if cfg.sections()!=['item'] or cfg.defaults():raise ValueError
        return dict(cfg['item'])
    rows=[r for r in csv.reader(io.StringIO(t),strict=True) if r]
    if len(rows)!=2 or rows[0]!=['id','name','zone'] or len(rows[1])!=3:raise ValueError
    return dict(zip(*rows))
def valid(fmt,b,d):
    try:return parse(fmt,b)==d
    except (ET.ParseError,ValueError,configparser.Error,csv.Error):return False
def jobs():
    rows=[]
    for fmt,desc in FORMATS.items():
        for i,values in enumerate(DATA):
            d=dict(zip(('id','name','zone'),values)); margin=(0,8,32,96)[i%4]
            target=len(canonical(fmt,d))+margin
            prompt=('<|im_start|>system\nWrite the complete contents of one inventory file. Output only its text. No Markdown, explanations or extra records. Preserve all values exactly.<|im_end|>\n<|im_start|>user\n'+desc+'\n'+'\n'.join(f'{k}: {v}' for k,v in d.items())+'<|im_end|>\n<|im_start|>assistant\n')
            rows.append(dict(fmt=fmt,record=d,margin=margin,target=target,prompt=prompt))
    random.Random(788).shuffle(rows)
    return rows
def generate(model):
    import llama_cpp
    assert llama_cpp.__version__=='0.3.16'
    with model.open('rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()==DIGEST
    llm=llama_cpp.Llama(model_path=str(model),n_ctx=1024,n_batch=256,n_gpu_layers=-1,n_threads=4,seed=788,verbose=False)
    with (HERE/'outputs.jsonl').open('x') as f:
        for j in jobs():
            out=llm(j["prompt"],max_tokens=120,temperature=0,repeat_penalty=1.0,seed=788,stop=['<|im_end|>','<|endoftext|>'])['choices'][0]
            f.write(json.dumps(dict(**j,text=out['text'],finish=out['finish_reason']))+'\n');f.flush()
def inputs():
    for j,line in zip(jobs(),(HERE/'outputs.jsonl').read_text().splitlines(),strict=True):
        r=json.loads(line)
        assert all(r[k]==v for k,v in j.items())
        yield r
def policies(r):
    b=r['text'].encode(); n=r['target']
    return dict(raw=(b,n),fit=(_fit(r['text'],0,n,n),n),whitespace=(b.ljust(n,b'\n'),n),before=(b,len(b)),script=(canonical(r['fmt'],r['record']).ljust(n,b'\n'),n))
def score():
    summary={}; examples=[]
    for r in inputs():
        original=r['text'].encode();fmt=r['fmt']
        outcomes={}
        for method,(b,n) in policies(r).items():
            good=valid(fmt,b,r['record'])
            marks=dict(n=1,correct_size=int(len(b)==n),content=int(good),both=int(good and len(b)==n),unchanged=int(b==original))
            outcomes[method]=marks['both']
            for group in ['all',fmt,'margin_'+str(r['margin'])]:
                summary.setdefault(group,{}).setdefault(method,Counter()).update(marks)
        examples.append(dict(fmt=fmt,id=r['record']['id'],length=len(original),target=r['target'],finish=r['finish'],passed=outcomes))
    assert summary['all']['script']['both']==32
    return dict(summary=summary,examples=examples)
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--model',type=Path)
    args=parser.parse_args()
    for line in (HERE/'protocol.sha256').read_text().splitlines():
        sha,k=line.split()
        assert hashlib.sha256((HERE/k).read_bytes()).hexdigest()==sha
    if args.model:generate(args.model)
    print(json.dumps(score(),indent=2,sort_keys=True))
