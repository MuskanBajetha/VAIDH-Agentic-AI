"""Pinned proposed-only Groq benchmark; not a matched baseline comparison."""
import argparse,json,sys,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];TARGET=ROOT/'.runtime/candidate-groq-session-v36'
def worker():
 sys.path.insert(0,str(TARGET))
 from vaidh.config import settings,RESULTS
 from vaidh.batch import Batch,BatchPaused,batch_lock,fingerprint
 from run_all import export_summary
 import experiments
 cfg=settings();assert cfg['provider']=='groq' and cfg['model']=='openai/gpt-oss-120b';identity={'provider':'groq','model':cfg['model'],'fingerprint':fingerprint(),'context_chars':1000,'output_cap':2048,'worker_timeout_seconds':420,'orchestrator_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'approaches':['proposed'],'planned_units':18,'repair_gate':'C03 first; stop after its completed failure if the ingestion repair does not pass','label':'known-case proposed-only development, no current Groq baseline or unseen claim'}
 with batch_lock(RESULTS/'batches/active.lock'):
  batch=Batch(RESULTS/'batches/groq-proposed-v36',identity,wait=False);experiments.BATCH=batch;batch.state['status']='running';batch.save()
  def execute():
   _,gate=experiments.one('common','T5','proposed',experiments.CASES['C03'],orchestration='adaptive',memory='evidence',prompt='manual',context_chars=1000)
   if not gate['passed']:raise SystemExit('C03 repair gate failed; completed FAIL is preserved, no unchanged retry.')
   for cid,c in experiments.CASES.items():
    if cid!='C03':experiments.one('common','T5','proposed',c,orchestration='adaptive',memory='evidence',prompt='manual',context_chars=1000)
   for cid in ('C10','C12'):
    for trial in range(1,4):experiments.one('common-repeat','T5','proposed',experiments.CASES[cid],trial,orchestration='adaptive',memory='evidence',prompt='manual',context_chars=1000)
  try:
   batch.group('common-proposed',execute);batch.state['status']='complete';batch.save();print(json.dumps(export_summary(batch),indent=2),flush=True);return 0
  except (BatchPaused,SystemExit,KeyboardInterrupt) as exc:
   batch.state['status']='paused';batch.save();export_summary(batch);print('Checkpoint paused: '+str(exc),flush=True);return 2
  except BaseException:
   batch.state['status']='paused';batch.save();export_summary(batch);raise

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--worker',action='store_true');a=p.parse_args()
 if a.worker:return worker()
 print('Plan only:18proposed Groq units including fixed C10/C12 repeats; execute only through the coordinated validator.');return 0
if __name__=='__main__':raise SystemExit(main())
