"""Local continuation controller for the user's authorised credential update.

No credentials are written to files or command lines. Original results stay frozen.
"""
import argparse,json,os,subprocess,sys,time
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]

def local_settings(root=ROOT):
    values={}
    for line in (root/'.env').read_text(encoding='utf-8-sig').splitlines():
        if '=' in line and not line.lstrip().startswith('#'):
            key,value=line.split('=',1);values[key.strip()]=value.strip().strip('\"\'')
    return values.get('LLM_PROVIDER','google'),values.get('GROQ_MODEL','openai/gpt-oss-120b'),values.get('GROQ_API_KEY','')

def next_stage(initial_key,current,original_status,smoke_passed,encoder_status):
    provider,model,key=current
    if provider!='groq' or model!='openai/gpt-oss-120b':return 'stop_configuration_changed'
    if not key or key==initial_key:return 'wait_for_selected_key_update'
    if original_status=='running':return 'wait_for_original_checkpoint'
    if not smoke_passed:return 'candidate_smoke'
    if encoder_status=='compatible_encoder_verified':return 'candidate_full_batch'
    return 'wait_for_encoder_validation'

def write_status(stage,**fields):
    value={'observed_at':datetime.now(timezone.utc).isoformat(),'stage':stage,**fields}
    path=ROOT/'.runtime/project-continuation-status.json';temp=path.with_suffix('.tmp');temp.write_text(json.dumps(value,indent=2),encoding='utf-8');os.replace(temp,path)
    print(json.dumps(value),flush=True)

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--watch',action='store_true');args=parser.parse_args()
    initial=local_settings();initial_key=initial[2];target=ROOT/'.runtime/candidate-transport-v2';smoke_passed=False;pinned_key=None;last_stage=None
    lock=ROOT/'.runtime/project-continuation.lock';handle=lock.open('a+b');handle.seek(0);handle.write(b'0');handle.flush();handle.seek(0)
    if os.name=='nt':
        import msvcrt
        try:msvcrt.locking(handle.fileno(),msvcrt.LK_NBLCK,1)
        except OSError:raise SystemExit('Another continuation controller is active.')
    else:
        import fcntl
        fcntl.flock(handle.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
    try:
        while True:
            current=local_settings();original=json.loads((ROOT/'results/batches/final-evaluation-v1/manifest.json').read_text())
            audit=ROOT/'docs/evidence/fresh-query-vector-audit.json';encoder=json.loads(audit.read_text()).get('status') if audit.exists() else 'not_finished'
            stage=next_stage(initial_key,current,original.get('status'),smoke_passed,encoder)
            if pinned_key is not None and current[2]!=pinned_key:
                write_status('stopped_credential_changed_again',note='Keep candidate account provenance fixed; inspect before another run.');return 2
            if stage!=last_stage:
                write_status(stage,original_batch_status=original.get('status'),encoder_status=encoder,credentials_persisted=False);last_stage=stage
            if not args.watch:return 0
            if stage.startswith('stop_'):return 2
            if stage=='candidate_smoke':
                if not (target/'CANDIDATE_PROVENANCE.json').exists():write_status('stopped_candidate_missing');return 2
                pinned_key=current[2];started=time.time();log=ROOT/'.runtime/candidate-smoke.log'
                with log.open('a',encoding='utf-8') as out:
                    rc=subprocess.run([sys.executable,'-X','utf8',str(ROOT/'tools/candidate_run.py'),'--group','smoke','--execute'],cwd=ROOT,stdout=out,stderr=subprocess.STDOUT).returncode
                assessments=[p for p in (target/'results/connectivity-smoke').glob('*/assessment.json') if p.stat().st_mtime>=started-1]
                passed=bool(rc==0 and assessments and json.loads(max(assessments,key=lambda p:p.stat().st_mtime).read_text()).get('passed') is True)
                if not passed:write_status('stopped_smoke_needs_inspection',exit_code=rc,log=str(log.relative_to(ROOT)),note='Original failures preserved; no full batch started.');return 2
                smoke_passed=True;write_status('candidate_smoke_passed',log=str(log.relative_to(ROOT)));continue
            if stage=='candidate_full_batch':
                vector_python=ROOT/'.runtime/vector-venv/Scripts/python.exe'
                if not vector_python.exists():write_status('stopped_vector_interpreter_missing');return 2
                log=ROOT/'.runtime/candidate-evaluation.log'
                with log.open('a',encoding='utf-8') as out:
                    rc=subprocess.run([sys.executable,'-X','utf8',str(ROOT/'tools/candidate_run.py'),'--group','all','--with-vector','--execute'],cwd=ROOT,stdout=out,stderr=subprocess.STDOUT).returncode
                path=target/'results/batches/candidate-transport-v2/manifest.json'
                if not path.exists():write_status('stopped_candidate_batch_missing',exit_code=rc,log=str(log.relative_to(ROOT)));return 2
                state=json.loads(path.read_text())
                if state.get('status')=='complete':write_status('candidate_evaluation_complete',log=str(log.relative_to(ROOT)),note='Inspect actual measured results; completion is not all-pass.');return 0
                if local_settings()[2]!=pinned_key:write_status('stopped_credential_changed_after_batch',log=str(log.relative_to(ROOT)));return 2
                pending=[u for u in state.get('units',{}).values() if u.get('status')!='complete']
                blocked=[a for u in pending for a in u.get('attempts',[]) if a.get('status')=='infrastructure_blocked']
                if rc!=2 or not blocked or max(blocked,key=lambda a:a.get('finished_at',0)).get('kind')!='daily_quota':write_status('stopped_candidate_needs_inspection',exit_code=rc,log=str(log.relative_to(ROOT)));return 2
                env=os.environ.copy();env['GROQ_API_KEY']=pinned_key;env['SENTENCE_TRANSFORMERS_HOME']=str(ROOT/'.runtime/model-cache')
                logs=ROOT/'.runtime/candidate-resume-guard.log'
                with logs.open('a',encoding='utf-8') as out:
                    proc=subprocess.Popen([str(vector_python),'-X','utf8',str(target/'tools/resume_evaluation.py'),'--name','candidate-transport-v2','--watch'],cwd=target,env=env,stdout=out,stderr=subprocess.STDOUT,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
                write_status('candidate_quota_guard_running',pid=proc.pid,log=str(logs.relative_to(ROOT)),note='Pinned selected key remains only in process environment; no account rotation.');return 0
            time.sleep(30)
    finally:handle.close()
if __name__=='__main__':
    try:raise SystemExit(main())
    except KeyboardInterrupt:write_status('controller_interrupted');raise SystemExit(130)
