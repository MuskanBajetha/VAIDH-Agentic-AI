"""Launch the evaluated candidate UI without writing credentials to disk."""
import argparse,json,os,socket,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from tools.continue_project import local_settings
from tools.resume_evaluation import fingerprint

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--execute',action='store_true');parser.add_argument('--port',type=int,default=8767);args=parser.parse_args()
    if not 1024<=args.port<=65535:parser.error('Use an unprivileged local port.')
    candidate=ROOT/'.runtime/candidate-transport-v2';manifest=json.loads((candidate/'results/batches/candidate-transport-v2/manifest.json').read_text());provider,model,key=local_settings()
    if (provider,model)!=(manifest['identity']['provider'],manifest['identity']['model']):raise SystemExit('Selected provider/model differs from the frozen evaluation.')
    if fingerprint(candidate)!=manifest['identity']['fingerprint']:raise SystemExit('Candidate code/data differs from the frozen evaluation.')
    print(json.dumps({'url':f'http://127.0.0.1:{args.port}','candidate_engine_matches_evaluation':True,'credentials_written':False,'llm_calls_on_startup':0,'executes':args.execute}),flush=True)
    if not args.execute:return
    probe=socket.socket();probe.settimeout(1)
    busy=probe.connect_ex(('127.0.0.1',args.port))==0;probe.close()
    if busy:raise SystemExit('Port already in use; inspect the existing service before launching another.')
    env=os.environ.copy();env['GROQ_API_KEY']=key;env['SENTENCE_TRANSFORMERS_HOME']=str(ROOT/'.runtime/model-cache')
    with (ROOT/'.runtime/candidate-ui.log').open('a',encoding='utf-8') as out,(ROOT/'.runtime/candidate-ui.stderr.log').open('a',encoding='utf-8') as err:
        process=subprocess.Popen([str(ROOT/'.runtime/vector-venv/Scripts/python.exe'),'-X','utf8','-m','vaidh.server','--port',str(args.port)],cwd=candidate,env=env,stdout=out,stderr=err,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    print(json.dumps({'pid':process.pid,'url':f'http://127.0.0.1:{args.port}'}),flush=True)
if __name__=='__main__':main()
