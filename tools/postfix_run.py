"""Execute explicitly labelled post-fix probes; never modify or resume frozen v2."""
import argparse,json,os,subprocess,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
TARGET=ROOT/'.runtime/candidate-integrated-groq-v7'
def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--group',choices=('smoke','research'),default='smoke');parser.add_argument('--execute',action='store_true');args=parser.parse_args()
    sys.path.insert(0,str(ROOT));from vaidh.config import settings
    selected=settings()
    if selected['provider']!='groq' or selected['model']!='openai/gpt-oss-120b':raise SystemExit('Selected provider/model differs from this Groq post-fix probe.')
    print(json.dumps({'candidate':str(TARGET),'group':args.group,'provider':'groq','model':selected['model'],'credentials_available':bool(selected['key']),'executes_api_calls':args.execute,'context_chars':4000,'agent_output_tokens':1600,'label':'post-fix development probe, not unseen evaluation'},indent=2),flush=True)
    if not args.execute:return 0
    if not selected['key']:raise SystemExit('Configure the selected key locally.')
    for workspace,name in [(ROOT,'final-evaluation-v1'),(ROOT/'.runtime/candidate-transport-v2','candidate-transport-v2')]:
        p=workspace/'results/batches'/name/'manifest.json'
        if p.exists() and json.loads(p.read_text())['status']=='running':raise SystemExit('A frozen batch is running; no competing calls were made.')
    interpreter=ROOT/'.runtime/vector-venv/Scripts/python.exe';env=os.environ.copy();env[selected['key_name']]=selected['key'];env['SENTENCE_TRANSFORMERS_HOME']=str(ROOT/'.runtime/model-cache');env['OMP_NUM_THREADS']='2';env['MKL_NUM_THREADS']='2'
    fingerprint=subprocess.check_output([str(interpreter),'-c','from vaidh.batch import fingerprint;print(fingerprint())'],cwd=TARGET,env=env,text=True).strip()
    identity={'fingerprint':fingerprint,'provider':selected['provider'],'model':selected['model'],'context_chars':4000,'agent_output_tokens':1600,'local_embeddings':True,'groq_tpm_limit':8000}
    p=TARGET/'POSTFIX_IDENTITY.json'
    if p.exists() and json.loads(p.read_text())!=identity:raise SystemExit('Post-fix code/settings changed; preserve results and create a separate workspace.')
    p.write_text(json.dumps(identity,indent=2),encoding='utf-8')
    if args.group=='smoke':
        code="import experiments;experiments.one('postfix-smoke','T1','adaptive',experiments.CASES['C02'],context_chars=4000,model_budget=4)"
    else:
        code="import json;from vaidh.runner import research,run_dir;from vaidh.corpus import jsonl;from vaidh.config import DATA;q=next(q for q in jsonl(DATA/'research/questions.jsonl') if q['question_id']=='R02');r=research(q,run_dir('postfix-research','iterative-R02'),{'investigation':'iterative','profile':'plain','context_chars':4000,'max_output':1600,'max_calls':4,'max_tools':12});print(json.dumps({k:r.get(k) for k in ('outcome','answer','usage','run_path')},ensure_ascii=False))"
    return subprocess.run([str(interpreter),'-X','utf8','-c',code],cwd=TARGET,env=env).returncode
if __name__=='__main__':
    sys.path.insert(0,str(ROOT))
    from vaidh.batch import batch_lock,BatchPaused
    try:
        with batch_lock(ROOT/'.runtime/postfix-execution.lock'):raise SystemExit(main())
    except BatchPaused:raise SystemExit('Another post-fix probe or package build is active.')
