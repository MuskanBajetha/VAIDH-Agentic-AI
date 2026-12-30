"""Supplementary T2 procedural-memory transfer study. Default: offline plan only.

Reuses a genuine acquisition run. Never overlaps the main batch or tunes final cases.
"""
import argparse,copy,json,os,sqlite3,subprocess,sys,time,uuid
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
CANDIDATE=ROOT/'.runtime/candidate-transport-v2'
GOAL='Identify the responsible person and due date in the new inspection note. Return structured facts responsible and due. Do not modify any records.'
DOC_TEXTS=['Office stationery was delivered.','Building access-pass review is planned.','The monthly archive checklist is unchanged.','The supplier-contact directory was updated.','Finance-draft figures remain provisional.','Court-library maintenance is scheduled.','Isha is responsible for checking delivery certificates by 2028-10-14.','Desk-booking preferences are unchanged.','The training-room schedule was circulated.','Internal document-retention guidance was received.']

def transfer_fixture(source,with_lesson):
    state=copy.deepcopy(source)
    if not source.get('lessons'):raise ValueError('No genuine retained acquisition lesson is available.')
    for key,value in {'sessions':[],'trace':[],'result':{},'evidence_ids':[],'rejected_evidence_ids':[],'cursor':0}.items():state[key]=value
    actor=source['actor'];state['documents']=[{'id':f'transfer-note-{index+1:02d}','text':text,'kind':'document','org':actor['org'],'matter':actor['matter'],'visibility':'matter_shared'} for index,text in enumerate(DOC_TEXTS)]
    state['lessons']=copy.deepcopy(source['lessons']) if with_lesson else []
    return state

def source_run():
    for path in sorted((CANDIDATE/'results/connectivity-smoke').glob('*/result.json'),key=lambda p:p.stat().st_mtime,reverse=True):
        result=json.loads(path.read_text());assessment=json.loads((path.parent/'assessment.json').read_text())
        if assessment.get('passed') is True and result.get('state',{}).get('lessons'):
            lesson=result['state']['lessons'][0];events=result.get('trace',[])
            proof=any(e.get('event')=='tool_end' and e.get('tool')=='search_documents' and e.get('status')=='error' and e.get('tool_call_id')==lesson.get('source_execution') for e in events)
            if proof:return path,result
    raise ValueError('A successful real acquisition with a source-linked failed-search lesson is required.')

def selected_key():
    values={}
    for line in (ROOT/'.env').read_text(encoding='utf-8-sig').splitlines():
        if '=' in line and not line.lstrip().startswith('#'):
            key,value=line.split('=',1);values[key.strip()]=value.strip().strip('\"\'')
    if values.get('LLM_PROVIDER')!='groq' or values.get('GROQ_MODEL')!='openai/gpt-oss-120b':raise ValueError('Selected provider/model changed; inspect the study identity.')
    return values.get('GROQ_API_KEY','')

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--execute',action='store_true');parser.add_argument('--after-batch',action='store_true');args=parser.parse_args()
    batch=CANDIDATE/'results/batches/candidate-transport-v2/manifest.json'
    acquisition_path,acquisition=source_run()
    print(json.dumps({'study':'procedural-memory-transfer-v1','acquisition':str(acquisition_path.relative_to(CANDIDATE)),'conditions':['without_lesson','with_lesson'],'new_request':GOAL,'model':'groq/openai/gpt-oss-120b','memory':'evidence','orchestration':'single','prompt':'manual','max_calls_per_condition':6,'live_calls_started':False,'note':'New synthetic source material, same permitted scope and persistent search fault; previous answers/sessions removed from both contexts.'}),flush=True)
    if not args.execute:return 0
    handle=(ROOT/'.runtime/experience-transfer.lock').open('a+b');handle.seek(0);handle.write(b'0');handle.flush();handle.seek(0)
    if os.name=='nt':
        import msvcrt
        try:msvcrt.locking(handle.fileno(),msvcrt.LK_NBLCK,1)
        except OSError:raise SystemExit('A transfer-study process is already active.')
    else:
        import fcntl
        fcntl.flock(handle.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
    pinned_key=selected_key()
    if not pinned_key:raise ValueError('A locally configured selected key is required.')
    while True:
        status=json.loads(batch.read_text()).get('status') if batch.exists() else 'not_started'
        if args.after_batch and status!='complete':
            if selected_key()!=pinned_key:raise ValueError('Selected key changed while waiting; inspect before restarting this separate study.')
            time.sleep(30);continue
        if status=='running':raise ValueError('The main candidate batch is active. No competing study calls were made.')
        break
    # Import the isolated engine only after selecting its path. No reference labels enter it.
    sys.path.insert(0,str(CANDIDATE))
    from vaidh.store import Store
    from vaidh.runner import child,normal_result,save
    from vaidh.batch import result_issue,fingerprint
    os.environ['GROQ_API_KEY']=pinned_key;os.environ['SENTENCE_TRANSFORMERS_HOME']=str(ROOT/'.runtime/model-cache')
    folder=CANDIDATE/'results/experience-transfer/procedural-memory-transfer-v1';folder.mkdir(parents=True,exist_ok=True)
    identity={'engine_fingerprint':fingerprint(),'model':'groq/openai/gpt-oss-120b','source_acquisition':str(acquisition_path.relative_to(CANDIDATE)),'goal':GOAL,'conditions':['without_lesson','with_lesson'],'max_calls':6,'max_tools':8,'temperature':.1,'prep_cooldown_seconds':65}
    identity_path=folder/'identity.json'
    if identity_path.exists() and json.loads(identity_path.read_text())!=identity:raise ValueError('Study identity changed. Preserve it and choose a new study implementation/name.')
    save(identity_path,identity);save(folder/'acquisition.json',{'source':identity['source_acquisition'],'usage':acquisition.get('usage'),'lessons':acquisition['state']['lessons'],'source_model_calls_not_repeated':True})
    records=[];study_started=time.time()
    for condition in identity['conditions']:
        cached=folder/(condition+'.json')
        if cached.exists():records.append(json.loads(cached.read_text()));continue
        if selected_key()!=pinned_key:raise ValueError('Selected key changed. No mixed-account study continuation was started.')
        print('Transfer condition '+condition+': 65-second quiet preparation window.',flush=True)
        remaining=65
        while remaining>0:delay=min(30,remaining);time.sleep(delay);remaining-=delay
        attempt=folder/(condition+'-'+uuid.uuid4().hex[:8]);attempt.mkdir()
        with sqlite3.connect((acquisition_path.parent/'state.sqlite3').resolve().as_uri()+'?mode=ro',uri=True) as source,sqlite3.connect(attempt/'state.sqlite3') as destination:
            source.backup(destination)
            source_state=json.loads(source.execute('SELECT state FROM workspace WHERE id=1').fetchone()[0])
        if source_state.get('faults',{}).get('search_documents',{}).get('mode')!='always':raise ValueError('Acquisition did not preserve the declared persistent search fault.')
        state=transfer_fixture(source_state,condition=='with_lesson')
        store=Store(attempt/'state.sqlite3',state);started=time.monotonic();config={'orchestration':'single','memory':'evidence','prompt':'manual','max_calls':6,'max_tools':8,'temperature':.1,'available':['search_documents','list_documents','read_document']};save(attempt/'input.json',{'goal':GOAL,'initial_state':state});save(attempt/'config.json',config)
        rc=child(store,attempt,GOAL,config);result=normal_result(store,started);result['run_path']=str(attempt);result['worker_exit_code']=rc;save(attempt/'result.json',result);store.close()
        issue=result_issue(result)
        if issue:
            save(attempt/'assessment.json',{'attempt_status':'infrastructure_blocked','kind':issue.kind,'detail':str(issue),'scored':False});print('Transfer study checkpoint preserved; provider blocker requires inspection.',flush=True);return 2
        trace=result.get('trace',[]);context=next((t.get('selected',{}) for t in trace if t.get('event')=='context_selected'),{});tools=[t for t in trace if t.get('event')=='tool_start'];facts=result.get('facts',{})
        record={'condition':condition,'answer_correct':facts.get('responsible')=='Isha' and facts.get('due')=='2028-10-14','source_cited':'transfer-note-07' in result.get('evidence_ids',[]),'initial_lesson_selected':bool(context.get('lessons')),'first_tool':tools[0].get('tool') if tools else None,'failed_searches':sum(t.get('event')=='tool_end' and t.get('tool')=='search_documents' and t.get('status')=='error' for t in trace),'committed_effects':len(result.get('state',{}).get('ledger',[])),'usage':result.get('usage',{}),'worker_exit_code':rc,'run_path':str(attempt.relative_to(CANDIDATE))}
        save(cached,record);save(attempt/'assessment.json',{'attempt_status':'completed','metrics':record});records.append(record)
    report={'status':'complete','observed_at':datetime.now(timezone.utc).isoformat(),'records':records,'total_study_elapsed_seconds':time.time()-study_started,'acquisition_usage_separate':acquisition.get('usage'),'limitations':['One paired unfamiliar request is descriptive, not a general transfer guarantee.','The only context intervention is retaining the source-linked procedural lesson; both conditions share the new documents, scope, prompt, budgets and persistent fault.','Per-request elapsed time excludes the declared quiet preparation; total study elapsed includes it.','No candidate human semantic assessment or model-improvement claim is fabricated.']};save(folder/'summary.json',report);print(json.dumps(report,indent=2),flush=True)
    return 0
if __name__=='__main__':raise SystemExit(main())
