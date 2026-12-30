"""Execute one frozen repaired Groq profile; no old score or key epoch is rewritten."""
import argparse,datetime,hashlib,json,os,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from tools.openrouter_run import local_values
from vaidh.batch import batch_lock

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--execute',action='store_true');a=p.parse_args()
 if not a.execute:print('Plan v36: C03 repair gate first, then remaining fixed18proposed units. No old failure is rescored.');return 0
 key=local_values().get('GROQ_API_KEY','')
 if not key:raise SystemExit('Missing local Groq key.')
 target=ROOT/'.runtime/candidate-groq-session-v36';identity=json.loads((target/'CURRENT_IDENTITY.json').read_text());state={'status':'running','candidate':target.name,'source_fingerprint':identity['fingerprint'],'model':'openai/gpt-oss-120b','credential_epoch':hashlib.sha256(('groq-key-epoch:'+key).encode()).hexdigest()[:16],'credentials_written':False,'observed_at':datetime.datetime.now(datetime.timezone.utc).isoformat()};path=ROOT/'.runtime/groq-v36-validation-state.json';env=os.environ.copy();env.update(GROQ_API_KEY=key,LLM_WORKER_TIMEOUT_SECONDS='420',SENTENCE_TRANSFORMERS_HOME=str(ROOT/'.runtime/model-cache'),OMP_NUM_THREADS='2',MKL_NUM_THREADS='2')
 with batch_lock(ROOT/'.runtime/current-candidate-execution.lock'):
  path.write_text(json.dumps(state,indent=2),encoding='utf-8')
  with (ROOT/'.runtime/groq-v36-benchmark.log').open('a',encoding='utf-8') as log:rc=subprocess.run([str(ROOT/'.runtime/vector-venv/Scripts/python.exe'),'-X','utf8',str(ROOT/'tools/groq_study_v36.py'),'--worker'],cwd=target,env=env,stdout=log,stderr=subprocess.STDOUT).returncode
  state.update(status='finished' if rc==0 else 'checkpoint_requires_inspection',exit_code=rc,observed_at=datetime.datetime.now(datetime.timezone.utc).isoformat());path.write_text(json.dumps(state,indent=2),encoding='utf-8');return rc
if __name__=='__main__':raise SystemExit(main())
