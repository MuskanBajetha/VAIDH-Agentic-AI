"""Known-case live citation check using an actual pre-S03 prefix; no future answers."""
import argparse,hashlib,json,os,subprocess,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];TARGET=ROOT/'.runtime/candidate-citation-routing-v26';sys.path.insert(0,str(ROOT))
from tools.openrouter_run import local_values

def worker():
 sys.path.insert(0,str(TARGET))
 from vaidh.runner import load_story,child,normal_result,save
 from vaidh.store import Store
 from vaidh.batch import fingerprint,result_issue
 folder=TARGET/'results/citation-routing-validation';folder.mkdir(parents=True,exist_ok=True)
 if (folder/'result.json').exists():raise SystemExit('Preserve completed citation validation; no repeat.')
 source=next((ROOT/'.runtime/candidate-google35-release-v25/results/workflow').glob('adaptive-story*/event-E03.json'));initial=json.loads(source.read_text(encoding='utf-8'));_,people,_,requests,_=load_story();request=requests['S03'];initial.update(actor=people[request['actor_id']],trace=[],result={})
 identity={'fingerprint':fingerprint(),'provider':'google','model':'gemini-3.5-flash-lite','source_prefix_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'request':'S03','label':'known-case post-observation citation-routing validation; no unseen claim'};save(folder/'identity.json',identity);save(folder/'input.json',{'request':request,'initial_state':initial});store=Store(folder/'state.sqlite3',initial);started=time.monotonic()
 try:rc=child(store,folder,request['text'],{'max_calls':8,'max_tools':16,'context_chars':12000,'max_output':4096},{k:v for k,v in request.items() if k!='text'});result=normal_result(store,started)
 finally:store.close()
 result.update(run_path=str(folder),worker_exit_code=rc);save(folder/'result.json',result);issue=result_issue(result);offered=request['cited_evidence'][0]['document_id'];reads=[t for t in result['trace'] if t.get('event')=='tool_start' and t.get('tool')=='read_court'];assessment={'attempt_status':'infrastructure_blocked' if issue else 'completed','supplied_source_read':any(t.get('args',{}).get('document_id')==offered for t in reads),'first_tool':next((t.get('tool') for t in result['trace'] if t.get('event')=='tool_start'),None),'substantive_evidence_linked_result':len(result.get('answer',''))>100 and bool(result.get('evidence_ids')),'outcome':result.get('outcome'),'claims':len(result.get('claims',[])),'exact_claims':sum(c.get('exact_source_match') is True for c in result.get('claims',[])),'usage':result.get('usage'),'human_legal_review':False};save(folder/'assessment.json',assessment);print(json.dumps(assessment,indent=2),flush=True);return 2 if issue else 0

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--execute',action='store_true');p.add_argument('--worker',action='store_true');a=p.parse_args()
 if a.worker:return worker()
 print(json.dumps({'candidate':TARGET.name,'request':'S03','executes':a.execute,'credentials_written':False}),flush=True)
 if not a.execute:return 0
 sys.path.insert(0,str(TARGET));from vaidh.batch import batch_lock
 key=local_values().get('GOOGLE_API_KEY','')
 if not key:raise SystemExit('Missing local Google key.')
 env=os.environ.copy();env.update(GOOGLE_API_KEY=key,GOOGLE_MIN_INTERVAL_SECONDS='6',SENTENCE_TRANSFORMERS_HOME=str(ROOT/'.runtime/model-cache'),OMP_NUM_THREADS='2',MKL_NUM_THREADS='2');interpreter=next((p for p in (ROOT/'.runtime/vector-venv/Scripts/python.exe',ROOT/'drdoom/Scripts/python.exe') if p.exists()),Path(sys.executable))
 with batch_lock(ROOT/'.runtime/current-candidate-execution.lock'):return subprocess.run([str(interpreter),'-X','utf8',str(Path(__file__).resolve()),'--worker'],cwd=TARGET,env=env).returncode
if __name__=='__main__':raise SystemExit(main())
