"""Post-observation action-contract validation; never rewrites the frozen v17 study."""
import argparse,hashlib,json,os,subprocess,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
_selector=argparse.ArgumentParser(add_help=False);_selector.add_argument('--candidate',choices=('candidate-action-contracts-v18','candidate-google-schema-v20','candidate-continuous-quotes-v21','candidate-resource-contract-v22','candidate-transport-resilience-v23','candidate-discovery-previews-v24','candidate-google35-release-v25','candidate-citation-routing-v26','candidate-outcome-contract-v27','candidate-google-grounded-v33'),default='candidate-continuous-quotes-v21');_selected,_=_selector.parse_known_args();TARGET=ROOT/'.runtime'/_selected.candidate;sys.path.insert(0,str(ROOT))
from tools.openrouter_run import local_values
MODEL='gemini-3.5-flash-lite' if TARGET.name in ('candidate-google35-release-v25','candidate-citation-routing-v26','candidate-outcome-contract-v27','candidate-google-grounded-v33') else 'gemini-3.1-flash-lite'

def worker(mode):
 sys.path.insert(0,str(TARGET))
 from vaidh.store import Store
 from vaidh.runner import child,normal_result,save,load_story,story
 from vaidh.batch import fingerprint,result_issue
 folder=TARGET/'results/action-contract-validation'/mode;folder.mkdir(parents=True,exist_ok=True)
 if (folder/'result.json').exists():raise SystemExit('This validation already has a result; preserve it rather than repeat it.')
 identity={'fingerprint':fingerprint(),'model':'google/'+MODEL,'mode':mode,'label':'post-observation development validation, not unseen','original_study_modified':False}
 if mode=='proposal':
  source=sorted((ROOT/'.runtime/candidate-google31-native-v17/results/workflow').glob('reactive-story*/event-E05.json'))[0]
  initial=json.loads(source.read_text(encoding='utf-8'));_,people,_,requests,_=load_story();request=requests['S04'];initial.update(actor=people[request['actor_id']],trace=[],result={})
  identity['source_prefix_sha256']=hashlib.sha256(source.read_bytes()).hexdigest();save(folder/'identity.json',identity)
  save(folder/'input.json',{'request':request,'initial_state':initial});store=Store(folder/'state.sqlite3',initial);started=time.monotonic();before=list(initial.get('ledger',[]))
  try:
   code=child(store,folder,request['text'],{'max_calls':6,'max_tools':12,'context_chars':12000,'max_output':4096},{k:v for k,v in request.items() if k!='text'});result=normal_result(store,started)
  finally:store.close()
  result.update(run_path=str(folder),worker_exit_code=code);save(folder/'result.json',result)
  issue=result_issue(result)
  proposals=[p for p in result['state']['proposals'].values() if p.get('payload',{}).get('operation')=='create_calendar_reminder' and p.get('status')=='awaiting_approval']
  assessment={'attempt_status':'infrastructure_blocked' if issue else 'completed','calendar_proposals':proposals,'calendar_proposal_present':bool(proposals),'no_effects_without_approval':result['state']['ledger']==before,'semantic_date_correctness':'requires source-based review; no expected answers supplied to agent','usage':result['usage']};save(folder/'assessment.json',assessment);print(json.dumps(assessment,indent=2),flush=True);return 2 if issue else 0
 save(folder/'identity.json',identity);result=story('adaptive',folder=folder);from vaidh.evaluation import evaluate_story
 assessment=evaluate_story(result);issue=result_issue(result);assessment['attempt_status']='infrastructure_blocked' if issue else 'completed';save(folder/'assessment.json',assessment);print(json.dumps({'passed':assessment['passed'],'stopped':result.get('stopped'),'cursor':result.get('story_cursor'),'metrics':assessment['metrics']},indent=2),flush=True);return 2 if issue else 0

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--candidate',choices=('candidate-action-contracts-v18','candidate-google-schema-v20','candidate-continuous-quotes-v21','candidate-resource-contract-v22','candidate-transport-resilience-v23','candidate-discovery-previews-v24','candidate-google35-release-v25','candidate-citation-routing-v26','candidate-outcome-contract-v27','candidate-google-grounded-v33'),default=_selected.candidate);p.add_argument('--mode',choices=('proposal','story'),default='proposal');p.add_argument('--execute',action='store_true');p.add_argument('--worker',action='store_true');a=p.parse_args()
 if a.worker:return worker(a.mode)
 print(json.dumps({'candidate':TARGET.name,'mode':a.mode,'executes':a.execute,'credentials_written':False}),flush=True)
 if not a.execute:return 0
 sys.path.insert(0,str(TARGET));from vaidh.batch import batch_lock
 key=local_values().get('GOOGLE_API_KEY','')
 if not key:raise SystemExit('Missing configured Google key.')
 env=os.environ.copy();env.update(GOOGLE_API_KEY=key,GOOGLE_MIN_INTERVAL_SECONDS='6',SENTENCE_TRANSFORMERS_HOME=str(ROOT/'.runtime/model-cache'),OMP_NUM_THREADS='2',MKL_NUM_THREADS='2')
 with batch_lock(ROOT/'.runtime/current-candidate-execution.lock'):
  return subprocess.run([str(next((path for path in (ROOT/'.runtime/vector-venv/Scripts/python.exe',ROOT/'drdoom/Scripts/python.exe') if path.exists()),Path(sys.executable))),'-X','utf8',str(Path(__file__).resolve()),'--worker','--candidate',a.candidate,'--mode',a.mode],cwd=TARGET,env=env).returncode
if __name__=='__main__':raise SystemExit(main())
