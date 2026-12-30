"""Wait locally for the requested fallback credential, then perform one separate smoke."""
import argparse,json,os,subprocess,sys,time
from pathlib import Path
from datetime import datetime,timezone
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from tools.openrouter_run import local_values
from vaidh.batch import batch_lock,BatchPaused
STATUS=ROOT/'.runtime/openrouter-key-watch-status.json'
def status(stage,**extra):
    value={'observed_at':datetime.now(timezone.utc).isoformat(),'stage':stage,'credentials_recorded':False,**extra};STATUS.write_text(json.dumps(value,indent=2),encoding='utf-8');print(json.dumps(value),flush=True)
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--watch',action='store_true');a=p.parse_args()
    if not a.watch:print(json.dumps({'will_make_api_calls':False,'key_available':bool(local_values().get('OPENROUTER_API_KEY'))}));return 0
    proof=ROOT/'docs/evidence/final-groq-capacity-block.json'
    if not proof.exists() or json.loads(proof.read_text()).get('kind')!='daily_token_quota':raise SystemExit('No recorded daily Groq blocker; inspect before starting fallback.')
    with batch_lock(ROOT/'.runtime/openrouter-key-watch.lock'):
        status('waiting_for_locally_configured_openrouter_key',pid=os.getpid(),candidate='candidate-integrated-v7')
        while not local_values().get('OPENROUTER_API_KEY'):time.sleep(30)
        status('running_one_free_only_smoke',candidate='candidate-integrated-v7')
        started=time.time();completed=subprocess.run([sys.executable,'-X','utf8',str(ROOT/'tools/openrouter_run.py'),'--candidate','candidate-integrated-v7','--group','smoke','--execute'],cwd=ROOT)
        folder=ROOT/'.runtime/candidate-integrated-v7';assessments=[p for p in (folder/'results/connectivity-smoke').glob('*/assessment.json') if p.stat().st_mtime>=started-1]
        passed=completed.returncode==0 and bool(assessments) and json.loads(max(assessments,key=lambda p:p.stat().st_mtime).read_text()).get('passed') is True
        status('smoke_passed_needs_result_review' if passed else 'smoke_stopped_needs_result_review',exit_code=completed.returncode,full_evaluation_started=False)
    return 0 if passed else 2
if __name__=='__main__':
    try:raise SystemExit(main())
    except BatchPaused:raise SystemExit('A fallback-key watcher is already active.')
