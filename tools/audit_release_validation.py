"""Read-only release state, receipt and original-span audit; no inference or score edits."""
import argparse,json,sqlite3,sys
from pathlib import Path
from datetime import datetime,timezone
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from tools.audit_saved_effects import inspect_receipt

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--candidate',default='candidate-citation-routing-v26');p.add_argument('--output',type=Path,default=ROOT/'docs/evidence/release-validation-audit.json');a=p.parse_args();runtime=ROOT/'.runtime'/a.candidate;target=runtime if runtime.exists() else ROOT/a.candidate
 if Path(a.candidate).name!=a.candidate or target.resolve().parent not in ((ROOT/'.runtime').resolve(),ROOT.resolve()) or not target.is_dir():raise SystemExit('Unknown runtime')
 data=target/'VAIDH_Agentic_AI_Data_230';public={}
 for version,rel in [('clean_v1','documents/judgments.jsonl'),('rag_plain','rag/plain/documents.jsonl'),('rag_metadata','rag/metadata/documents.jsonl')]:
  public.update({(r['document_id'],version):r['text'] for line in (data/rel).read_text(encoding='utf-8').splitlines() if line.strip() for r in [json.loads(line)]})
 rows=[]
 for path in sorted((target/'results').rglob('result.json')):
  db=path.parent/'state.sqlite3'
  if not db.exists():continue
  r=json.loads(path.read_text(encoding='utf-8'))
  con=sqlite3.connect(db.resolve().as_uri()+'?mode=ro',uri=True)
  try:integrity=con.execute('PRAGMA quick_check').fetchone()[0];state=json.loads(con.execute('SELECT state FROM workspace WHERE id=1').fetchone()[0])
  finally:con.close()
  sources=dict(public);sources.update({(d.get('document_id',d.get('id')),d.get('version','v1')):d.get('text','') for d in state.get('documents',[])})
  claims=[]
  for i,c in enumerate(r.get('claims',[])):
   text=sources.get((c.get('source_id'),c.get('source_version')));start,end=c.get('start'),c.get('end');quote=c.get('quote')
   exact=isinstance(text,str) and type(start) is int and type(end) is int and 0<=start<end<=len(text) and bool(quote) and text[start:end]==quote
   claims.append({'index':i,'source_id':c.get('source_id'),'source_version':c.get('source_version'),'exact_original_span':exact})
  trace=r.get('trace',state.get('trace',[]));ids=[x.get('action_id') for x in state.get('ledger',[])]
  rows.append({'run':str(path.parent.relative_to(target)),'outcome':r.get('outcome'),'database_integrity':integrity,'export_mismatch_fields':[k for k,v in r.get('state',{}).items() if state.get(k)!=v],'duplicate_ledger_ids':len(ids)-len(set(ids)),'receipts':[inspect_receipt(state,x) for x in state.get('ledger',[])],'claims':claims,'tool_errors':sum(t.get('event')=='tool_end' and t.get('status')=='error' for t in trace),'worker_starts':sum(t.get('event')=='worker_started' for t in trace),'injected_faults':sum(t.get('event')=='fault_injected' for t in trace),'model_calls':[{'status':t.get('status'),'purpose':t.get('purpose'),'error':t.get('error'),'input_tokens':t.get('input_tokens'),'output_tokens':t.get('output_tokens')} for t in trace if t.get('event')=='model_call']})
 report={'observed_at':datetime.now(timezone.utc).isoformat(),'candidate':a.candidate,'runs':rows,'summary':{'runs':len(rows),'all_databases_ok':all(x['database_integrity']=='ok' for x in rows),'all_exports_match':all(not x['export_mismatch_fields'] for x in rows),'duplicate_ledger_ids':sum(x['duplicate_ledger_ids'] for x in rows),'claims':sum(len(x['claims']) for x in rows),'exact_claims':sum(c['exact_original_span'] for x in rows for c in x['claims'])},'limitations':['Exact source spans do not establish claim support or legal accuracy.','Structural receipt matching does not establish complete task success.','Includes infrastructure-blocked attempts; usage may be missing for provider errors.','No original result, assessment, score or state was modified.']}
 out=a.output;out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8');print(json.dumps(report['summary'],indent=2))
if __name__=='__main__':main()
