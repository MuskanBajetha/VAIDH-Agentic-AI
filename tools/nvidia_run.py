"""Run separately labelled project probes on the verified free Nvidia endpoint."""
import argparse,json,os,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from tools.openrouter_run import local_values
from vaidh.batch import batch_lock,BatchPaused
TARGET=ROOT/'.runtime/candidate-openrouter-nvidia-v8'
def main():
    global TARGET
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--group',choices=('smoke','research'),default='smoke');p.add_argument('--execute',action='store_true');p.add_argument('--question',choices=('R01','R02','R03'),default='R02');p.add_argument('--candidate',choices=('candidate-openrouter-nvidia-v8','candidate-openrouter-native-v9','candidate-openrouter-final-v10','candidate-openrouter-research-v11','candidate-openrouter-anchors-v12','candidate-openrouter-synthesis-v13','candidate-openrouter-extractive-v14','candidate-openrouter-bounded-v15'),default='candidate-openrouter-nvidia-v8');a=p.parse_args();TARGET=ROOT/'.runtime'/a.candidate;key=local_values().get('OPENROUTER_API_KEY','')
    print(json.dumps({'candidate':TARGET.name,'group':a.group,'provider':'openrouter','model':'nvidia/nemotron-3.5-super-vl:free','endpoint':'nvidia','reasoning_enabled':False,'credentials_available':bool(key),'executes_api_calls':a.execute,'label':'separate post-fix development run'},indent=2),flush=True)
    if not a.execute:return 0
    if not key:raise SystemExit('Save OPENROUTER_API_KEY locally.')
    for path in [ROOT/'results/batches/final-evaluation-v1/manifest.json',*list((ROOT/'.runtime').glob('candidate-*/results/batches/*/manifest.json'))]:
        if json.loads(path.read_text()).get('status')=='running':raise SystemExit('An evaluation is active; no competing probe was started.')
    interpreter=ROOT/'.runtime/vector-venv/Scripts/python.exe';env=os.environ.copy();env.update(OPENROUTER_API_KEY=key,OPENROUTER_PROVIDER='nvidia',SENTENCE_TRANSFORMERS_HOME=str(ROOT/'.runtime/model-cache'),OMP_NUM_THREADS='2',MKL_NUM_THREADS='2')
    fp=subprocess.check_output([str(interpreter),'-c','from vaidh.batch import fingerprint;print(fingerprint())'],cwd=TARGET,env=env,text=True).strip();identity={'provider':'openrouter','model':'nvidia/nemotron-3.5-super-vl:free','endpoint':'nvidia','fingerprint':fp,'reasoning_enabled':False,'context_chars':12000,'output_tokens':4096,'local_embeddings':True,'OMP_NUM_THREADS':'2','MKL_NUM_THREADS':'2'}
    marker=TARGET/'CURRENT_IDENTITY.json'
    if marker.exists() and json.loads(marker.read_text())!=identity:raise SystemExit('Candidate identity changed; preserve its results and create a new workspace.')
    marker.write_text(json.dumps(identity,indent=2),encoding='utf-8')
    if a.group=='smoke':code="import experiments;experiments.one('model-preflight','T1','nvidia',experiments.CASES['C02'],context_chars=12000,model_budget=4)"
    else:code="import json;from vaidh.runner import research,run_dir;from vaidh.corpus import jsonl;from vaidh.config import DATA;q=next(q for q in jsonl(DATA/'research/questions.jsonl') if q['question_id']=='QUESTION_ID');r=research(q,run_dir('model-research-probe','iterative-QUESTION_ID'),{'investigation':'iterative','profile':'plain','context_chars':12000,'max_output':4096,'max_calls':6,'max_tools':18});print(json.dumps({k:r.get(k) for k in ('outcome','answer','usage','run_path')},ensure_ascii=False))".replace('QUESTION_ID',a.question)
    return subprocess.run([str(interpreter),'-X','utf8','-c',code],cwd=TARGET,env=env).returncode
if __name__=='__main__':
    try:
        with batch_lock(ROOT/'.runtime/current-candidate-execution.lock'):raise SystemExit(main())
    except BatchPaused:raise SystemExit('A current-candidate job is already active.')
