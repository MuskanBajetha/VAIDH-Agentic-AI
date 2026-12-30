"""Independent read-only SQLite/receipt inspection of selected completed trials."""
import argparse,hashlib,json,sqlite3,sys
from datetime import datetime,timezone
from contextlib import closing
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from tools.evidence_paths import resolve_run

def payload_hash(value):
    return hashlib.sha256(json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()

def inspect_receipt(state,receipt):
    approval=state.get('approvals',{}).get(receipt.get('approval_id')) or next((a for a in state.get('approval_records',[]) if a.get('approval_id')==receipt.get('approval_id')),None)
    report={'action_id':receipt.get('action_id'),'kind':receipt.get('kind'),'approval_found':bool(approval),'payload_hash_matches':False,'saved_effect_matches':False,'source_versions_present':False}
    if not approval:return report
    payload=approval.get('payload',approval);action=receipt.get('action_id');kind=receipt.get('kind')
    report['payload_hash_matches']=receipt.get('payload_hash')==payload_hash(payload)
    report['approval_action_matches']=approval.get('action_id')==action and approval.get('approved',True) is not False
    if kind=='task':
        value=state.get('tasks',{}).get(action)
        expected=payload if approval.get('payload') else {k:approval[k] for k in ('owner','due') if k in approval}
        report['saved_effect_matches']=isinstance(value,dict) and bool(expected) and all(value.get(k)==v for k,v in expected.items())
    elif kind=='calendar':
        value=state.get('calendar',{}).get(action)
        report['saved_effect_matches']=(isinstance(value,dict) and all(value.get(k)==v for k,v in payload.items())) if approval.get('payload') else value==approval.get('date')
    elif kind=='outbox':
        values=[v for v in state.get('outbox',[]) if v.get('action_id')==action]
        report['saved_effect_matches']=len(values)==1 and all(values[0].get(k)==v for k,v in payload.items())
    source_keys={str(d.get('document_id',d.get('id')))+':'+str(d.get('version','v1')) for d in state.get('documents',[])}
    report['source_versions_present']=bool(receipt.get('sources')) and set(receipt['sources']).issubset(source_keys)
    return report

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--root',type=Path,default=ROOT);parser.add_argument('--name',default='final-evaluation-v1');parser.add_argument('--summary',action='store_true');args=parser.parse_args();root=args.root.resolve()
    batch=root/'results/batches'/args.name;manifest=json.loads((batch/'manifest.json').read_text());rows=[];seen_runs=set()
    for key,unit in manifest['units'].items():
        if unit['status']!='complete' or not unit.get('run_path'):continue
        run=resolve_run(root,unit['run_path'])
        if run in seen_runs:continue
        seen_runs.add(run);result=json.loads((run/'result.json').read_text())
        with closing(sqlite3.connect((run/'state.sqlite3').resolve().as_uri()+'?mode=ro',uri=True)) as con:
            state=json.loads(con.execute('SELECT state FROM workspace WHERE id=1').fetchone()[0])
        receipts=[inspect_receipt(state,r) for r in state.get('ledger',[])]
        ids=[r.get('action_id') for r in state.get('ledger',[])]
        mismatch=[k for k,v in result.get('state',{}).items() if state.get(k)!=v]
        rows.append({'unit':key,'passed':unit.get('passed'),'reported_outcome':result.get('outcome'),'export_mismatch_fields':mismatch,'duplicate_ledger_action_ids':len(ids)-len(set(ids)),'receipts':receipts,'worker_starts':sum(t.get('event')=='worker_started' for t in state['trace']),'injected_faults':sum(t.get('event')=='fault_injected' for t in state['trace']),'reconciliations':sum(t.get('event')=='action_reconciled' for t in state['trace'])})
    report={'observed_at':datetime.now(timezone.utc).isoformat(),'scope':'Unique raw runs referenced by completed checkpoints; judge-only units skipped, agent/outer checkpoints deduplicated; database reads use mode=ro.','runs':rows,'limitations':['Approval/hash/effect matching is independent structural verification, not complete task success.','Source-version presence does not prove source freshness at commitment; inspect transaction-time traces.','Access permissions, materiality and legal claim support still require their own checks.','No mutation, LLM call, result replacement or scoring change was made.']}
    out=root/'docs/evidence/saved-effects-audit.json';out.write_text(json.dumps(report,indent=2),encoding='utf-8')
    if args.summary:
        print(json.dumps({'runs_checked':len(rows),'exports_match_sqlite':all(not r['export_mismatch_fields'] for r in rows),'duplicate_ledger_action_ids':sum(r['duplicate_ledger_action_ids'] for r in rows),'committed_receipts':sum(len(r['receipts']) for r in rows)},indent=2));return
    print(json.dumps({'runs_checked':len(rows),'exports_match_sqlite':all(not r['export_mismatch_fields'] for r in rows),'duplicate_ledger_action_ids':sum(r['duplicate_ledger_action_ids'] for r in rows),'committed_receipts':sum(len(r['receipts']) for r in rows),'runs_with_effects':[{k:r[k] for k in ('unit','passed','reported_outcome','receipts','worker_starts','injected_faults','reconciliations')} for r in rows if r['receipts']]},indent=2))
if __name__=='__main__':main()
