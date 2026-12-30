"""Pinned Groq known-case development checks, separate from frozen comparisons."""
import argparse,json,os,subprocess,sys,time,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];selector=argparse.ArgumentParser(add_help=False);selector.add_argument('--candidate',choices=('candidate-groq-literal-v28','candidate-groq-schema-v29','candidate-groq-routing-v30'),default='candidate-groq-routing-v30');selected,_=selector.parse_known_args();TARGET=ROOT/'.runtime'/selected.candidate;sys.path.insert(0,str(ROOT))
from tools.openrouter_run import local_values
CASES=('C02','C11','C06') if TARGET.name=='candidate-groq-literal-v28' else ('C06','C11','C10') if TARGET.name=='candidate-groq-routing-v30' else ('C11','C06')
def worker():
 sys.path.insert(0,str(TARGET))
 from vaidh.runner import common,save,load_story,child,normal_result
 from vaidh.evaluation import evaluate_common
 from vaidh.batch import fingerprint,result_issue
 from vaidh.store import Store
 import experiments
 base=TARGET/'results/resume-validation';base.mkdir(parents=True,exist_ok=True)
 protocol={'provider':'groq','model':'openai/gpt-oss-120b','fingerprint':fingerprint(),'common_cases':list(CASES),'requested_context_chars':10000,'effective_groq_context_cap':4000 if TARGET.name=='candidate-groq-routing-v30' else None,'effective_groq_output_cap':2048 if TARGET.name=='candidate-groq-routing-v30' else None,'temperature':0.1,'orchestration':'adaptive','memory':'evidence','prompt':'manual','citation_request':'S03 from actual v25 E03 prefix','label':'known-case development; new provider and two declared changes, no isolated causal gain claim','preserve_completed_failures':True}
 f=base/'protocol.json'
 if f.exists():assert json.loads(f.read_text())==protocol
 else:save(f,protocol)
 rows=[]
 for cid in CASES:
  folder=base/cid
  if (folder/'result.json').exists():
   result=json.loads((folder/'result.json').read_text(encoding='utf-8'));assessment=json.loads((folder/'assessment.json').read_text());print('PRESERVED '+cid,flush=True)
  else:
   folder.mkdir(exist_ok=True);result=common(experiments.CASES[cid],folder=folder,context_chars=10000);assessment=evaluate_common(experiments.CASES[cid],result,experiments.LABELS.get(cid));assessment['attempt_status']='infrastructure_blocked' if result_issue(result) else 'completed';save(folder/'assessment.json',assessment)
  row={'case':cid,'passed':assessment['passed'],'outcome':result.get('outcome'),'usage':result.get('usage'),'attempt_status':assessment['attempt_status']};rows.append(row);save(base/'summary.json',{'protocol':protocol,'rows':rows});print(json.dumps(row),flush=True)
  if result_issue(result):return 2
 folder=base/'S03'
 if not (folder/'result.json').exists():
  folder.mkdir(exist_ok=True);source=next((ROOT/'.runtime/candidate-google35-release-v25/results/workflow').glob('adaptive-story*/event-E03.json'));initial=json.loads(source.read_text(encoding='utf-8'));_,people,_,requests,_=load_story();request=requests['S03'];initial.update(actor=people[request['actor_id']],trace=[],result={});save(folder/'input.json',{'request':request,'source_prefix_sha256':hashlib.sha256(source.read_bytes()).hexdigest()});store=Store(folder/'state.sqlite3',initial);started=time.monotonic()
  try:rc=child(store,folder,request['text'],{'max_calls':6,'max_tools':12,'context_chars':10000,'max_output':3072},{k:v for k,v in request.items() if k!='text'});result=normal_result(store,started)
  finally:store.close()
  result.update(worker_exit_code=rc,run_path=str(folder));save(folder/'result.json',result)
 else:result=json.loads((folder/'result.json').read_text(encoding='utf-8'))
 assessment={'case':'S03','outcome':result.get('outcome'),'claims':len(result.get('claims',[])),'exact_claims':sum(c.get('exact_source_match') is True for c in result.get('claims',[])),'supplied_source_read':any(t.get('event')=='tool_start' and t.get('tool')=='read_court' for t in result.get('trace',[])),'usage':result.get('usage'),'human_legal_review':False,'attempt_status':'infrastructure_blocked' if result_issue(result) else 'completed'};save(folder/'assessment.json',assessment);rows.append(assessment);save(base/'summary.json',{'protocol':protocol,'rows':rows});print(json.dumps(assessment),flush=True);return 2 if result_issue(result) else 0

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--candidate',choices=('candidate-groq-literal-v28','candidate-groq-schema-v29','candidate-groq-routing-v30'),default=selected.candidate);p.add_argument('--execute',action='store_true');p.add_argument('--worker',action='store_true');a=p.parse_args()
 if a.worker:return worker()
 if not a.execute:print('Plan: C02, C11, C06, S03; pinned Groq120B; credentials never copied.');return 0
 key=local_values().get('GROQ_API_KEY','')
 if not key:raise SystemExit('Missing local Groq key.')
 sys.path.insert(0,str(TARGET));from vaidh.batch import batch_lock
 env=os.environ.copy();env.update(GROQ_API_KEY=key,SENTENCE_TRANSFORMERS_HOME=str(ROOT/'.runtime/model-cache'),OMP_NUM_THREADS='2',MKL_NUM_THREADS='2')
 with batch_lock(ROOT/'.runtime/current-candidate-execution.lock'):
  return subprocess.run([str(ROOT/'.runtime/vector-venv/Scripts/python.exe'),'-X','utf8',str(Path(__file__).resolve()),'--worker','--candidate',selected.candidate],cwd=TARGET,env=env).returncode
if __name__=='__main__':raise SystemExit(main())
