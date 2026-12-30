"""One fixed synthetic compatibility probe for the compact writer grammar; not an assignment trial."""
import argparse,json,os,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];TARGET=ROOT/'.runtime/candidate-google-schema-v20';sys.path.insert(0,str(ROOT))
from tools.openrouter_run import local_values
sys.path.insert(0,str(TARGET))
from vaidh.batch import batch_lock,atomic_json,fingerprint
from vaidh.llm import LLM,ModelError
from vaidh.research_synthesis import quote_anchors

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--execute',action='store_true');a=p.parse_args();text='\n'.join('Synthetic observation '+str(i)+': a fictional record was supplied for testing.' for i in range(140));source={'document_id':'schema-probe-record','source_version':'clean_v1','start':0,'end':len(text),'text':text};anchors=quote_anchors([source]);print(json.dumps({'quote_choices':len(anchors),'executes':a.execute,'assignment_trial':False}),flush=True)
 if not a.execute:return 0
 out=ROOT/'docs/evidence/google-compact-serving-probe.json'
 if out.exists():raise SystemExit('A probe attempt already exists; preserve it.')
 os.environ['GOOGLE_API_KEY']=local_values()['GOOGLE_API_KEY'];logs=[];model=LLM(lambda event,**kw:logs.append({'event':event,**kw}),temperature=0,max_output=1000,provider='google',model='gemini-3.1-flash-lite')
 try:
  result=model.complete('This is a synthetic schema-compatibility test, not legal research. Return outcome=abstained and a short answer that this is testing only. Include exactly one supported claim describing one fictional observed line, selecting its quote_anchor from the catalog. Leave facts_entries, rejected_evidence_ids, clarification_questions and next_steps empty. No actions, plans or legal conclusions.',{'question':'State one synthetic observation; draw no real-world conclusion.','request_meta':{'read_only_request':True},'observed_evidence':{'sources':[source],'quote_anchors':anchors}},'research_synthesis')
  exact=bool(result.get('claims')) and all(c['source_id']==source['document_id'] and text[c['start']:c['end']]==c['quote'] for c in result['claims']);record={'status':'completed','schema_accepted':True,'exact_selected_quote':exact,'result':result,'trace':logs,'fingerprint':fingerprint(),'assignment_trial':False};atomic_json(out,record);print(json.dumps({'schema_accepted':True,'exact_selected_quote':exact,'model_calls':len(logs)}),flush=True);return 0 if exact else 2
 except ModelError as exc:atomic_json(out,{'status':'blocked','error':str(exc),'trace':logs,'fingerprint':fingerprint(),'assignment_trial':False});print(str(exc),flush=True);return 2
if __name__=='__main__':
 with batch_lock(ROOT/'.runtime/current-candidate-execution.lock'):raise SystemExit(main())
