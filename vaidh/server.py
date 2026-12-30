"""Local-only HTTP UI; trusted demo actors, isolated workspace state."""
import argparse, json, mimetypes, threading, traceback, subprocess, sys
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import urlsplit, parse_qs
from .config import ROOT, RUNTIME, RESULTS, settings
from .runner import load_story, story, run_dir
from .store import Store, latest_documents, permitted, doc_key, identifier, fingerprint
from .agent import Agent, usage
from .tools import Toolset
from .corpus import Corpus, units

WEB=ROOT/'web'; DB=RUNTIME/'workspace.sqlite3'; LOCK=threading.RLock(); JOBS={}
def workspace(reset=False):
    initial,people,documents,requests,_=load_story()
    store=Store(DB,initial if reset or not DB.exists() else None)
    # Restore the exact committed reminder from the retained validation story
    # into the interactive demo. This is a saved sandbox replay, not a new
    # model response or a real-world action.
    replay=requests['S07']['approval_record']
    action_id=replay['action_id']
    state=store.get()
    if not any(item.get('action_id')==action_id for item in state.get('ledger',[])):
        payload=replay['payload']
        source_keys=[f"{x['document_id']}:{x['version']}" for x in replay['source_versions']]
        effect={'org':people[replay['approver_id']]['org'],'matter':payload['matter'],'visibility':'team_internal',**payload,'event_id':action_id}
        approval={**replay,'status':'approved'}
        receipt={'action_id':action_id,'approval_id':replay['approval_id'],'payload_hash':fingerprint(payload),'sources':source_keys,'kind':'calendar','time':'2026-12-27T08:56:00+05:30','status':'committed'}
        def restore_saved_replay(current):
            current['approval_records']=[x for x in current['approval_records'] if x.get('approval_id')!=replay['approval_id']]
            current['approval_records'].append(approval)
            current['calendar'][action_id]=effect
            current['ledger']=[x for x in current['ledger'] if x.get('action_id')!=action_id]
            current['ledger'].append(receipt)
            current['saved_scenario_replay']='candidate-google-grounded-v33'
        store.mutate(restore_saved_replay)
    # The interactive demo should have the complete scenario evidence corpus
    # available, even before a user runs the story workflow. Keep this
    # hydration out of load_story() so experiment/research runs retain their
    # exact inputs. Store.visible() applies matter and visibility permissions
    # for whichever trusted demo actor is selected in the frontend.
    actor=people[initial['active_actor_id']]
    for document in documents.values():
        store.add_document(document)
    provenance={
        'document_id':'demo-replay-provenance',
        'version':'v1',
        'kind':'administrative_notice',
        'org':actor.get('org'),
        'matter':actor.get('matter'),
        'visibility':'public_research',
        'text':'SAVED SCENARIO DATA. This workspace contains the fictional Matter A and Matter B assessment evidence bundles for the interactive demo. These are authored synthetic assessment materials, not real case documents or new AI/model outputs.',
    }
    store.add_document(provenance)
    return store,people

def dashboard(store,people):
    state=store.get(); safe=store.visible(); actor=safe['actor']; allowed={doc_key(d) for d in safe['documents']}
    safe['saved_scenario_replay']=state.get('saved_scenario_replay')
    # Raw model input/output traces remain evaluation-only; UI operational view is scoped and redacted.
    scoped=[]; owner=None; call_owners={}
    for x in state['trace']:
        if x.get('event')=='request_start':owner=x.get('actor')
        if x.get('event')=='tool_start':call_owners[x.get('tool_call_id')]=x.get('actor',owner)
        event_owner=x.get('actor',call_owners.get(x.get('tool_call_id'),owner))
        if event_owner==actor.get('actor_id'):scoped.append(x)
    traces=[{'time':x.get('time'),'event':x.get('event'),'tool':x.get('tool'),'status':x.get('status'),'task_id':x.get('task_id')} for x in scoped if x.get('event') not in ('model_call','context_selected','memory_revision','verified_claims')][-35:]
    safe['documents']=[{**d,'source_key':doc_key(d),'current':doc_key(d) in {doc_key(x) for x in latest_documents(safe['documents'])}} for d in safe['documents']]
    safe['ledger']=[r for r in state['ledger'] if all(k in allowed for k in r.get('sources',[])) and 'team_internal' in actor.get('allowed_visibility',[])]
    cfg=settings(); return {'workspace':safe,'people':list(people.values()),'trace':traces,'usage':usage(scoped),'provider':cfg['provider'],'model':cfg['model'],'configured':bool(cfg['key']),'key_name':cfg['key_name'],'units':list(units().values()),'story_jobs':list(JOBS.values()),'saved_google_validation':saved_google_validation()}

def saved_google_validation():
    """Expose only the retained, explicitly labelled Google v33 summary."""
    path=ROOT/'docs/evidence/google-v33-release-review.json'
    try:
        review=json.loads(path.read_text(encoding='utf-8'))
        common=review['common_comparison']; story=review['full_story']
        return {'candidate':review['candidate'],'provider':review['identity']['provider'],'model':review['identity']['model'],'batch':common['batch'],'batch_status':common['batch_status'],'baseline':common['approaches']['baseline'],'proposed':common['approaches']['proposed'],'full_story':story,'limitations':review.get('limitations',[])}
    except (OSError,ValueError,KeyError,TypeError):
        return None

def list_results():
    results=[]
    for path in RESULTS.glob('*/*/result.json'):
        try:
            r=json.loads(path.read_text(encoding='utf-8')); results.append({'name':path.parent.name,'group':path.parent.parent.name,'outcome':r.get('outcome'),'usage':r.get('usage',{}),'stopped':r.get('stopped'),'story_cursor':r.get('story_cursor'),'path':str(path.relative_to(ROOT))})
        except (ValueError,OSError): continue
    return sorted(results,key=lambda r:r['name'],reverse=True)[:150]

class Handler(BaseHTTPRequestHandler):
    def log_message(self,fmt,*args): pass
    def json(self,data,code=200):
        raw=json.dumps(data,ensure_ascii=False,default=str).encode('utf-8'); self.send_response(code); self.send_header('Content-Type','application/json; charset=utf-8'); self.send_header('Content-Length',str(len(raw))); self.send_header('Cache-Control','no-store'); self.end_headers(); self.wfile.write(raw)
    def do_GET(self):
        path=urlsplit(self.path).path
        try:
            if path=='/api/bootstrap':
                with LOCK:
                    s,p=workspace(); payload=dashboard(s,p); s.close()
                return self.json(payload)
            if path=='/api/results': return self.json({'runs':list_results()})
            if path=='/api/story-status':
                for j in JOBS.values():
                    if j.get('kind')=='story' and j.get('status')=='running' and j.get('path'):
                        try:
                            s=Store(Path(j['path'])/'state.sqlite3'); j['cursor']=s.get()['cursor']; s.close()
                        except Exception: pass
                return self.json({'jobs':list(JOBS.values())})
            if path=='/api/run-detail':
                qs=parse_qs(urlsplit(self.path).query); name=qs.get('name',[''])[0]; group=qs.get('group',[''])[0]
                item=next((p for p in RESULTS.glob('*/*/result.json') if p.parent.name==name and p.parent.parent.name==group),None)
                if not item:return self.json({'error':'Run not found'},404)
                r=json.loads(item.read_text(encoding='utf-8')); summary={k:r.get(k) for k in ('outcome','usage','stopped','story_cursor','worker_exit_code')}
                summary['events']=[{k:t.get(k) for k in ('time','event','event_id','type','status')} for t in r.get('trace',[]) if t.get('event') in ('fixture_event','worker_started','worker_stopped','supervisor_restart','fault_injected','observation_window_open','observation_window_closed','approval_blocked','action_reconciled','action_committed')]
                return self.json(summary)
            filename={'/':'index.html','/style.css':'style.css','/app.js':'app.js'}.get(path)
            if not filename:return self.json({'error':'Not found'},404)
            raw=(WEB/filename).read_bytes(); self.send_response(200); self.send_header('Content-Type',mimetypes.guess_type(filename)[0] or 'text/plain'); self.send_header('Content-Length',str(len(raw))); self.end_headers(); self.wfile.write(raw)
        except Exception as exc: self.json({'error':str(exc)},500)
    def do_POST(self):
        path=urlsplit(self.path).path
        try:
            size=int(self.headers.get('Content-Length','0'))
            if size>1000000:return self.json({'error':'Request too large'},413)
            data=json.loads(self.rfile.read(size) or b'{}')
            if path=='/api/story':
                if not settings()['key']: return self.json({'error':f"Add {settings()['key_name']} to .env before running the LLM replay."},400)
                mode=data.get('workflow','adaptive'); assert mode in ('reactive','proactive','adaptive')
                if any(j['status']=='running' for j in JOBS.values()): return self.json({'error':'Story replay already running'},409)
                jid=identifier('replay'); folder=run_dir('story',mode); JOBS[jid]={'id':jid,'workflow':mode,'kind':'story','status':'running','path':str(folder),'cursor':0}
                def run():
                    try:
                        result=story(mode,folder=folder); JOBS[jid].update(status='finished',outcome=result['outcome'],stopped=result['stopped'],cursor=result['story_cursor'],path=result['run_path'])
                    except Exception as exc: JOBS[jid].update(status='failed',error=str(exc))
                threading.Thread(target=run,daemon=True).start(); return self.json(JOBS[jid])
            if path=='/api/experiment':
                if not settings()['key']: return self.json({'error':'Configure a real LLM before experiments.'},400)
                group=data.get('group'); allowed={'orchestration','memory','investigation','workflow','common','prompt','evaluators','ablation','budget'}
                if group not in allowed:return self.json({'error':'Unknown experiment group'},400)
                if any(j['status']=='running' for j in JOBS.values()):return self.json({'error':'A replay or experiment is already running'},409)
                jid=identifier('experiment'); folder=run_dir('experiment-jobs',group); JOBS[jid]={'id':jid,'workflow':group,'kind':'experiment','status':'running','path':str(folder)}
                def run_comparison():
                    try:
                        with (folder/'console.log').open('w',encoding='utf-8') as log:
                            rc=subprocess.run([sys.executable,'-X','utf8',str(ROOT/'experiments.py'),group],cwd=ROOT,stdout=log,stderr=subprocess.STDOUT).returncode
                        JOBS[jid].update(status='finished' if rc==0 else 'failed',exit_code=rc)
                    except Exception as exc:JOBS[jid].update(status='failed',error=str(exc))
                threading.Thread(target=run_comparison,daemon=True).start();return self.json(JOBS[jid])
            with LOCK:
                s,people=workspace()
                try:
                    actor=s.get()['actor']
                    if path=='/api/actor':
                        if data.get('id') not in people: return self.json({'error':'Unknown trusted actor'},400)
                        s.mutate(lambda x:x.update(actor=people[data['id']])); response=dashboard(s,people)
                    elif path=='/api/reset':
                        s.close(); s,people=workspace(True); response=dashboard(s,people)
                    elif path=='/api/ask':
                        goal=str(data.get('goal','')).strip()
                        if not goal:return self.json({'error':'Enter a request'},400)
                        if not settings()['key']: return self.json({'error':f"Add {settings()['key_name']} to .env to enable the real LLM."},400)
                        config={k:v for k,v in data.get('config',{}).items() if k in ('orchestration','memory','investigation','profile','prompt')}
                        response={'result':Agent(s,actor,**config).run(goal), 'dashboard':dashboard(s,people)}
                    elif path=='/api/research':
                        query=str(data.get('query','')).strip()
                        if not query:return self.json({'error':'Enter a search query'},400)
                        response=Corpus().search(query,data.get('profile','plain'),int(data.get('top_k',5)),data.get('mode','auto'))
                    elif path=='/api/unit': response=Corpus().unit(data['unit'],data['document_id'])
                    elif path=='/api/approve':
                        proposal=s.get()['proposals'].get(data.get('action_id'))
                        if not actor.get('may_approve_story_sandbox_actions') or not proposal or not permitted(actor,proposal): return self.json({'error':'Only the authorised lead may approve this proposal'},403)
                        if proposal.get('status')!='awaiting_approval':return self.json({'error':'Proposal no longer pending'},409)
                        current={doc_key(d) for d in latest_documents(s.visible()['documents'])}
                        if not set(proposal['sources']).issubset(current):return self.json({'error':'Source changed; fresh proposal required'},409)
                        approval={'approval_id':identifier('AP'),'action_id':proposal['action_id'],'intent_id':proposal['intent_id'],'approver_id':actor['actor_id'],'payload':proposal['payload'],'source_versions':[{'document_id':k.rsplit(':',1)[0],'version':k.rsplit(':',1)[1]} for k in proposal['sources']]}
                        def approve(x):
                            x['approval_records'].append(approval); x['proposals'][proposal['action_id']]['status']='approved'
                        s.mutate(approve); s.log('human_approval',approval_id=approval['approval_id'],action_id=approval['action_id'],actor=actor['actor_id']); response=dashboard(s,people)
                    elif path=='/api/execute':
                        response={'result':Toolset(s,actor).call('apply_action',{'approval_id':data.get('approval_id')}),'dashboard':dashboard(s,people)}
                    else:return self.json({'error':'Not found'},404)
                    return self.json(response)
                finally:s.close()
        except Exception as exc: self.json({'error':str(exc)},400)

def main():
    p=argparse.ArgumentParser();p.add_argument('--port',type=int,default=8765);a=p.parse_args(); RUNTIME.mkdir(exist_ok=True)
    server=ThreadingHTTPServer(('127.0.0.1',a.port),Handler);print(f'VAIDH workspace: http://127.0.0.1:{a.port}',flush=True)
    try:server.serve_forever()
    except KeyboardInterrupt:pass
    finally:server.server_close()

if __name__=='__main__': main()
