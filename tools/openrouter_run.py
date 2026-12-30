"""Launch the separately identified free-only fallback. Default is a nonexecuting plan."""
import argparse,json,os,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
TARGET=ROOT/'.runtime/candidate-openrouter-v5'
NAME='candidate-openrouter-v5'
def local_values():
    values={}
    for line in (ROOT/'.env').read_text(encoding='utf-8-sig').splitlines():
        if '=' in line and not line.lstrip().startswith('#'):
            key,value=line.split('=',1);values[key.strip()]=value.strip().strip('\"\'')
    return values
def main():
    global TARGET,NAME
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--group',choices=('status','smoke','all'),default='status');p.add_argument('--execute',action='store_true');p.add_argument('--candidate',choices=('candidate-openrouter-v5','candidate-integrated-v7'),default='candidate-openrouter-v5');a=p.parse_args();NAME=a.candidate;TARGET=ROOT/'.runtime'/NAME
    if not (TARGET/'CANDIDATE_PROVENANCE.json').exists():raise SystemExit('Build the selected isolated candidate before execution.')
    selected=local_values();key=selected.get('OPENROUTER_API_KEY','');route=selected.get('OPENROUTER_PROVIDER','')
    interpreter=ROOT/'.runtime/vector-venv/Scripts/python.exe'
    command=[str(interpreter),'-X','utf8']+(['experiments.py','smoke'] if a.group=='smoke' else ['run_all.py','--name',NAME,'--status' if a.group=='status' else '--no-wait'])
    print(json.dumps({'candidate':str(TARGET),'provider':'openrouter','model':'openai/gpt-oss-120b:free','group':a.group,'credentials_available':bool(key),'credentials_copied':False,'endpoint_pinned':bool(route),'will_make_api_calls':a.execute and a.group!='status','separate_from_groq_batch':True},indent=2),flush=True)
    if not a.execute:return 0
    if a.group=='status':return subprocess.run(command,cwd=TARGET).returncode
    if not key:raise SystemExit('Add OPENROUTER_API_KEY locally in the root .env; never put its value in chat.')
    for workspace,batch in [(ROOT,'final-evaluation-v1'),(ROOT/'.runtime/candidate-transport-v2','candidate-transport-v2'),(TARGET,NAME)]:
        path=workspace/'results/batches'/batch/'manifest.json'
        if path.exists() and json.loads(path.read_text())['status']=='running':raise SystemExit('An evaluation is running; no competing fallback calls were made.')
    env=os.environ.copy();env['OPENROUTER_API_KEY']=key;env['OPENROUTER_PROVIDER']=route;env['SENTENCE_TRANSFORMERS_HOME']=str(ROOT/'.runtime/model-cache')
    preflight=TARGET/'OPENROUTER_PREFLIGHT.json'
    fingerprint=subprocess.check_output([str(interpreter),'-c','from vaidh.batch import fingerprint;print(fingerprint())'],cwd=TARGET,env=env,text=True).strip()
    if a.group=='all':
        if not route:raise SystemExit('A benchmark requires the verified endpoint pinned with OPENROUTER_PROVIDER; perform the separate smoke first.')
        if not preflight.exists():raise SystemExit('A successful live fallback smoke is required before its benchmark.')
        proof=json.loads(preflight.read_text())
        if proof.get('fingerprint')!=fingerprint or proof.get('pinned_route')!=route:raise SystemExit('Smoke identity differs from selected code or endpoint. Run the separate smoke before a new benchmark.')
    completed=subprocess.run(command,cwd=TARGET,env=env)
    if a.group=='smoke' and completed.returncode==0:
        folders=sorted((TARGET/'results/connectivity-smoke').glob('*/assessment.json'),key=lambda f:f.stat().st_mtime)
        if folders:
            assessed=folders[-1];result=json.loads((assessed.parent/'result.json').read_text())
            if json.loads(assessed.read_text()).get('passed') is True and result.get('usage',{}).get('model')=='openrouter/openai/gpt-oss-120b:free':
                preflight.write_text(json.dumps({'fingerprint':fingerprint,'pinned_route':route,'run_path':str(assessed.parent.relative_to(TARGET)),'provider':'openrouter','model':'openai/gpt-oss-120b:free','live_smoke_passed':True},indent=2),encoding='utf-8')
                print('Live fallback smoke passed; separate preflight evidence saved.',flush=True)
    return completed.returncode
if __name__=='__main__':raise SystemExit(main())
