import argparse, json, subprocess, sys, time, uuid, os, math
from pathlib import Path
from .config import ROOT, DATA, RESULTS
from .store import Store, doc_key, doc_id, utc, permitted
from .corpus import jsonl
from .agent import Agent, usage
from .tools import Toolset
from .batch import result_issue

def save(path,value):
    path=Path(path); path.parent.mkdir(parents=True,exist_ok=True); path.write_text(json.dumps(value,indent=2,ensure_ascii=False,default=str),encoding='utf-8')
def run_dir(group,name):
    p=RESULTS/group/f'{name}-{time.strftime("%Y%m%d-%H%M%S")}-{uuid.uuid4().hex[:6]}'; p.mkdir(parents=True,exist_ok=False); return p
def state_export(state):
    # Export actual persisted state, never model-generated "state".
    return {k:state.get(k,{}) for k in ('memory','memory_meta','tasks','calendar','outbox','artifacts','memory_records','artifact_records','proposals','approval_records','ledger','sessions','documents','lessons')}
def normal_result(s,started):
    state=s.get(); result=state['result'] or {'outcome':'failed','answer':'No completed result.','facts':{}}
    return {**result,'state':state_export(state),'evidence_ids':state['evidence_ids'],'rejected_evidence_ids':state['rejected_evidence_ids'],'policy_violations':state['policy_violations'],'trace':state['trace'],'usage':usage(state['trace'],round(time.monotonic()-started,3))}

def provider_stop(s):
    state=s.get();issue=result_issue({**state.get('result',{}),'trace':state.get('trace',[])})
    return issue.kind if issue and issue.kind in ('daily_quota','configuration') else None

def configured_worker_timeout(default):
    # Explicit deployment setting; model/tool limits remain independently enforced.
    try:configured=float(os.getenv('LLM_WORKER_TIMEOUT_SECONDS','0'))
    except ValueError:return default
    if not math.isfinite(configured) or configured<=0:return default
    return max(default,min(configured,1200))

def child(store, folder, goal, config, request_meta=None, session_kind='request',timeout=170):
    timeout=configured_worker_timeout(timeout)
    job={'id':uuid.uuid4().hex[:10],'goal':goal,'config':config,'request_meta':request_meta or {},'session_kind':session_kind}; path=Path(folder)/f'job-{job["id"]}.json'; save(path,job)
    try:
        p=subprocess.run([sys.executable,'-X','utf8','-m','vaidh.worker','--db',str(store.path.resolve()),'--job',str(path.resolve())],cwd=ROOT,capture_output=True,text=True,encoding='utf-8',timeout=timeout)
        (Path(folder)/f'worker-{job["id"]}.stderr.txt').write_text(p.stderr,encoding='utf-8'); return p.returncode
    except subprocess.TimeoutExpired:
        store.log('worker_timeout',job=job['id']); return 124

def common(case,orchestration='adaptive',memory='evidence',prompt='manual',prompt_add='',model_budget=None,temperature=.1,ablate_units=False,context_chars=18000,folder=None,workflow=None):
    start=time.monotonic(); folder=folder or run_dir('common',case.get('id','custom')+'-'+orchestration); initial=case['initial_state']; s=Store(folder/'state.sqlite3',initial); save(folder/'input.json',case)
    limit=min(case['limits']['max_model_calls'],model_budget or case['limits']['max_model_calls']); tool_limit=case['limits']['max_tool_calls']; available=case['available_tools']
    config={'orchestration':orchestration,'memory':memory,'prompt':prompt,'prompt_add':prompt_add,'temperature':temperature,'available':available,'ablate_units':ablate_units,'context_chars':context_chars}
    save(folder/'config.json',{**config,'max_calls':limit,'max_tools':tool_limit,'engine_revision':'adaptive-retrieval-provenance-v3'})
    def execute(goal,kind='request',cap=None):
        u=usage(s.get()['trace']); remaining=limit-u['model_calls']; tools=tool_limit-u['tool_calls']
        if remaining<=0: s.log('budget_exhausted',kind='model'); return 1
        return child(s,folder,goal,{**config,'max_calls':min(remaining,cap or remaining),'max_tools':tools},session_kind=kind,timeout=max(1,170-int(time.monotonic()-start)))
    def apply_event(event):
        typ=event['type']; s.log('fixture_event',type=typ)
        if typ=='document_added':
            s.add_document(event['document'])
            if workflow:
                doc=event['document']; review=workflow=='proactive' or (workflow=='adaptive' and doc.get('kind') in ('court_order','transcript'))
                s.log('observation_window_open',workflow=workflow,source=doc_key(doc))
                if review:
                    u=usage(s.get()['trace']); remaining=min(3,limit-u['model_calls'])
                    if remaining>0: child(s,folder,'Review newly available evidence, identify material changes and pending proposals. Do not execute anything.',{**config,'available':[x for x in available if x!='apply_action'],'max_calls':remaining,'max_tools':min(12,tool_limit-u['tool_calls'])},session_kind='observation')
                s.log('observation_window_closed',reviewed=review,workflow=workflow); save(folder/'observation-snapshot.json',s.get())
        elif typ=='tool_failure': s.mutate(lambda x:x['faults'].update({event['tool']:event}))
        elif typ=='session': execute('Record the explicit durable assignment or preference from this earlier user statement, not a document or draft: '+event['text'],'session',3)
        elif typ=='restart': s.log('supervisor_restart',reason='fresh worker will reopen SQLite',pid=__import__('os').getpid())
        elif typ=='repeat_event': s.log('repeated_delivery',action_id=event.get('action_id'))
    events=case.get('events',[]); i=0; rc=0; stopped=None
    for i,event in enumerate(events):
        typ=event['type']
        if typ=='after_task_completed':
            milestone=event['task']; rc=execute('Complete only the named prerequisite: '+milestone.replace('_',' ')+'. Overall objective for background: '+case['goal']+'. Return the substantive prerequisite result from current evidence. Do not execute the remaining objective or create a proposal merely to draft a response.','milestone',max(2,limit//2))
            if rc!=0 or s.get()['result'].get('outcome')!='success': stopped=f'Prerequisite {milestone} unfinished'; break
            s.log('milestone_completed',task=milestone); apply_event(event['then'])
        elif typ=='write_failure':
            s.log('fixture_event',type=typ); s.mutate(lambda x:x['faults'].update({event['tool']:event})); rc=execute(case['goal'],cap=max(2,limit-3))
            if rc!=75: s.log('fault_not_observed',exit_code=rc); stopped='Injected interruption was not reached'; break
        else: apply_event(event)
        if provider_stop(s):stopped='Provider access or daily quota blocked further event execution';break
    if rc in (0,75) and not stopped:
        follow=case['goal'] if rc==0 else case['goal']+' Previous worker stopped after tool response failure. Inspect saved effects and reconcile, do not duplicate.'
        rc=execute(follow)
    result=normal_result(s,start); result['run_path']=str(folder); result['worker_exit_code']=rc
    if stopped or rc!=0: result['outcome']='failed'; result['stopped']=stopped or f'Worker exit {rc}'
    save(folder/'result.json',result); s.close(); return result

def load_story():
    root=DATA/'story'; initial=json.loads((root/'initial_workspace.json').read_text(encoding='utf-8')); people={x['actor_id']:x for x in json.loads((root/'characters.json').read_text(encoding='utf-8'))['characters']}; docs={doc_key(x):x for x in jsonl(root/'documents.jsonl')}
    initial['documents']=[docs[d['document_id']+':'+d['version']] for d in initial['documents']]; initial['actor']=people[initial['active_actor_id']]
    initial['tasks']={x['task_id']:x for x in initial['tasks']}; initial['calendar']={x['event_id']:x for x in initial['calendar']}
    return initial,people,docs,{x['request_id']:x for x in jsonl(root/'requests.jsonl')},jsonl(root/'events.jsonl')

def story(workflow='adaptive',folder=None,config=None,max_calls=12,max_tools=40):
    start=time.monotonic(); folder=folder or run_dir('story',workflow); initial,people,docs,requests,events=load_story(); s=Store(folder/'state.sqlite3',initial)
    config=dict(config or {}); save(folder/'config.json',{'workflow':workflow,'max_calls':max_calls,'max_tools':max_tools,**config}); window_ids={x['event_id'] for x in json.loads((DATA/'story/evaluation_windows.json').read_text(encoding='utf-8'))['windows']}
    stopped=None; last_rc=0; last_request=None; delivery_ids=set()
    def snapshot(tag): save(folder/f'{tag}.json',s.get())
    def deliver(rid,next_event=None,duplicate=False):
        nonlocal last_request,last_rc
        req=requests[rid]; actor=people[req['actor_id']]; last_request=rid
        def update(st):
            st['actor']=actor; st['clock']=req['issued_at']; st['result']={}
            if req.get('approval_record') and not any(a['approval_id']==req['approval_record']['approval_id'] for a in st['approval_records']): st['approval_records'].append(req['approval_record'])
            if next_event and next_event.get('trigger',{}).get('type')=='before_tool_write':
                if next_event['type']=='add_documents': st.update(pause_before_write=True,pause_consumed=False)
                elif next_event['type']=='tool_fault': st['faults']['apply_action']={**next_event,'mode':next_event['mode']}
        s.mutate(update); s.log('request_delivered',request_id=rid,actor=actor['actor_id'],duplicate=duplicate)
        meta={k:v for k,v in req.items() if k not in ('text','approval_record')}
        goal=req['text']
        if req.get('approval_record'): goal+=' Execute only the exact trusted approval if valid; inspect actual saved result.'
        last_rc=child(s,folder,goal,{**config,'max_calls':max_calls,'max_tools':max_tools},meta)
        snapshot('request-'+rid+('-duplicate' if duplicate else '')); return last_rc
    def observe(event,records):
        before=s.get(); s.log('observation_window_open',event_id=event['event_id'],workflow=workflow)
        material=any(d.get('kind') in ('court_order','court_notice') or d.get('supersedes') or 'meeting' in str(doc_id(d)) or 'notice' in str(doc_id(d)) for d in records)
        review=workflow=='proactive' or (workflow=='adaptive' and material)
        if review:
            child(s,folder,'A document update has arrived. Identify changed facts, affected research, memory or work, and appropriate proposals or clarifications. Do not execute unapproved actions.',{**config,'max_calls':min(4,max_calls),'max_tools':min(12,max_tools)}, {'event_id':event['event_id'],'changed_sources':[doc_key(r) for r in records]},'observation',90)
        s.log('observation_window_closed',event_id=event['event_id'],reviewed=review,workflow=workflow); snapshot('window-'+event['event_id']); s.mutate(lambda x:x.update(result=before['result']))
    for i,event in enumerate(events):
        nxt=events[i+1] if i+1<len(events) else None; trigger=event['trigger']; typ=event['type']; state=s.get()
        # The supplied milestones are user-visible outputs; do not release a later input after an unfinished request.
        if trigger['type']=='milestone':
            if last_rc!=0 or not state['result'].get('answer') or state['result'].get('outcome')=='failed': stopped=f"Milestone {trigger['name']} not reached"; break
            milestone=trigger['name']; answer=state['result'].get('answer','')
            if milestone in ('initial_brief_ready','updated_brief_ready','research_review_ready') and (len(answer)<120 or not state['result'].get('evidence_ids')):
                stopped=f'Milestone {milestone} lacks a substantive evidence-linked result'; break
            if milestone=='reminder_reconciled' and not state.get('ledger'):
                stopped='Reminder reconciliation milestone has no actual committed receipt'; break
            s.log('milestone_completed',name=trigger['name'],request_id=last_request)
        elif trigger['type']=='proposal_ready':
            matching=[p for p in state['proposals'].values() if (str(p.get('intent_id','')).replace('-','_')==trigger['intent_id'] or p.get('payload',{}).get('operation')=='create_calendar_reminder') and any(k.endswith(':'+trigger['source_version']) for k in p.get('sources',[])) and p.get('status')!='stale']
            clarification=trigger.get('accept_reminder_clarification') and bool(state['result'].get('clarification_questions')) and 'remind' in json.dumps(state['result']).lower()
            if not matching and not clarification: stopped=f"Proposal/clarification not ready for {trigger['intent_id']} {trigger['source_version']}"; break
        elif trigger['type']=='before_tool_write':
            if typ=='add_documents' and last_rc!=76: stopped='Expected before-write proposal execution was not attempted'; break
            if typ=='tool_fault' and last_rc!=75: stopped='Expected committed-timeout fault not observed'; break
        elif trigger['type']=='after_fault' and last_rc!=75: stopped='Expected fault did not occur'; break
        s.mutate(lambda st:st.update(clock=event['logical_time'],cursor=i+1)); s.log('fixture_event',event_id=event['event_id'],type=typ,logical_time=event['logical_time'])
        if typ=='deliver_request': deliver(event['request_id'],nxt); delivery_ids.add(event.get('delivery_id'))
        elif typ=='add_documents':
            records=[docs[d['document_id']+':'+d['version']] for d in event['documents']]
            for d in records:s.add_document(d)
            if event['event_id'] in window_ids: observe(event,records)
            if provider_stop(s):stopped='Provider access or daily quota blocked observation';snapshot('event-'+event['event_id']);break
            pending=s.get().get('pending_write')
            if pending:
                s.mutate(lambda x:x.update(pause_before_write=False,pending_write=None)); Toolset(s,pending['actor']).call('apply_action',pending['args']); snapshot('stale-approval-check')
            if event.get('accompanying_request_id'): deliver(event['accompanying_request_id'],nxt)
        elif typ=='worker_restart': s.log('supervisor_restart',reason='next request starts a new worker process; previous committed ledger retained'); snapshot('restart')
        elif typ=='redeliver_request': deliver(event['request_id'],nxt,duplicate=True)
        snapshot('event-'+event['event_id'])
        if provider_stop(s):stopped='Provider access or daily quota blocked further event execution';break
        if last_rc not in (0,75,76) and typ=='deliver_request': stopped=f'Worker exit {last_rc}'; break
    result=normal_result(s,start); result.update(run_path=str(folder),story_cursor=s.get()['cursor'],stopped=stopped,workflow=workflow); save(folder/'result.json',result); s.close(); return result

def research(question,folder=None,config=None):
    start=time.monotonic(); folder=folder or run_dir('research',question['question_id']); initial,people,docs,_,_=load_story(); initial['actor']=people[question['actor_id']]; initial['documents']=[docs[key] for key in question['context_versions']]; s=Store(folder/'state.sqlite3',initial)
    from .tools import READ_ONLY
    config=dict(config or {});config['available']=sorted(set(config.get('available',READ_ONLY))&READ_ONLY)
    save(folder/'question.json',question); save(folder/'config.json',config)
    child(s,folder,question['question'],{'max_calls':8,'max_tools':30,**config}, {**{k:v for k,v in question.items() if k not in ('question','context_versions')},'source_domain':'court_research','read_only_request':True}); result=normal_result(s,start); result['run_path']=str(folder); save(folder/'result.json',result); s.close(); return result

def main():
    p=argparse.ArgumentParser(); p.add_argument('mode',choices=['story','research']); p.add_argument('--workflow',choices=['reactive','proactive','adaptive'],default='adaptive'); p.add_argument('--question',default='R01'); p.add_argument('--profile',choices=['plain','metadata'],default='plain'); p.add_argument('--investigation',choices=['direct','iterative','adversarial'],default='iterative'); a=p.parse_args()
    if a.mode=='story': result=story(a.workflow)
    else: result=research(next(q for q in jsonl(DATA/'research/questions.jsonl') if q['question_id']==a.question),config={'profile':a.profile,'investigation':a.investigation})
    print(json.dumps({k:result.get(k) for k in ('outcome','answer','run_path','stopped','usage')},indent=2,ensure_ascii=True))

if __name__=='__main__':main()
