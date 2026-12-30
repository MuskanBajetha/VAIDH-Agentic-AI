"""Summarise genuine selected failures without changing scores or calling a model."""
import argparse,json,sqlite3
from collections import Counter
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',type=Path,default=ROOT/'.runtime/candidate-transport-v2')
    parser.add_argument('--name',default='candidate-transport-v2')
    args=parser.parse_args();root=args.root.resolve();batch=root/'results/batches'/args.name
    manifest=json.loads((batch/'manifest.json').read_text());rows=[]
    for unit,record in manifest['units'].items():
        if record.get('status')!='complete' or record.get('passed') is not False:continue
        cached=json.loads((batch/record['cache']).read_text())
        if not isinstance(cached,list) or len(cached)!=2:continue
        result,assessment=cached
        if not isinstance(result,dict) or not isinstance(assessment,dict):continue
        trace=result.get('trace',[]);effects=result.get('state',{}).get('ledger',[])
        checks=[c['path'] for c in assessment.get('checks',[]) if not c.get('pass')]
        flags=[]
        if any(t.get('event')=='worker_timeout' for t in trace):flags.append('worker_timeout')
        if any(t.get('event')=='output_format_repair' for t in trace):flags.append('local_output_repair')
        if any(t.get('event')=='model_call' and t.get('status')=='error' for t in trace):flags.append('provider_error')
        if effects and 'outcome' in checks:flags.append('persisted_effect_with_failed_outcome')
        if any(c.startswith('facts.') for c in checks):flags.append('structured_fact_check_failed')
        if any(c.startswith('evidence_ids') for c in checks):flags.append('evidence_check_failed')
        rows.append({'unit':unit,'run_path':record.get('run_path'),'outcome':result.get('outcome'),'answer':result.get('answer'),'failed_checks':checks,'observed_flags':flags,'committed_effects':len(effects),'local_output_repairs':sum(t.get('event')=='output_format_repair' for t in trace),'model_calls':result.get('usage',{}).get('model_calls'),'elapsed_seconds':result.get('usage',{}).get('elapsed_seconds')})
    report={'observed_at':datetime.now(timezone.utc).isoformat(),'batch':args.name,'status':manifest['status'],'failed_selected_units':len(rows),'flag_counts':dict(Counter(f for r in rows for f in r['observed_flags'])),'rows':rows,'limitations':['Flags are direct observations, not exclusive causal diagnoses.','A committed effect does not prove complete goal success, current authority, correct source semantics or permission.','Scores and failures remain unchanged. No retries or new model calls were made.']}
    out=root/'docs/evidence';out.mkdir(parents=True,exist_ok=True)
    (out/'selected-failure-triage.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps({k:report[k] for k in ('status','failed_selected_units','flag_counts')},indent=2))
if __name__=='__main__':main()
