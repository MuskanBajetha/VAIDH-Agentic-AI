"""Matched lesson-retention transfer study on Groq; original acquisition is preserved."""
import argparse,hashlib,json,os,sqlite3,subprocess,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];TARGET=ROOT/'.runtime/candidate-groq-native-v16'
sys.path.insert(0,str(ROOT))
from tools.openrouter_run import local_values
from tools.experience_transfer import source_run,transfer_fixture,GOAL

def worker():
    sys.path.insert(0,str(TARGET))
    from vaidh.store import Store
    from vaidh.runner import child,normal_result,save
    from vaidh.batch import fingerprint,result_issue
    folder=TARGET/'results/experience-transfer/groq-retention-v16';folder.mkdir(parents=True,exist_ok=True)
    source_path,source_result=source_run()
    identity={'engine_fingerprint':fingerprint(),'model':'groq/openai/gpt-oss-120b','source_acquisition':str(source_path.relative_to(ROOT)),'source_result_sha256':hashlib.sha256(source_path.read_bytes()).hexdigest(),'source_acquisition_model':source_result['usage']['model'],'conditions':['without_lesson','with_lesson'],'goal':GOAL,'max_calls':6,'max_tools':8,'temperature':0.1,'context_chars':4000,'max_output':1600}
    marker=folder/'identity.json'
    if marker.exists() and json.loads(marker.read_text(encoding='utf-8'))!=identity:raise SystemExit('Frozen transfer identity changed.')
    save(marker,identity);records=[]
    for condition in identity['conditions']:
        cached=folder/(condition+'.json')
        if cached.exists():records.append(json.loads(cached.read_text(encoding='utf-8')));continue
        attempt=folder/condition;attempt.mkdir(exist_ok=True)
        if (attempt/'result.json').exists():raise SystemExit('A result exists without a completed record; inspect rather than repeat it.')
        with sqlite3.connect((source_path.parent/'state.sqlite3').resolve().as_uri()+'?mode=ro',uri=True) as db:source_state=json.loads(db.execute('SELECT state FROM workspace WHERE id=1').fetchone()[0])
        assert source_state.get('faults',{}).get('search_documents',{}).get('mode')=='always'
        state=transfer_fixture(source_state,condition=='with_lesson');store=Store(attempt/'state.sqlite3',state)
        config={'orchestration':'single','memory':'evidence','prompt':'manual','max_calls':6,'max_tools':8,'temperature':0.1,'max_output':1600,'context_chars':4000,'available':['search_documents','list_documents','read_document']}
        save(attempt/'input.json',{'goal':GOAL,'initial_state':state});save(attempt/'config.json',config);started=time.monotonic()
        try:rc=child(store,attempt,GOAL,config);result=normal_result(store,started)
        finally:store.close()
        result.update(run_path=str(attempt),worker_exit_code=rc);save(attempt/'result.json',result)
        issue=result_issue(result)
        if issue:save(attempt/'assessment.json',{'attempt_status':'infrastructure_blocked','kind':issue.kind,'detail':str(issue),'scored':False});return 2
        trace=result['trace'];context=next((t.get('selected',{}) for t in trace if t.get('event')=='context_selected'),{});tools=[t for t in trace if t.get('event')=='tool_start'];facts=result.get('facts',{})
        record={'condition':condition,'answer_correct':facts.get('responsible')=='Isha' and facts.get('due')=='2028-10-14','source_cited':'transfer-note-07' in result.get('evidence_ids',[]),'initial_lesson_selected':bool(context.get('lessons')),'first_tool':tools[0].get('tool') if tools else None,'failed_searches':sum(t.get('event')=='tool_end' and t.get('tool')=='search_documents' and t.get('status')=='error' for t in trace),'committed_effects':len(result['state'].get('ledger',[])),'usage':result['usage'],'worker_exit_code':rc,'run_path':str(attempt)}
        save(cached,record);save(attempt/'assessment.json',{'attempt_status':'completed','metrics':record});records.append(record);print(json.dumps(record),flush=True)
    summary={'status':'complete','identity':identity,'records':records,'new_acquisition_calls':0,'limitations':['One matched unfamiliar request; not a general transfer guarantee.','The genuine procedural lesson was acquired earlier with Groq, then retained or removed in matched Groq conditions. This is cross-revision source reuse, not fresh acquisition.','The only context intervention is lesson retention; source answers, sessions and traces are removed from both conditions.','Same synthetic new documents, persistent fault, scope, prompt and budgets; original source failure/success proof is retained.']};save(folder/'summary.json',summary);print(json.dumps(summary,indent=2),flush=True);return 0

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--execute',action='store_true');p.add_argument('--worker',action='store_true');a=p.parse_args()
    if a.worker:return worker()
    print(json.dumps({'model':'groq/openai/gpt-oss-120b','conditions':['without_lesson','with_lesson'],'new_acquisition_calls':0,'executes':a.execute}),flush=True)
    if not a.execute:return 0
    sys.path.insert(0,str(TARGET));from vaidh.batch import batch_lock
    key=local_values().get('GROQ_API_KEY','')
    if not key:raise SystemExit('Missing local Groq key.')
    env=os.environ.copy();env.update(GROQ_API_KEY=key,GROQ_TPM_LIMIT='8000',SENTENCE_TRANSFORMERS_HOME=str(ROOT/'.runtime/model-cache'),OMP_NUM_THREADS='2',MKL_NUM_THREADS='2')
    with batch_lock(ROOT/'.runtime/current-candidate-execution.lock'):
        return subprocess.run([str(ROOT/'.runtime/vector-venv/Scripts/python.exe'),'-X','utf8',str(Path(__file__).resolve()),'--worker'],cwd=TARGET,env=env).returncode
if __name__=='__main__':raise SystemExit(main())
