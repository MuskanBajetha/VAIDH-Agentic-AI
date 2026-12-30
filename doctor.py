"""Minimal real provider diagnostic; does not send legal data or print API keys."""
import argparse, json, urllib.request, urllib.error
from vaidh.config import settings
from vaidh.llm import LLM,ModelError,safe_error_detail

def list_models(provider):
    cfg=settings(provider)
    if not cfg['key']: return
    if provider=='groq':
        url='https://api.groq.com/openai/v1/models'; headers={'Authorization':'Bearer '+cfg['key']}
    elif provider=='google':
        url='https://generativelanguage.googleapis.com/v1beta/models?pageSize=100'; headers={'x-goog-api-key':cfg['key']}
    else:
        url='https://router.huggingface.co/v1/models'; headers={'Authorization':'Bearer '+cfg['key']}
    headers.update({'Accept':'application/json','User-Agent':'VAIDH-Legal-Workspace/0.1'})
    try:
        with urllib.request.urlopen(urllib.request.Request(url,headers=headers),timeout=15) as r: data=json.load(r)
        rows=data.get('data',[]) if provider!='google' else [m for m in data.get('models',[]) if 'generateContent' in m.get('supportedGenerationMethods',[])]
        ids=[m.get('id',m.get('name','').removeprefix('models/')) for m in rows]; ids=[x for x in ids if x]
        print('Model list accessible. Current configured model is '+('listed' if cfg['model'] in ids else 'NOT listed')+'.')
        print('Models (first 30): '+', '.join(ids[:30]))
    except (urllib.error.URLError,TimeoutError,OSError,ValueError) as exc:
        status=f'HTTP {exc.code}' if isinstance(exc,urllib.error.HTTPError) else type(exc).__name__
        print('Model listing failed:',status,'—',safe_error_detail(exc,cfg['key']))

def main():
    parser=argparse.ArgumentParser(description='Test API access without exposing credentials.');parser.add_argument('--provider',choices=['groq','google','huggingface','all'],default='all');parser.add_argument('--model');parser.add_argument('--models',action='store_true');parser.add_argument('--agent-step',action='store_true',help='Test the real agent structured output transport without legal data.');args=parser.parse_args()
    providers=['groq','google','huggingface'] if args.provider=='all' else [args.provider]; passed=[]
    for p in providers:
        cfg=settings(p,args.model if args.provider!='all' else None);print(f'\n{p.upper()} | {cfg["model"]} | key configured: {bool(cfg["key"])}',flush=True)
        if not cfg['key']:print('SKIPPED: key missing');continue
        llm=LLM(lambda *_a,**_kw:None,temperature=0,max_output=512,provider=p,model=cfg['model'])
        try:
            if args.agent_step:
                print('Agent transport:', 'strict JSON schema' if llm.strict_mode else 'JSON',flush=True)
                reply=llm.complete('Return one final agent step: empty plan and actions, decision done, final outcome success, answer ok, facts with boolean ok=true, and all evidence, claims, clarification and next step lists empty. Follow the required output schema; do not invoke tools.',{'goal':'Transport test only; no legal data.'},'agent_step')
                final=reply.get('final') or {}; valid=final.get('outcome')=='success' and final.get('facts',{}).get('ok') is True and not reply.get('actions')
                if valid: print('PASS: real agent structured response decoded successfully.');passed.append(p)
                else: print('FAIL: agent response did not satisfy the structured transport check.')
            else:
                reply=llm.complete('Return only JSON with boolean field ok set to true.','Connectivity test; no case information.','provider_doctor')
                if reply.get('ok') is True: print('PASS: authenticated model response received.');passed.append(p)
                else: print('FAIL: API responded but JSON did not satisfy minimal check.')
        except ModelError as exc: print('FAIL:',exc)
        if args.models:list_models(p)
    print('\nUsable providers:',', '.join(passed) if passed else 'none verified')
    if passed:print('Keep the same provider/model across matched comparisons. '+('Next: experiments.py common --only C01' if args.agent_step else 'Set LLM_PROVIDER='+passed[0]+' in .env; restart the local UI, then run experiments.py smoke.'))

if __name__=='__main__':main()
