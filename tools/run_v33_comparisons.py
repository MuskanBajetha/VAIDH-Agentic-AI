"""Coordinate independent provider studies under one global execution lock."""
import argparse,datetime,json,os,subprocess,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from tools.openrouter_run import local_values
from vaidh.batch import batch_lock

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--execute',action='store_true');a=p.parse_args()
 if not a.execute:print('Plan: Google/v33 fixed36common comparison and Groq/v33 isolated quotation pilot, separate fixtures/providers.');return 0
 values=local_values();python=ROOT/'.runtime/vector-venv/Scripts/python.exe';jobs=[('google_common',['tools/google_study.py','--candidate','candidate-google-grounded-v33','--group','common','--worker'],'candidate-google-grounded-v33','GOOGLE_API_KEY'),('groq_quotes',['tools/validate_groq_quotes.py','--worker'],'candidate-groq-quotes-v33','GROQ_API_KEY')];path=ROOT/'.runtime/v33-comparison-state.json'
 with batch_lock(ROOT/'.runtime/current-candidate-execution.lock'):
  for f in (ROOT/'.runtime').glob('candidate-*/results/batches/*/manifest.json'):
   if json.loads(f.read_text()).get('status')=='running':raise SystemExit('A batch already runs; inspect it first.')
  state={'observed_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'status':'running','jobs':{},'note':'Different providers and fixtures; no scores or budgets merged; global lock blocks competing evaluation/packaging.'};handles=[];running={}
  try:
   for name,args,candidate,key_name in jobs:
    if not values.get(key_name):raise SystemExit('Missing local '+key_name)
    env=os.environ.copy();env.update({key_name:values[key_name],'LLM_WORKER_TIMEOUT_SECONDS':'420','SENTENCE_TRANSFORMERS_HOME':str(ROOT/'.runtime/model-cache'),'OMP_NUM_THREADS':'2','MKL_NUM_THREADS':'2','GOOGLE_MIN_INTERVAL_SECONDS':'6'})
    log=(ROOT/'.runtime'/('v33-'+name+'.log')).open('a',encoding='utf-8');handles.append(log);process=subprocess.Popen([str(python),'-X','utf8',*[str(ROOT/args[0]),*args[1:]]],cwd=ROOT/'.runtime'/candidate,env=env,stdout=log,stderr=subprocess.STDOUT,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0));running[name]=process;state['jobs'][name]={'pid':process.pid,'status':'running','log':str(log.name),'candidate':candidate};path.write_text(json.dumps(state,indent=2),encoding='utf-8');print('START '+name,flush=True)
   while running:
    for name,process in list(running.items()):
     rc=process.poll()
     if rc is not None:state['jobs'][name].update(status='finished' if rc==0 else 'requires_inspection',exit_code=rc);del running[name];path.write_text(json.dumps(state,indent=2),encoding='utf-8');print('END '+name+' exit='+str(rc),flush=True)
    if running:time.sleep(2)
   state['status']='finished';state['observed_at']=datetime.datetime.now(datetime.timezone.utc).isoformat();path.write_text(json.dumps(state,indent=2),encoding='utf-8');return 0
  finally:
   for log in handles:log.close()
if __name__=='__main__':raise SystemExit(main())
