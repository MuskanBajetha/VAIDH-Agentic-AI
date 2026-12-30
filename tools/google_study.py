"""Run checkpointed, separately identified studies on the available Google model.

Default is a local plan. Credentials enter only the child environment.
"""
import argparse,json,os,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
_selector=argparse.ArgumentParser(add_help=False);_selector.add_argument('--candidate',choices=('candidate-google-native-v16','candidate-google31-native-v17','candidate-action-contracts-v18','candidate-research-stages-v19','candidate-google-schema-v20','candidate-continuous-quotes-v21','candidate-resource-contract-v22','candidate-transport-resilience-v23','candidate-discovery-previews-v24','candidate-google35-release-v25','candidate-citation-routing-v26','candidate-outcome-contract-v27','candidate-google-grounded-v33'),default='candidate-google-native-v16');_selected,_=_selector.parse_known_args()
TARGET=ROOT/'.runtime'/_selected.candidate
sys.path.insert(0,str(ROOT))
from tools.openrouter_run import local_values
GROUPS=('smoke','common','investigation','workflow','prompt','ablation','budget')

def worker(group):
    sys.path.insert(0,str(TARGET))
    from vaidh.config import ROOT as ENGINE_ROOT,RESULTS,settings
    from vaidh.batch import Batch,BatchPaused,batch_lock,fingerprint
    from run_all import export_summary
    import experiments
    assert ENGINE_ROOT==TARGET
    cfg=settings();expected='gemini-3.5-flash-lite' if TARGET.name in ('candidate-google-native-v16','candidate-google35-release-v25','candidate-citation-routing-v26','candidate-outcome-contract-v27','candidate-google-grounded-v33') else 'gemini-3.1-flash-lite'
    assert cfg['provider']=='google' and cfg['model']==expected
    batch_name={'candidate-google-native-v16':'google-continuation-v16','candidate-google31-native-v17':'google31-continuation-v17'}.get(TARGET.name,'development-continuation-'+TARGET.name.rsplit('-',1)[-1])
    root=RESULTS/'batches'/batch_name
    identity={'provider':'google','model':cfg['model'],'fingerprint':fingerprint(),
              'local_embeddings':'1','google_min_interval_seconds':6,'label':'post-observation development continuation, not unseen evaluation'}
    with batch_lock(RESULTS/'batches/active.lock'):
        batch=Batch(root,identity,wait=False);experiments.BATCH=batch
        batch.state['status']='running';batch.save()
        try:
            selected=GROUPS if group=='remaining' else (group,)
            for name in selected:batch.group(name,experiments.GROUPS[name])
            batch.state['status']='complete';batch.save();print(json.dumps(export_summary(batch),indent=2),flush=True);return 0
        except (BatchPaused,SystemExit,KeyboardInterrupt) as exc:
            batch.state['status']='paused';batch.save();export_summary(batch);print('Checkpoint paused: '+str(exc),flush=True);return 2
        except BaseException:
            batch.state['status']='paused';batch.save();export_summary(batch);raise

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--candidate',choices=('candidate-google-native-v16','candidate-google31-native-v17','candidate-action-contracts-v18','candidate-research-stages-v19','candidate-google-schema-v20','candidate-continuous-quotes-v21','candidate-resource-contract-v22','candidate-transport-resilience-v23','candidate-discovery-previews-v24','candidate-google35-release-v25','candidate-citation-routing-v26','candidate-outcome-contract-v27','candidate-google-grounded-v33'),default=_selected.candidate);p.add_argument('--group',choices=(*GROUPS,'remaining'),default='smoke');p.add_argument('--execute',action='store_true');p.add_argument('--worker',action='store_true');a=p.parse_args()
    if a.worker:return worker(a.group)
    key=local_values().get('GOOGLE_API_KEY','')
    print(json.dumps({'candidate':TARGET.name,'provider':'google','model':('gemini-3.5-flash-lite' if TARGET.name in ('candidate-google-native-v16','candidate-google35-release-v25','candidate-citation-routing-v26','candidate-outcome-contract-v27','candidate-google-grounded-v33') else 'gemini-3.1-flash-lite'),'group':a.group,'key_available':bool(key),'executes':a.execute,'credentials_written':False,'prior_results_reused':False}),flush=True)
    if not a.execute:return 0
    if not key:raise SystemExit('Missing locally configured Google key.')
    sys.path.insert(0,str(TARGET))
    from vaidh.batch import batch_lock,BatchPaused
    for path in [ROOT/'results/batches/final-evaluation-v1/manifest.json',*list((ROOT/'.runtime').glob('candidate-*/results/batches/*/manifest.json'))]:
        if json.loads(path.read_text(encoding='utf-8')).get('status')=='running':raise SystemExit('A batch is active; inspect it before another study.')
    env=os.environ.copy();env.update(GOOGLE_API_KEY=key,GOOGLE_MIN_INTERVAL_SECONDS='6',SENTENCE_TRANSFORMERS_HOME=str(ROOT/'.runtime/model-cache'),OMP_NUM_THREADS='2',MKL_NUM_THREADS='2')
    try:
        with batch_lock(ROOT/'.runtime/current-candidate-execution.lock'):
            return subprocess.run([str(next((path for path in (ROOT/'.runtime/vector-venv/Scripts/python.exe',ROOT/'drdoom/Scripts/python.exe') if path.exists()),Path(sys.executable))),'-X','utf8',str(Path(__file__).resolve()),'--worker','--candidate',a.candidate,'--group',a.group],cwd=TARGET,env=env).returncode
    except BatchPaused:raise SystemExit('A current-candidate model job is active.')
if __name__=='__main__':raise SystemExit(main())
