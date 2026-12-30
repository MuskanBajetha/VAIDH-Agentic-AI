"""Durable experiment-unit checkpoints and provider-aware waiting.

No evaluator answers, API secrets, or simulated LLM results are generated here.
"""
import hashlib, json, os, re, time, uuid
from pathlib import Path
from contextlib import contextmanager
from .config import ROOT, DATA, RESULTS

class ProviderPause(RuntimeError):
    def __init__(self,kind,detail,delay=0,artifact=None):
        super().__init__(detail);self.kind=kind;self.delay=delay;self.artifact=artifact

class BatchPaused(RuntimeError):pass

def retry_delay(detail):
    m=re.search(r'(?:try again in|retry after)\s*((?:[\d.]+\s*(?:ms|seconds?|minutes?|hours?|days?|[smhd])\s*)+)',detail,re.I)
    if not m:return None
    units={'ms':.001,'s':1,'second':1,'seconds':1,'m':60,'minute':60,'minutes':60,'h':3600,'hour':3600,'hours':3600,'d':86400,'day':86400,'days':86400}
    return sum(float(n)*units[u.lower()] for n,u in re.findall(r'([\d.]+)\s*(ms|seconds?|minutes?|hours?|days?|[smhd])',m.group(1),re.I))

def provider_issue(detail,artifact=None):
    low=str(detail).lower();delay=retry_delay(str(detail))
    if 'too many states' in low or 'schema complexity' in low:return ProviderPause('configuration',str(detail),0,artifact)
    if ('rate_limit' in low or '429' in low or 'rate limit' in low) and any(x in low for x in ('requests per day','tokens per day','(rpd)','(tpd)','free-models-per-day','free_model_daily_requests','daily free request')):
        return ProviderPause('daily_quota',str(detail),max(60,delay+5) if delay is not None else 3600,artifact)
    if 'http 429' in low or 'rate_limit_exceeded' in low or 'rate limit reached' in low:
        limit=re.search(r'limit\s+([\d,]+)',low);requested=re.search(r'requested\s+([\d,]+)',low)
        if limit and requested and int(requested.group(1).replace(',',''))>int(limit.group(1).replace(',','')):return ProviderPause('configuration',str(detail),0,artifact)
        return ProviderPause('rate_limit',str(detail),max(5,delay+5) if delay is not None else 65,artifact)
    if any(x in low for x in ('http 500','http 502','http 503','http 504','unavailable |','high demand','network/transport failure','urlerror','timeout error','timeouterror')):return ProviderPause('transient',str(detail),max(30,delay or 0),artifact)
    if any(x in low for x in ('http 401','http 402','http 403','http 404','model_not_found','missing groq_api_key','missing google_api_key','missing hf_token','missing openrouter_api_key')):return ProviderPause('configuration',str(detail),0,artifact)
    return None

def result_issue(result):
    """Do not retry genuine unsuccessful evaluations or recovered transient errors."""
    errors=[f"{t.get('error','')} {t.get('error_detail','')}" for t in result.get('trace',[]) if t.get('event')=='model_call' and t.get('status')=='error']
    details=[str(result.get('answer',''))]+errors
    for d in details:
        issue=provider_issue(d,result.get('run_path'))
        if issue and issue.kind=='daily_quota':return issue
    if result.get('outcome')=='failed' or result.get('stopped') or not result.get('answer') or 'execution budget exhausted' in str(result.get('answer','')).lower():
        for d in reversed(details):
            issue=provider_issue(d,result.get('run_path'))
            if issue:return issue
    return None

def log_issue(logs,detail='',artifact=None):
    for d in [str(detail)]+[f"{t.get('error','')} {t.get('error_detail','')}" for t in logs if t.get('status')=='error']:
        issue=provider_issue(d,artifact)
        if issue:return issue
    return None

def atomic_json(path,data):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True);tmp=path.with_name(path.name+'.'+uuid.uuid4().hex+'.tmp')
    with tmp.open('w',encoding='utf-8') as f:
        json.dump(data,f,ensure_ascii=False,indent=2,default=str);f.flush();os.fsync(f.fileno())
    os.replace(tmp,path)

def read_json(path):return json.loads(Path(path).read_text(encoding='utf-8'))

def fingerprint():
    """Freeze the code and data actually used for comparisons (not .env or results)."""
    h=hashlib.sha256()
    paths=[ROOT/'experiments.py',ROOT/'run_all.py',*ROOT.glob('vaidh/*.py'),*DATA.rglob('*')]
    for path in sorted(p for p in paths if p.is_file()):
        h.update(str(path.relative_to(ROOT)).replace('\\','/').encode()+b'\0')
        with path.open('rb') as f:
            for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
    return h.hexdigest()

@contextmanager
def batch_lock(path):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('a+b') as f:
        f.seek(0);f.write(b'0');f.flush();f.seek(0)
        try:
            if os.name=='nt':
                import msvcrt;msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)
            else:
                import fcntl;fcntl.flock(f.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
        except OSError as e:raise BatchPaused('Another automated batch is active. Stop or wait for it before resuming.') from e
        try:yield
        finally:
            f.seek(0)
            if os.name=='nt':msvcrt.locking(f.fileno(),msvcrt.LK_UNLCK,1)
            else:fcntl.flock(f.fileno(),fcntl.LOCK_UN)

class Batch:
    def __init__(self,root,identity,wait=True,clock=time.time,sleeper=time.sleep):
        self.root=Path(root);self.path=self.root/'manifest.json';self.wait=wait;self.clock=clock;self.sleep=sleeper
        if self.path.exists():
            self.state=read_json(self.path)
            if self.state['identity']!=identity:raise BatchPaused('Code, dataset or model changed since this batch began. Use --name NEW-NAME for a new matched evaluation; the old batch is preserved.')
        else:
            self.state={'identity':identity,'created_at':self.clock(),'units':{},'groups':{},'status':'running'};self.save()
    def save(self):atomic_json(self.path,self.state)
    def get(self,key):
        item=self.state['units'].get(key)
        if not item or item.get('status')!='complete':return None
        return read_json(self.root/item['cache'])
    def run(self,key,fn):
        record=self.state['units'].setdefault(key,{'status':'pending','attempts':[]})
        cache='units/'+hashlib.sha256(key.encode()).hexdigest()[:24]+'.json'
        def mark_complete(value):
            record.update(status='complete',cache=cache)
            first=value[0] if isinstance(value,(list,tuple)) and value else value
            if isinstance(first,dict) and first.get('run_path'):record['run_path']=first['run_path']
            if isinstance(value,(list,tuple)) and len(value)>1 and isinstance(value[1],dict) and 'passed' in value[1]:record['passed']=value[1]['passed']
            self.save()
        if record['status']=='complete':
            print(f'RESUME skip {key} (already completed)',flush=True);return self.get(key)
        if (self.root/cache).exists():
            # Recovery if power was lost after the atomic result write but before the manifest update.
            value=read_json(self.root/cache)
            if record['attempts']:record['attempts'][-1].update(status='complete',recovered_at=self.clock())
            mark_complete(value);print(f'RESUME recovered durable result {key}',flush=True);return value
        if record['status']=='running':
            for a in record['attempts']:
                if a.get('status')=='running':a.update(status='interrupted',recovered_at=self.clock())
            record['status']='pending';self.save()
        while True:
            remaining=record.get('retry_at',0)-self.clock()
            if remaining>0:
                if not self.wait:raise BatchPaused(f'{key}: quota/backoff checkpoint saved; resume after {time.strftime("%Y-%m-%d %H:%M:%S",time.localtime(record["retry_at"]))}.')
                print(f'WAIT {key}: {remaining:.0f}s until provider retry ({time.strftime("%Y-%m-%d %H:%M:%S",time.localtime(record["retry_at"]))})',flush=True)
                while record['retry_at']>self.clock():
                    self.sleep(min(60,max(0,record['retry_at']-self.clock())))
            print(f'RUN {key}',flush=True);record['status']='running';record.pop('retry_at',None);attempt={'started_at':self.clock(),'status':'running'};record['attempts'].append(attempt);self.save()
            try:
                value=fn()
            except ProviderPause as issue:
                attempt.update(status='infrastructure_blocked',kind=issue.kind,detail=str(issue),artifact=issue.artifact,finished_at=self.clock());record['status']='pending'
                count=sum(a.get('kind')==issue.kind for a in record['attempts'])
                if issue.kind=='configuration' or (issue.kind!='daily_quota' and count>=5) or (issue.kind=='daily_quota' and count>=4):
                    self.save();raise BatchPaused(f'{key}: provider blocker persisted ({issue.kind}). Fix access/quota before resuming. {issue}') from issue
                wait=max(issue.delay, min(300,15*2**(count-1)) if issue.kind!='daily_quota' else 0);record['retry_at']=self.clock()+wait;self.save();continue
            except BaseException:
                attempt.update(status='interrupted',finished_at=self.clock());record['status']='pending';self.save();raise
            atomic_json(self.root/cache,value);attempt.update(status='complete',finished_at=self.clock());mark_complete(value);return value

    def group(self,name,fn):
        if self.state['groups'].get(name)=='complete':print(f'RESUME group {name}',flush=True);return
        self.state['groups'][name]='running';self.save();print('\nStarting '+name,flush=True);fn();self.state['groups'][name]='complete';self.save()
