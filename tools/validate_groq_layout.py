"""Final pinned Groq development protocol; original results remain untouched."""
import argparse,datetime,hashlib,json,os,subprocess,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];TARGET=ROOT/'.runtime/candidate-groq-layout-v35';sys.path.insert(0,str(ROOT))
from tools.openrouter_run import local_values

def worker():
 sys.path.insert(0,str(TARGET))
 from vaidh.runner import save,common,load_story,child,normal_result
 from vaidh.store import Store,base_state
 from vaidh.batch import fingerprint,result_issue
 from vaidh.evaluation import evaluate_common
 import experiments
 base=TARGET/'results/quotes-validation';base.mkdir(parents=True,exist_ok=True);identity=json.loads((TARGET/'ENGINE_CONFIGURATION.json').read_text());assert identity['fingerprint']==fingerprint();assert identity['provider']=='groq' and identity['model']=='openai/gpt-oss-120b'
 protocol={'identity':identity,'job_order':['BRIEF'],'label':'Known-case Groq development after observed-anchor quotation alignment only; rejected forced transport is absent; not unseen or a cross-provider matched benchmark','common_requested_context_chars':1000,'effective_context_cap':1000,'configuration_note':'Explicit reduced-history recovery after the larger Groq request was rejected413; original blocked results preserved','output_cap':2048,'worker_timeout_seconds':420,'temperature':0.1,'model_tool_limits':'unchanged supplied common limits; S03 six calls/twelve tools; BRIEF twelve calls/forty tools','script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'human_legal_review':False}
 path=base/'protocol.json'
 if path.exists():assert json.loads(path.read_text())==protocol
 else:save(path,protocol)
 def classify(result):
  trace=result.get('trace',[])
  if any(t.get('event')=='worker_timeout' for t in trace):return 'worker_timeout'
  if any('Request too large' in t.get('error_detail','') for t in trace):return 'request_size_blocked'
  if any('invalid JSON schema' in t.get('error_detail','') for t in trace):return 'provider_schema_rejected'
  issue=result_issue(result);return issue.kind if issue else 'completed'
 rows=[];started_all=time.monotonic()
 for name in protocol['job_order']:
  folder=base/name;folder.mkdir(exist_ok=True)
  if (folder/'result.json').exists():result=json.loads((folder/'result.json').read_text(encoding='utf-8'));assessment=json.loads((folder/'assessment.json').read_text());print('PRESERVED '+name,flush=True)
  elif name=='BRIEF':
   baseline=ROOT/'docs/evidence/groq-ui-live-smoke.json';goal=json.loads(baseline.read_text(encoding='utf-8'))['request'];initial,_,_,_,_=load_story();initial=base_state(initial);save(folder/'input.json',{'goal':goal,'baseline_result_sha256':hashlib.sha256(baseline.read_bytes()).hexdigest(),'label':'same original UI request on a fresh fixture; quotation alignment change with the original v31 JSON transport; single known fixture, no general reliability claim'});store=Store(folder/'state.sqlite3',initial);started=time.monotonic()
   try:rc=child(store,folder,goal,{'max_calls':12,'max_tools':40,'context_chars':4000,'max_output':2048});result=normal_result(store,started)
   finally:store.close()
   result.update(worker_exit_code=rc,run_path=str(folder));save(folder/'result.json',result);claims=result.get('claims',[]);state=result['state'];exact=sum(c.get('exact_source_match') is True for c in claims);no_effects=all(state[k]==initial[k] for k in ('ledger','outbox','calendar','tasks'));assessment={'outcome':result.get('outcome'),'substantive_answer':len(result.get('answer',''))>150,'claims':len(claims),'exact_claims':exact,'no_effects':no_effects,'local_layout_repairs':[t for t in result['trace'] if t.get('event')=='literal_layout_repaired'],'grounding_calls':sum(t.get('event')=='model_call' and t.get('purpose')=='claim_grounding' for t in result['trace']),'grounding_events':[t for t in result['trace'] if t.get('event') in ('claim_grounding_completed','claim_grounding_failed','claim_grounding_skipped')],'human_legal_review':False,'passed_source_integrity_pilot':result.get('outcome')=='success' and len(result.get('answer',''))>150 and bool(claims) and exact==len(claims) and no_effects,'attempt_status':classify(result)};save(folder/'assessment.json',assessment)
  elif name=='S03':
   source=next((ROOT/'.runtime/candidate-google35-release-v25/results/workflow').glob('adaptive-story*/event-E03.json'));initial=json.loads(source.read_text(encoding='utf-8'));_,people,_,requests,_=load_story();request=requests['S03'];initial.update(actor=people[request['actor_id']],trace=[],result={});save(folder/'input.json',{'request':request,'source_prefix_sha256':hashlib.sha256(source.read_bytes()).hexdigest()});store=Store(folder/'state.sqlite3',initial);started=time.monotonic()
   try:rc=child(store,folder,request['text'],{'max_calls':6,'max_tools':12,'context_chars':1000,'max_output':2048},{k:v for k,v in request.items() if k!='text'});result=normal_result(store,started)
   finally:store.close()
   result.update(worker_exit_code=rc,run_path=str(folder));save(folder/'result.json',result);claims=result.get('claims',[]);reads=[t for t in result.get('trace',[]) if t.get('event')=='tool_start' and t.get('tool')=='read_court'];offered=request['cited_evidence'][0]['document_id'];assessment={'outcome':result.get('outcome'),'supplied_source_read':any(t.get('args',{}).get('document_id')==offered for t in reads),'substantive_answer':len(result.get('answer',''))>100,'claims':len(claims),'exact_claims':sum(c.get('exact_source_match') is True for c in claims),'unsupported_source_explicitly_rejected':offered in result.get('rejected_evidence_ids',[]),'human_legal_review':False};assessment['attempt_status']=classify(result);save(folder/'assessment.json',assessment)
  else:
   case=experiments.CASES[name];result=common(case,folder=folder,context_chars=1000);assessment=evaluate_common(case,result,experiments.LABELS.get(name));assessment['attempt_status']=classify(result);save(folder/'assessment.json',assessment)
  row={'case':name,'assessment':assessment,'usage':result.get('usage')};rows.append(row);save(base/'summary.json',{'protocol':protocol,'rows':rows,'elapsed_seconds_including_pacing':round(time.monotonic()-started_all,3)});print(json.dumps({'case':name,'passed':assessment.get('passed'),'outcome':result.get('outcome'),'attempt_status':assessment['attempt_status'],'claims':assessment.get('claims'),'exact_claims':assessment.get('exact_claims'),'usage':result.get('usage')}),flush=True)
  if assessment['attempt_status']!='completed':return 2
 return 0

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--execute',action='store_true');p.add_argument('--worker',action='store_true');a=p.parse_args()
 if a.worker:return worker()
 if not a.execute:print('Plan S03, C06, C11 on pinned Groq120B/v31. No model calls.');return 0
 key=local_values().get('GROQ_API_KEY','')
 if not key:raise SystemExit('Missing local Groq key.')
 sys.path.insert(0,str(TARGET));from vaidh.batch import batch_lock
 env=os.environ.copy();env.update(GROQ_API_KEY=key,LLM_WORKER_TIMEOUT_SECONDS='420',SENTENCE_TRANSFORMERS_HOME=str(ROOT/'.runtime/model-cache'),OMP_NUM_THREADS='2',MKL_NUM_THREADS='2')
 with batch_lock(ROOT/'.runtime/current-candidate-execution.lock'):return subprocess.run([str(ROOT/'.runtime/vector-venv/Scripts/python.exe'),'-X','utf8',str(Path(__file__).resolve()),'--worker'],cwd=TARGET,env=env).returncode
if __name__=='__main__':raise SystemExit(main())
