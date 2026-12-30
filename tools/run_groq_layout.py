"""Run the new layout pilot and its predeclared proposed-only benchmark gate."""
import argparse,json,os,subprocess,sys,datetime
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from tools.openrouter_run import local_values
from vaidh.batch import batch_lock

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--execute',action='store_true');a=p.parse_args()
 if not a.execute:print('Plan: fresh v35 source-integrity pilot, then18fixed proposed units only if the pilot passes. No new baseline/matched gain claim.');return 0
 key=local_values().get('GROQ_API_KEY','')
 if not key:raise SystemExit('Missing local Groq key.')
 target=ROOT/'.runtime/candidate-groq-layout-v35';env=os.environ.copy();env.update(GROQ_API_KEY=key,LLM_WORKER_TIMEOUT_SECONDS='420',SENTENCE_TRANSFORMERS_HOME=str(ROOT/'.runtime/model-cache'),OMP_NUM_THREADS='2',MKL_NUM_THREADS='2');python=ROOT/'.runtime/vector-venv/Scripts/python.exe';path=ROOT/'.runtime/groq-v35-validation-state.json';state={'status':'running','jobs':{},'observed_at':datetime.datetime.now(datetime.timezone.utc).isoformat()}
 with batch_lock(ROOT/'.runtime/current-candidate-execution.lock'):
  for name,script in [('quote_pilot','tools/validate_groq_layout.py'),('proposed_benchmark','tools/groq_study_v35.py')]:
   if name=='proposed_benchmark':
    f=target/'results/quotes-validation/BRIEF/assessment.json'
    if not f.exists() or not json.loads(f.read_text()).get('passed_source_integrity_pilot'):state.update(status='pilot_gate_not_met');path.write_text(json.dumps(state,indent=2),encoding='utf-8');print('STOP pilot gate not met; preserve the result.',flush=True);return 2
   state['current']=name;path.write_text(json.dumps(state,indent=2),encoding='utf-8');print('START '+name,flush=True)
   with (ROOT/'.runtime'/('groq-v35-'+name+'.log')).open('a',encoding='utf-8') as log:rc=subprocess.run([str(python),'-X','utf8',str(ROOT/script),'--worker'],cwd=target,env=env,stdout=log,stderr=subprocess.STDOUT).returncode
   state['jobs'][name]={'exit_code':rc};path.write_text(json.dumps(state,indent=2),encoding='utf-8');print('END '+name+' exit='+str(rc),flush=True)
   if rc:state['status']='checkpoint_requires_inspection';path.write_text(json.dumps(state,indent=2),encoding='utf-8');return rc
  state.update(status='finished',current=None,observed_at=datetime.datetime.now(datetime.timezone.utc).isoformat());path.write_text(json.dumps(state,indent=2),encoding='utf-8');return 0
if __name__=='__main__':raise SystemExit(main())
