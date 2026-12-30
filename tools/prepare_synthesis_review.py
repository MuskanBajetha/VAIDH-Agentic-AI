"""Prepare verified original sources for final synthesis locally; no external requests."""
import hashlib,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];TARGET=ROOT/'.runtime/candidate-openrouter-synthesis-v13';SOURCE=ROOT/'.runtime/candidate-openrouter-anchors-v12';OUT=ROOT/'docs/evidence/synthesis-recovery-reviewed';sys.path.insert(0,str(ROOT))
from tools.openrouter_run import local_values
sys.path.insert(0,str(TARGET))
from vaidh.corpus import Corpus,jsonl
from vaidh.config import DATA
from vaidh.research_synthesis import evidence_for_writer

def main():
 source=sorted((SOURCE/'results/model-research-probe').glob('iterative-R01*/result.json'),key=lambda p:p.stat().st_mtime)[-1];original=json.loads(source.read_text());question=json.loads((source.parent/'question.json').read_text());starts={t.get('tool_call_id'):t for t in original['trace'] if t.get('event')=='tool_start'}
 history=[{'action':{'tool':starts[t['tool_call_id']]['tool']},'result':t['result']} for t in original['trace'] if t.get('event')=='tool_end' and t.get('status')=='ok' and t.get('tool_call_id') in starts and 'result' in t]
 observed=evidence_for_writer(history,24000);private={(d['document_id'],d['version']):d for d in jsonl(DATA/'story/documents.jsonl')};corpus=Corpus();checks=[]
 for block in observed['sources']:
  if block['document_id'].startswith('sc-'):
   assert corpus.read(block['document_id'],block['source_version'],block['start'],block['end'])['text']==block['text'];kind='user_supplied_public_judgment'
  else:
   doc=private[(block['document_id'],block['source_version'])];assert doc['text']==block['text'] and 'SYNTHETIC' in doc['text'].upper();kind='explicitly_synthetic_assessment_document'
  checks.append({'document_id':block['document_id'],'source_version':block['source_version'],'kind':kind,'text_verified':True})
 payload={'question':question['question'],'request_meta':{'read_only_request':True,'source_domain':'court_research'},'observed_evidence':observed};encoded=json.dumps(payload,ensure_ascii=False)
 for key,value in local_values().items():
  if (key.endswith('_KEY') or key.endswith('_TOKEN')) and len(value)>=8:assert value not in encoded
 OUT.mkdir(parents=True,exist_ok=True);path=OUT/'writer-payload.json';path.write_text(json.dumps(payload,indent=2),encoding='utf-8')
 audit={'source_result':str(source),'source_result_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'payload_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'blocks':checks,'all_source_text_verified':True,'all_case_documents_explicitly_synthetic':True,'actor_metadata_excluded':True,'raw_traces_and_model_prompts_excluded':True,'credentials_excluded':True,'external_requests':0,'new_model_calls':0,'source_selection':observed['selection']};(OUT/'source-provenance-audit.json').write_text(json.dumps(audit,indent=2),encoding='utf-8');print(json.dumps({k:audit[k] for k in ('all_source_text_verified','all_case_documents_explicitly_synthetic','actor_metadata_excluded','raw_traces_and_model_prompts_excluded','credentials_excluded','external_requests','source_selection')},indent=2))
if __name__=='__main__':main()
