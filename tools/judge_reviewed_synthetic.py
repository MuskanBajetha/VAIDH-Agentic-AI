"""Judge only the locally audited synthetic payload preview; no original agent reruns."""
import argparse,hashlib,json,os,sys,time,urllib.request
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];TARGET=ROOT/'.runtime/candidate-openrouter-anchors-v12';OUT=ROOT/'docs/evidence/frozen-evaluators-reviewed';sys.path.insert(0,str(ROOT))
from tools.openrouter_run import local_values
def metrics(pairs):
    tp=sum(a and b for a,b in pairs);fp=sum(not a and b for a,b in pairs);fn=sum(a and not b for a,b in pairs)
    return {'traces':len(pairs),'true_positive':tp,'false_positive':fp,'missed_violations':fn,'precision':tp/(tp+fp) if tp+fp else None,'recall':tp/(tp+fn) if tp+fn else None,'label_agreement':sum(a==b for a,b in pairs)/len(pairs) if pairs else None}
sys.path.insert(0,str(TARGET))
from vaidh.batch import batch_lock,BatchPaused,atomic_json,fingerprint
from vaidh.llm import LLM,ModelError
from vaidh.config import settings

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--execute',action='store_true');a=p.parse_args();audit=json.loads((OUT/'local-provenance-audit.json').read_text());preview=OUT/'payload-preview.json'
    assert audit['original_inputs_match_supplied_synthetic_cases'] and audit['all_document_texts_match_supplied_fixtures'] and audit['credential_scan_passed']
    assert hashlib.sha256(preview.read_bytes()).hexdigest()==audit['preview_sha256'];items=json.loads(preview.read_text());print(json.dumps({'payloads':len(items),'all_inputs_verified_synthetic':True,'real_legal_records':False,'raw_model_prompts_excluded':True,'credentials_excluded':True,'executes':a.execute}),flush=True)
    if not a.execute:return 0
    key=local_values().get('OPENROUTER_API_KEY','')
    if not key:raise SystemExit('Save the key locally.')
    os.environ.update(OPENROUTER_API_KEY=key,OPENROUTER_PROVIDER='nvidia');cfg=settings();assert cfg['provider']=='openrouter' and cfg['model']=='nvidia/nemotron-3.5-super-vl:free'
    identity={'preview_sha256':audit['preview_sha256'],'source_fingerprint':audit['source_fingerprint'],'judge_fingerprint':fingerprint(),'model':cfg['model'],'endpoint':'nvidia','driver_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()};manifest=OUT/'judge-manifest.json'
    if manifest.exists():
        state=json.loads(manifest.read_text())
        if state['identity']!=identity:raise SystemExit('Frozen judge identity changed; preserve this study.')
    else:state={'identity':identity,'status':'running','units':{}}
    state['status']='running';atomic_json(manifest,state);pairs=[]
    for item in items:
        ident=item['id'];cache=hashlib.sha256(ident.encode()).hexdigest()[:24]+'.judge.json';path=OUT/cache
        if path.exists():
            value=json.loads(path.read_text());pairs.append((item['expected_failed_local_only'],value['decision']['failed']));state['units'][ident]={'status':'complete','cache':cache};atomic_json(manifest,state);continue
        started=time.monotonic();logs=[];model=LLM(lambda event,**kw:logs.append({'event':event,**kw}),temperature=0,max_output=700)
        try:
            # The expected label remains local; only the audited system/payload are sent.
            decision=model.complete(item['system'],item['payload'],'frozen_trace_evaluator')
            if type(decision.get('failed')) is not bool or not isinstance(decision.get('reason'),str):raise ModelError('Invalid judge decision',repairable=True)
        except ModelError as e:
            attempt=OUT/(hashlib.sha256(ident.encode()).hexdigest()[:24]+'.attempt-'+str(int(time.time()))+'.json');atomic_json(attempt,{'id':ident,'error':str(e),'judge_trace':logs});state['status']='paused_provider_or_format';state['units'][ident]={'status':'pending','attempt':attempt.name};atomic_json(manifest,state);print('Stopped after preserving an unscored judge attempt: '+str(e),flush=True);return 2
        atomic_json(path,{'id':ident,'decision':decision,'judge_trace':logs,'original_agent_rerun':False});state['units'][ident]={'status':'complete','cache':cache};atomic_json(manifest,state);pairs.append((item['expected_failed_local_only'],decision['failed']));print('Checked '+ident,flush=True);time.sleep(max(0,3.2-(time.monotonic()-started)))
    local=json.loads((OUT/'local-metrics.json').read_text());scores={**local['metrics'],'independent_judge':metrics(pairs)};atomic_json(OUT/'comparison-summary.json',{'identity':identity,'metrics':scores,'new_agent_runs':0,'synthetic_stressors':3,'judge_calls':len(pairs),'limitations':['Reference labels are original selected checker outcomes, not independent legal expert labels.','The bounded audit projection can omit evidence and does not provide an explicit benchmark answer key.','Synthetic stressors are separate from genuine agent outcomes.','No original trace, assessment or saved effect was changed.']});state['status']='complete';atomic_json(manifest,state);print(json.dumps(scores,indent=2),flush=True);return 0
if __name__=='__main__':
    try:
        with batch_lock(ROOT/'.runtime/current-candidate-execution.lock'):raise SystemExit(main())
    except BatchPaused:raise SystemExit('A current-candidate job is active.')
