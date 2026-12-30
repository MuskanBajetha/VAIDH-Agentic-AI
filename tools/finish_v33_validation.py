"""Queue dependent validation after the current frozen comparison, without duplicate runs."""
import argparse,datetime,json,os,subprocess,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from tools.openrouter_run import local_values
from vaidh.batch import batch_lock,BatchPaused
JOBS=[('groq_flat_quotes','candidate-groq-flat-v34','GROQ_API_KEY',['tools/validate_groq_flat.py','--worker']),('google_story','candidate-google-grounded-v33','GOOGLE_API_KEY',['tools/validate_action_contract.py','--candidate','candidate-google-grounded-v33','--mode','story','--worker']),('google_R02','candidate-google-grounded-v33','GOOGLE_API_KEY',['tools/validate_research_stages.py','--candidate','candidate-google-grounded-v33','--question','R02','--worker']),('google_R03','candidate-google-grounded-v33','GOOGLE_API_KEY',['tools/validate_research_stages.py','--candidate','candidate-google-grounded-v33','--question','R03','--worker'])]
def work():
 values=local_values();path=ROOT/'.runtime/v33-followup-state.json';state=json.loads(path.read_text()) if path.exists() else {'status':'running','jobs':{}};python=ROOT/'.runtime/vector-venv/Scripts/python.exe'
 manifest=ROOT/'.runtime/candidate-google-grounded-v33/results/batches/development-continuation-v33/manifest.json'
 if not manifest.exists() or json.loads(manifest.read_text())['status']!='complete':raise SystemExit('Google common batch has not completed; inspect its checkpoint before follow-up.')
 benchmark=None;benchmark_log=None
 for name,candidate,key_name,args in JOBS:
  if name in state['jobs']:print('PRESERVED '+name,flush=True);continue
  if not values.get(key_name):raise SystemExit('Missing local '+key_name)
  state.update(status='running',current=name,observed_at=datetime.datetime.now(datetime.timezone.utc).isoformat());path.write_text(json.dumps(state,indent=2),encoding='utf-8');print('START '+name,flush=True)
  env=os.environ.copy();env.update({key_name:values[key_name],'LLM_WORKER_TIMEOUT_SECONDS':'420','SENTENCE_TRANSFORMERS_HOME':str(ROOT/'.runtime/model-cache'),'OMP_NUM_THREADS':'2','MKL_NUM_THREADS':'2','GOOGLE_MIN_INTERVAL_SECONDS':'6'})
  with (ROOT/'.runtime'/('v33-followup-'+name+'.log')).open('a',encoding='utf-8') as log:rc=subprocess.run([str(python),'-X','utf8',str(ROOT/args[0]),*args[1:]],cwd=ROOT/'.runtime'/candidate,env=env,stdout=log,stderr=subprocess.STDOUT).returncode
  state['jobs'][name]={'exit_code':rc};path.write_text(json.dumps(state,indent=2),encoding='utf-8');print('END '+name+' exit='+str(rc),flush=True)
  if name=='groq_flat_quotes' and rc==0:
   assessed=ROOT/'.runtime/candidate-groq-flat-v34/results/quotes-validation/BRIEF/assessment.json'
   if assessed.exists() and json.loads(assessed.read_text()).get('passed_source_integrity_pilot'):
    benchmark_log=(ROOT/'.runtime/v34-groq-benchmark.log').open('a',encoding='utf-8');groq_env=os.environ.copy();groq_env.update(GROQ_API_KEY=values['GROQ_API_KEY'],LLM_WORKER_TIMEOUT_SECONDS='420',SENTENCE_TRANSFORMERS_HOME=str(ROOT/'.runtime/model-cache'),OMP_NUM_THREADS='2',MKL_NUM_THREADS='2')
    benchmark=subprocess.Popen([str(python),'-X','utf8',str(ROOT/'tools/groq_study.py'),'--worker'],cwd=ROOT/'.runtime/candidate-groq-flat-v34',env=groq_env,stdout=benchmark_log,stderr=subprocess.STDOUT,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0));state['jobs']['groq_proposed_benchmark']={'status':'running','pid':benchmark.pid};path.write_text(json.dumps(state,indent=2),encoding='utf-8');print('START groq_proposed_benchmark in independent provider workspace',flush=True)
  # A rejected Groq compatibility probe must not block independent Google validation.
  if rc and name!='groq_flat_quotes':state['status']='requires_inspection';path.write_text(json.dumps(state,indent=2),encoding='utf-8');break
 if benchmark is not None:
  code=benchmark.wait();benchmark_log.close();state['jobs']['groq_proposed_benchmark'].update(status='finished' if code==0 else 'requires_inspection',exit_code=code);print('END groq_proposed_benchmark exit='+str(code),flush=True)
 state.update(status='finished',current=None,observed_at=datetime.datetime.now(datetime.timezone.utc).isoformat());path.write_text(json.dumps(state,indent=2),encoding='utf-8');return 0

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--execute',action='store_true');a=p.parse_args()
 if not a.execute:print('Plan: wait for current comparison, then Groq quotation check and Google story/R02/R03.');return 0
 waiting=False
 while True:
  try:
   with batch_lock(ROOT/'.runtime/current-candidate-execution.lock'):return work()
  except BatchPaused:
   if not waiting:print('WAIT current comparison holds execution lock',flush=True);waiting=True
   time.sleep(5)
if __name__=='__main__':raise SystemExit(main())
