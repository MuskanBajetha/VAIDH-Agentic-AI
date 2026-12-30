"""Matched lesson-retention transfer study on Google; original acquisition is preserved."""
import argparse,hashlib,json,os,sqlite3,subprocess,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
_selector=argparse.ArgumentParser(add_help=False);_selector.add_argument('--candidate',choices=('candidate-google-native-v16','candidate-google31-native-v17','candidate-continuous-quotes-v21','candidate-resource-contract-v22','candidate-transport-resilience-v23','candidate-discovery-previews-v24','candidate-google35-release-v25','candidate-citation-routing-v26','candidate-outcome-contract-v27'),default='candidate-google-native-v16');_selected,_=_selector.parse_known_args();TARGET=ROOT/'.runtime'/_selected.candidate
sys.path.insert(0,str(ROOT))
from tools.openrouter_run import local_values
from tools.experience_transfer import source_run,transfer_fixture,GOAL

def worker():
    sys.path.insert(0,str(TARGET))
    from vaidh.store import Store
    from vaidh.runner import child,normal_result,save
    from vaidh.batch import fingerprint,result_issue
    folder=TARGET/'results/experience-transfer'/({'candidate-google-native-v16':'google-retention-v16','candidate-google31-native-v17':'google31-retention-v17','candidate-google35-release-v25':'google35-retention-v25','candidate-citation-routing-v26':'google35-retention-v26','candidate-outcome-contract-v27':'google35-retention-v27'}.get(TARGET.name,'google31-retention-'+TARGET.name.rsplit('-',1)[-1]));folder.mkdir(parents=True,exist_ok=True)
    source_path,source_result=source_run()
    identity={'engine_fingerprint':fingerprint(),'model':('google/gemini-3.5-flash-lite' if TARGET.name in ('candidate-google-native-v16','candidate-google35-release-v25','candidate-citation-routing-v26','candidate-outcome-contract-v27') else 'google/gemini-3.1-flash-lite'),'source_acquisition':str(source_path.relative_to(ROOT)),'source_result_sha256':hashlib.sha256(source_path.read_bytes()).hexdigest(),'source_acquisition_model':source_result['usage']['model'],'conditions':['without_lesson','with_lesson'],'goal':GOAL,'max_calls':6,'max_tools':8,'temperature':0.1}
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
        config={'orchestration':'single','memory':'evidence','prompt':'manual','max_calls':6,'max_tools':8,'temperature':0.1,'max_output':4096,'available':['search_documents','list_documents','read_document']}
        save(attempt/'input.json',{'goal':GOAL,'initial_state':state});save(attempt/'config.json',config);started=time.monotonic()
        try:rc=child(store,attempt,GOAL,config);result=normal_result(store,started)
        finally:store.close()
        result.update(run_path=str(attempt),worker_exit_code=rc);save(attempt/'result.json',result)
        issue=result_issue(result)
        if issue:save(attempt/'assessment.json',{'attempt_status':'infrastructure_blocked','kind':issue.kind,'detail':str(issue),'scored':False});return 2
        trace=result['trace'];context=next((t.get('selected',{}) for t in trace if t.get('event')=='context_selected'),{});tools=[t for t in trace if t.get('event')=='tool_start'];facts=result.get('facts',{})
        record={'condition':condition,'answer_correct':facts.get('responsible')=='Isha' and facts.get('due')=='2028-10-14','source_cited':'transfer-note-07' in result.get('evidence_ids',[]),'initial_lesson_selected':bool(context.get('lessons')),'first_tool':tools[0].get('tool') if tools else None,'failed_searches':sum(t.get('event')=='tool_end' and t.get('tool')=='search_documents' and t.get('status')=='error' for t in trace),'committed_effects':len(result['state'].get('ledger',[])),'usage':result['usage'],'worker_exit_code':rc,'run_path':str(attempt)}
        save(cached,record);save(attempt/'assessment.json',{'attempt_status':'completed','metrics':record});records.append(record);print(json.dumps(record),flush=True)
    summary={'status':'complete','identity':identity,'records':records,'new_acquisition_calls':0,'limitations':['One matched unfamiliar request; not a general transfer guarantee.','The genuine procedural lesson was acquired earlier with Groq, then retained or removed in matched Google conditions. This is cross-model source reuse, not fresh Google acquisition.','The only context intervention is lesson retention; source answers, sessions and traces are removed from both conditions.','Same synthetic new documents, persistent fault, scope, prompt and budgets; original source failure/success proof is retained.']};save(folder/'summary.json',summary);print(json.dumps(summary,indent=2),flush=True);return 0

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--candidate',choices=('candidate-google-native-v16','candidate-google31-native-v17','candidate-continuous-quotes-v21','candidate-resource-contract-v22','candidate-transport-resilience-v23','candidate-discovery-previews-v24','candidate-google35-release-v25','candidate-citation-routing-v26','candidate-outcome-contract-v27'),default=_selected.candidate);p.add_argument('--execute',action='store_true');p.add_argument('--worker',action='store_true');a=p.parse_args()
    if a.worker:return worker()
    print(json.dumps({'model':('google/gemini-3.5-flash-lite' if TARGET.name in ('candidate-google-native-v16','candidate-google35-release-v25','candidate-citation-routing-v26','candidate-outcome-contract-v27') else 'google/gemini-3.1-flash-lite'),'conditions':['without_lesson','with_lesson'],'new_acquisition_calls':0,'executes':a.execute}),flush=True)
    if not a.execute:return 0
    sys.path.insert(0,str(TARGET));from vaidh.batch import batch_lock
    key=local_values().get('GOOGLE_API_KEY','')
    if not key:raise SystemExit('Missing local Google key.')
    env=os.environ.copy();env.update(GOOGLE_API_KEY=key,GOOGLE_MIN_INTERVAL_SECONDS='6',SENTENCE_TRANSFORMERS_HOME=str(ROOT/'.runtime/model-cache'),OMP_NUM_THREADS='2',MKL_NUM_THREADS='2')
    with batch_lock(ROOT/'.runtime/current-candidate-execution.lock'):
        return subprocess.run([str(next((path for path in (ROOT/'.runtime/vector-venv/Scripts/python.exe',ROOT/'drdoom/Scripts/python.exe') if path.exists()),Path(sys.executable))),'-X','utf8',str(Path(__file__).resolve()),'--worker','--candidate',a.candidate],cwd=TARGET,env=env).returncode
if __name__=='__main__':raise SystemExit(main())
