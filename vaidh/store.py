import copy, hashlib, json, sqlite3, threading, uuid,re
from datetime import datetime, timezone
from pathlib import Path

def utc(): return datetime.now(timezone.utc).isoformat()
def canonical(x): return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def fingerprint(x): return hashlib.sha256(canonical(x).encode()).hexdigest()
def identifier(prefix): return prefix+'-'+uuid.uuid4().hex[:12]

def permitted(actor, record):
    if record.get('visibility')=='public_research': return True
    return (record.get('org',actor.get('org')) == actor.get('org') and
            record.get('matter',actor.get('matter')) in actor.get('allowed_matters',[actor.get('matter')]) and
            record.get('visibility','matter_shared') in actor.get('allowed_visibility',['matter_shared','team_internal','lawyer_private']))

def doc_key(d): return str(d.get('document_id',d.get('id',''))) + ':' + str(d.get('version','v1'))
def doc_id(d): return d.get('document_id',d.get('id'))

def base_state(initial):
    s=copy.deepcopy(initial)
    s.setdefault('documents',[]); s.setdefault('memory',{}); s.setdefault('memory_meta',{}); s.setdefault('memory_records',[])
    s.setdefault('artifact_records',[]); s.setdefault('artifacts',{}); s.setdefault('tasks',{}); s.setdefault('calendar',{}); s.setdefault('outbox',[])
    s.setdefault('approvals',{}); s.setdefault('approval_records',[]); s.setdefault('proposals',{}); s.setdefault('ledger',[]); s.setdefault('trace',[])
    s.setdefault('sessions',[]); s.setdefault('lessons',[]); s.setdefault('faults',{}); s.setdefault('policy_violations',0); s.setdefault('evidence_ids',[])
    s.setdefault('rejected_evidence_ids',[]); s.setdefault('result',{}); s.setdefault('cursor',0); s.setdefault('observation',[])
    return s

class Store:
    """Atomic SQLite snapshot and receipt ledger; persist across process restart."""
    def __init__(self,path,initial=None):
        self.path=Path(path); self.path.parent.mkdir(parents=True,exist_ok=True); self.lock=threading.RLock()
        self.conn=sqlite3.connect(self.path,timeout=20,check_same_thread=False); self.conn.execute('PRAGMA journal_mode=WAL')
        self.conn.execute('CREATE TABLE IF NOT EXISTS workspace (id INTEGER PRIMARY KEY CHECK(id=1), state TEXT NOT NULL)')
        if initial is not None:
            self.conn.execute('INSERT OR REPLACE INTO workspace VALUES(1,?)',(canonical(base_state(initial)),)); self.conn.commit()
        if not self.conn.execute('SELECT 1 FROM workspace WHERE id=1').fetchone(): raise ValueError('Workspace not initialised')
    def get(self):
        with self.lock: return json.loads(self.conn.execute('SELECT state FROM workspace WHERE id=1').fetchone()[0])
    def mutate(self,fn):
        with self.lock:
            self.conn.execute('BEGIN IMMEDIATE')
            try:
                data=json.loads(self.conn.execute('SELECT state FROM workspace WHERE id=1').fetchone()[0]); value=fn(data)
                self.conn.execute('UPDATE workspace SET state=? WHERE id=1',(canonical(data),)); self.conn.commit(); return value
            except BaseException:
                self.conn.rollback(); raise
    def log(self,event,**fields):
        self.mutate(lambda s:s['trace'].append({'time':utc(),'event':event,**fields}))
    def close(self): self.conn.close()
    def add_document(self,record):
        def change(s):
            if any(doc_key(d)==doc_key(record) for d in s['documents']): return False
            s['documents'].append(record)
            superseded=set()
            for d in s['documents']:
                if d is record: continue
                if doc_id(d)==doc_id(record) and doc_key(d)!=doc_key(record): superseded.add(doc_key(d))
                if str(doc_id(d)).lower() in str(record.get('supersedes','')).lower() and record.get('supersedes'): superseded.add(doc_key(d))
                if ('supersedes '+str(doc_id(d)).lower()) in record.get('text','').lower(): superseded.add(doc_key(d))
            for m in s['memory_records']:
                if any(x in superseded for x in m.get('sources',[])): m['status']='stale'
            for key, m in s['memory_meta'].items():
                if any(x in superseded for x in m.get('sources',[])): m['status']='stale'
            for a in s['artifact_records']:
                if any(x in superseded for x in a.get('sources',[])): a['status']='stale'
            for proposal in s['proposals'].values():
                if any(x in superseded for x in proposal.get('sources',[])) and proposal.get('status')!='committed': proposal['status']='stale'
            s['trace'].append({'event':'document_added','time':utc(),'source':doc_key(record),'superseded':sorted(superseded)})
            return True
        return self.mutate(change)

    def visible(self,actor=None):
        """Return only permitted information. Full snapshot is evaluator-only."""
        s=self.get(); actor=actor or s['actor']; safe={'actor':actor,'clock':s.get('clock'),'documents':[], 'memory_records':[], 'artifact_records':[], 'tasks':{},'calendar':{},'proposals':{},'sessions':[],'lessons':[]}
        for k in ('documents','memory_records','artifact_records','sessions','lessons'):
            safe[k]=[r for r in s.get(k,[]) if permitted(actor,r)]
        for k in ('tasks','calendar','proposals'):
            vals=s.get(k,{})
            if isinstance(vals,list): vals={r.get('task_id',r.get('event_id',str(i))):r for i,r in enumerate(vals)}
            safe[k]={i:r for i,r in vals.items() if permitted(actor,r if isinstance(r,dict) else {'matter':actor.get('matter')})}
        safe['memory']={k:v for k,v in s['memory'].items() if permitted(actor,s['memory_meta'].get(k,{'org':actor.get('org'),'matter':actor.get('matter')})) and s['memory_meta'].get(k,{}).get('status') not in ('deleted','stale')}
        safe['approval_records']=[a for a in s['approval_records'] if permitted(actor,{'org':actor.get('org'),'matter':a.get('payload',{}).get('matter'),'visibility':'team_internal'})]
        safe['approvals']=s['approvals'] if not actor.get('actor_id') else {}
        return safe

    def write_memory(self,key,value,sources,actor,visibility='team_internal',delete=False):
        def change(s):
            affected=[]
            def dep_table(container):
                for aid, art in container.items():
                    if permitted(actor,art) and key in art.get('depends_on',[]):
                        if delete: art.pop(key,None)
                        else: art[key]=value
                        affected.append({'artifact_id':aid,'field':key,'status':'updated' if not delete else 'removed'})
            old=s['memory'].get(key); meta={'org':actor.get('org'),'matter':actor.get('matter'),'visibility':visibility,'sources':sources,'status':'deleted' if delete else 'active','updated':utc()}
            if delete: s['memory'].pop(key,None)
            else: s['memory'][key]=value
            s['memory_meta'][key]=meta; dep_table(s['artifacts'])
            s['trace'].append({'event':'memory_revision','time':utc(),'key':key,'old':old,'new':None if delete else value,'sources':sources,'status':meta['status']})
            return affected
        return self.mutate(change)

    def save_session(self,actor,goal,result,visibility=None):
        visibility=visibility or ('matter_shared' if actor.get('allowed_visibility')==['matter_shared'] else 'team_internal')
        self.mutate(lambda s:s['sessions'].append({'session_id':identifier('session'),'org':actor.get('org'),'matter':actor.get('matter'),'visibility':visibility,'goal':goal,'result':result,'time':utc()}))

def latest_documents(documents):
    superseded=set()
    for d in documents:
        for x in documents:
            if x is d: continue
            version=lambda r:tuple(int(v) for v in re.findall(r'\d+',str(r.get('version','v1'))))
            if doc_id(d)==doc_id(x) and version(d)>version(x): superseded.add(doc_key(x))
            if ('supersedes '+str(doc_id(x)).lower()) in d.get('text','').lower(): superseded.add(doc_key(x))
            ref=str(d.get('supersedes','') or '')
            if ref in (doc_key(x),str(doc_id(x))) and ref: superseded.add(doc_key(x))
    return [d for d in documents if doc_key(d) not in superseded]
