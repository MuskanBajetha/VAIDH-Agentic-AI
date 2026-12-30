"""Run the isolated candidate with locally loaded credentials, never copied to files."""
import argparse,json,os,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--group',choices=('smoke','all','status'),default='status');parser.add_argument('--with-vector',action='store_true');parser.add_argument('--execute',action='store_true');args=parser.parse_args()
    target=ROOT/'.runtime/candidate-transport-v2';batch='candidate-transport-v2'
    if not (target/'CANDIDATE_PROVENANCE.json').exists():raise SystemExit('Build the isolated candidate workspace first.')
    interpreter=ROOT/'.runtime/vector-venv/Scripts/python.exe' if args.with_vector else Path(sys.executable)
    if not interpreter.exists():raise SystemExit('Selected isolated interpreter is unavailable.')
    from vaidh.config import settings
    selected=settings()
    if selected['provider']!='groq' or selected['model']!='openai/gpt-oss-120b':raise SystemExit('Selected provider/model differs from the candidate defaults. Inspect before running.')
    command=[str(interpreter),'-X','utf8']
    if args.group=='smoke':command += ['experiments.py','smoke']
    elif args.group=='all':command += ['run_all.py','--name',batch,'--no-wait']
    else:command += ['run_all.py','--name',batch,'--status']
    plan={'candidate':str(target),'group':args.group,'provider':selected['provider'],'model':selected['model'],'with_vector':args.with_vector,'batch_name':batch if args.group!='smoke' else None,'credentials_available':bool(selected['key']),'credentials_persisted':False,'executes_api_calls':args.execute and args.group!='status','command':command,'note':'Separate candidate evaluation; do not combine with original final-evaluation-v1 results.'}
    print(json.dumps(plan,indent=2),flush=True)
    if not args.execute:return 0
    if args.group!='status' and not selected['key']:raise SystemExit('Configure credentials locally before a real model run.')
    if args.group=='status':return subprocess.run(command,cwd=target).returncode
    if args.with_vector:
        audit=ROOT/'docs/evidence/fresh-query-vector-audit.json'
        if not audit.exists() or json.loads(audit.read_text()).get('status')!='compatible_encoder_verified':raise SystemExit('Verify the isolated compatible encoder before enabling vector retrieval.')
    original=ROOT/'results/batches/final-evaluation-v1/manifest.json'
    if args.group!='status' and json.loads(original.read_text()).get('status')=='running':raise SystemExit('Original batch is running. Do not launch concurrent comparisons.')
    # Freeze the candidate's non-secret retrieval setting before starting a new batch.
    config=target/'.env';text=config.read_text();desired='1' if args.with_vector else '0'
    existing=target/'results/batches'/batch/'manifest.json'
    if existing.exists() and json.loads(existing.read_text())['identity'].get('local_embeddings')!=desired:raise SystemExit('Existing candidate batch has a different retrieval identity. Preserve it and create a separate candidate.')
    import re
    text=re.sub(r'^ENABLE_LOCAL_EMBEDDINGS=.*$', 'ENABLE_LOCAL_EMBEDDINGS='+desired,text,flags=re.M);config.write_text(text,encoding='utf-8')
    env=os.environ.copy();env[selected['key_name']]=selected['key'];env['SENTENCE_TRANSFORMERS_HOME']=str(ROOT/'.runtime/model-cache')
    provenance=json.loads((target/'CANDIDATE_PROVENANCE.json').read_text());provenance.update(credential_source='Selected local account loaded only into child-process environment',vector_enabled=args.with_vector,live_evaluation_status='status_only' if args.group=='status' else 'started_separate_candidate_run');(target/'CANDIDATE_PROVENANCE.json').write_text(json.dumps(provenance,indent=2),encoding='utf-8')
    return subprocess.run(command,cwd=target,env=env).returncode
if __name__=='__main__':raise SystemExit(main())
