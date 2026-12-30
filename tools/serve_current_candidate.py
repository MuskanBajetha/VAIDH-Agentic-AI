"""Start the selected-model UI without persisting credentials or calling a model."""
import argparse,json,os,socket,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from tools.openrouter_run import local_values
from tools.resume_evaluation import fingerprint
TARGET=ROOT/'.runtime/candidate-continuous-quotes-v21'
def main():
    global TARGET
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--candidate',choices=('candidate-openrouter-anchors-v12','candidate-google-native-v16','candidate-google31-native-v17','candidate-continuous-quotes-v21','candidate-resource-contract-v22','candidate-transport-resilience-v23','candidate-discovery-previews-v24','candidate-google35-release-v25','candidate-citation-routing-v26','candidate-outcome-contract-v27','candidate-groq-schema-v29','candidate-groq-semantic-v31','candidate-google-grounded-v33','candidate-groq-layout-v35','candidate-groq-person-v37'),default='candidate-google-grounded-v33');p.add_argument('--execute',action='store_true');p.add_argument('--port',type=int,default=8769);a=p.parse_args();runtime=ROOT/'.runtime'/a.candidate;TARGET=runtime if runtime.exists() else ROOT/a.candidate
    if not TARGET.exists():raise SystemExit('Build the selected candidate workspace before starting it.')
    if not 1024<=a.port<=65535:raise SystemExit('Use an unprivileged local port.')
    identity=json.loads((TARGET/'CURRENT_IDENTITY.json').read_text());assert fingerprint(TARGET)==identity['fingerprint']
    engine=json.loads((TARGET/'ENGINE_CONFIGURATION.json').read_text(encoding='utf-8')) if (TARGET/'ENGINE_CONFIGURATION.json').exists() else {}
    provider=identity.get('provider','openrouter');key_name={'openrouter':'OPENROUTER_API_KEY','google':'GOOGLE_API_KEY','groq':'GROQ_API_KEY'}[provider]
    key=(local_values() if (ROOT/'.env').exists() else {}).get(key_name,'');print(json.dumps({'url':f'http://127.0.0.1:{a.port}','provider':provider,'model':identity['model'],'engine_identity_verified':True,'key_available':bool(key),'credentials_written':False,'startup_model_calls':0,'executes':a.execute}),flush=True)
    if not a.execute:return 0
    if not key:raise SystemExit('Configure the key locally.')
    with socket.socket() as probe:
        probe.settimeout(1)
        if probe.connect_ex(('127.0.0.1',a.port))==0:raise SystemExit('Port is already in use; inspect the existing service.')
    env=os.environ.copy();env[key_name]=key;env['LLM_PROVIDER']=provider;env[{'google':'GOOGLE_MODEL','openrouter':'OPENROUTER_MODEL','groq':'GROQ_MODEL'}[provider]]=identity['model'];env['LLM_WORKER_TIMEOUT_SECONDS']=str(engine.get('worker_timeout_seconds',170));env.update(LLM_TIMEOUT_SECONDS=str(engine.get('timeout_seconds',identity.get('timeout_seconds',60))),ENABLE_LOCAL_EMBEDDINGS='1' if str(engine.get('local_embeddings',True)).lower() in ('1','true') else '0',GOOGLE_MIN_INTERVAL_SECONDS=str(engine.get('google_min_interval_seconds',6)),OPENROUTER_PROVIDER='nvidia',SENTENCE_TRANSFORMERS_HOME=str(ROOT/'.runtime/model-cache'),OMP_NUM_THREADS='2',MKL_NUM_THREADS='2')
    (ROOT/'.runtime').mkdir(exist_ok=True)
    interpreter=next((path for path in (ROOT/'.runtime/vector-venv/Scripts/python.exe',ROOT/'drdoom/Scripts/python.exe') if path.exists()),Path(sys.executable))
    with (ROOT/'.runtime/current-ui.log').open('a',encoding='utf-8') as out,(ROOT/'.runtime/current-ui.stderr.log').open('a',encoding='utf-8') as err:
        child=subprocess.Popen([str(interpreter),'-X','utf8','-m','vaidh.server','--port',str(a.port)],cwd=TARGET,env=env,stdout=out,stderr=err,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    print(json.dumps({'pid':child.pid,'url':f'http://127.0.0.1:{a.port}'}),flush=True);return 0
if __name__=='__main__':raise SystemExit(main())
