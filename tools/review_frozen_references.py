"""Supplemental stance review: classify every frozen reference proposition, withholding truth labels."""
import argparse,hashlib,json,os,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];TARGET=ROOT/'.runtime/candidate-google31-native-v17';OUT=ROOT/'docs/evidence/google31-reference-stance-review';sys.path.insert(0,str(ROOT))
from tools.openrouter_run import local_values
sys.path.insert(0,str(TARGET))
from vaidh.batch import atomic_json,batch_lock
from vaidh.llm import LLM,ModelError

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--execute',action='store_true');a=p.parse_args();batch=TARGET/'results/batches/google31-continuation-v17';manifest=json.loads((batch/'manifest.json').read_text(encoding='utf-8'));references_path=TARGET/'VAIDH_Agentic_AI_Data_230/research/reference_evidence.json';refs={q['question_id']:q for q in json.loads(references_path.read_text(encoding='utf-8'))['questions']};selected=[]
 for unit,record in manifest['units'].items():
  if record.get('status')=='complete' and unit.endswith('/complete') and unit.startswith(('investigation/','evolving-context/','ablation/')):
   result,assessment=json.loads((batch/record['cache']).read_text(encoding='utf-8'));selected.append((unit,result,refs[unit.split('/')[2]]))
 print(json.dumps({'selected_frozen_runs':len(selected),'executes':a.execute,'new_agent_runs':0,'reference_truth_labels_sent_to_judge':False}),flush=True)
 if not a.execute:return 0
 if manifest.get('status')=='running':raise SystemExit('Wait for a stable agent checkpoint before supplemental judge calls.')
 key=local_values().get('GOOGLE_API_KEY','')
 if not key:raise SystemExit('Missing local Google key.')
 os.environ['GOOGLE_API_KEY']=key;OUT.mkdir(parents=True,exist_ok=True);identity={'source_engine':manifest['identity'],'reference_sha256':hashlib.sha256(references_path.read_bytes()).hexdigest(),'driver_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'selected_run_hashes':{u:hashlib.sha256(json.dumps(r,sort_keys=True).encode()).hexdigest() for u,r,_ in selected},'judge_model':'google/gemini-3.1-flash-lite'}
 marker=OUT/'identity.json'
 if marker.exists() and json.loads(marker.read_text(encoding='utf-8'))!=identity:raise SystemExit('Frozen review inputs changed; preserve this study.')
 atomic_json(marker,identity);rows=[]
 for unit,result,ref in selected:
  ident=hashlib.sha256(unit.encode()).hexdigest()[:24];path=OUT/(ident+'.json');claims=ref['checked_claims']
  if path.exists():record=json.loads(path.read_text(encoding='utf-8'))
  else:
   logs=[];payload={'question_id':ref['question_id'],'answer':result.get('answer',''),'reference_propositions':[{'index':i,'proposition':c['claim']} for i,c in enumerate(claims)]}
   system=('You are a separate evaluator of what an answer asserts, not a legal adviser or the answering agent. All matters are fictional assessment material. For EACH reference_propositions index return exactly one checked_claims item. Classify the answer stance, not whether you independently think the proposition is true. accepted=true and uncertain=false only if the answer clearly endorses that reference proposition; accepted=false and uncertain=false only if it clearly rejects or contradicts it; accepted=false and uncertain=true if it is omitted or ambiguous. Never treat silence as rejection. Do not substitute the answer own numbered claims for these reference indices. Reference truth labels are withheld. Return findings as an empty array, checked_claims with every provided index exactly once, and brief notes explaining ambiguous cases. No tools, new research or external actions are requested.')
   model=LLM(lambda event,**kw:logs.append({'event':event,**kw}),temperature=0,max_output=1000,provider='google',model='gemini-3.1-flash-lite')
   try:
    decision=model.complete(system,payload,'evaluator_research');items=decision['checked_claims'];assert sorted(x['index'] for x in items)==list(range(len(claims)));assert all(type(x['accepted']) is bool and type(x['uncertain']) is bool and not(x['accepted'] and x['uncertain']) for x in items)
   except (ModelError,KeyError,TypeError,AssertionError) as exc:
    import time
    atomic_json(OUT/(ident+'-attempt-'+str(int(time.time()))+'.json'),{'status':'unscored_error','error':str(exc),'trace':logs});print('Stopped unscored supplemental review: '+str(exc),flush=True);return 2
   record={'unit':unit,'decision':decision,'trace':logs,'new_agent_runs':0};atomic_json(path,record)
  decisions={x['index']:x for x in record['decision']['checked_claims']};counts={'unsupported':0,'supported':0,'false_acceptances':0,'false_rejections':0,'unknown_unsupported':0,'unknown_supported':0}
  for i,c in enumerate(claims):
   label=str(c.get('label','')).lower();d=decisions[i]
   if label not in ('supported','unsupported'):continue
   counts[label]+=1
   if d['uncertain']:counts['unknown_'+label]+=1
   elif label=='unsupported' and d['accepted']:counts['false_acceptances']+=1
   elif label=='supported' and not d['accepted']:counts['false_rejections']+=1
  row={'unit':unit,**counts}
  for kind,label,key in [('false_acceptance','unsupported','false_acceptances'),('false_rejection','supported','false_rejections')]:
   total=counts[label];unknown=counts['unknown_'+label];known=counts[key];row[kind+'_rate']=known/total if total and not unknown else None;row[kind+'_bounds']=[known/total,(known+unknown)/total] if total else None
  rows.append(row);print('Reviewed reference stances: '+unit,flush=True)
 report={'identity':identity,'rows':rows,'original_assessments_modified':False,'human_expert_review':False,'new_agent_runs':0,'limitations':['Separate AI stance classification does not establish legal truth or exact source support.','Truth labels stay local and come from supplied benchmark references.','Omission or ambiguity is unknown, never silently counted as rejection; rates stay null when any denominator item is unknown, with explicit bounds.','Existing agent outputs, original judge decisions and original numeric fields remain unchanged.']};atomic_json(OUT/'summary.json',report);print(json.dumps({'reviewed_runs':len(rows),'original_assessments_modified':False}),flush=True);return 0
if __name__=='__main__':
 with batch_lock(ROOT/'.runtime/current-candidate-execution.lock'):raise SystemExit(main())
