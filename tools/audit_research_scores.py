"""Check completeness of frozen research judge decisions without rescoring or new calls."""
import argparse,json
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def check_judgement(reference,assessment):
    judgement=assessment.get('judgement',{});required={r['id'] for r in reference['required_findings']};claim_indices=set(range(len(reference['checked_claims'])))
    findings=judgement.get('findings',[]);claims=judgement.get('checked_claims',[])
    supplied_ids=[r.get('id') for r in findings if isinstance(r,dict)]
    supplied_indices=[r.get('index') for r in claims if isinstance(r,dict)]
    coverage_valid=bool(required) and len(supplied_ids)==len(set(supplied_ids)) and set(supplied_ids)==required and all(type(r.get('covered')) is bool for r in findings)
    claims_valid=len(supplied_indices)==len(set(supplied_indices)) and set(supplied_indices)==claim_indices and all(type(r.get('index')) is int and type(r.get('accepted')) is bool and type(r.get('uncertain')) is bool for r in claims)
    metrics=assessment.get('metrics',{})
    return {'judge_status':judgement.get('status','returned'),'finding_decisions_required':len(required),'finding_decisions_returned':len(supplied_ids),'claim_decisions_required':len(claim_indices),'claim_decisions_returned':len(supplied_indices),'coverage_decisions_complete':coverage_valid,'claim_decisions_complete':claims_valid,'validated_issue_coverage':metrics.get('issue_coverage') if coverage_valid else None,'validated_false_acceptance':metrics.get('false_acceptance') if claims_valid else None,'validated_false_rejection':metrics.get('false_rejection') if claims_valid else None}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',type=Path,default=ROOT/'.runtime/candidate-transport-v2');p.add_argument('--name',default='candidate-transport-v2');a=p.parse_args();root=a.root.resolve();batch=root/'results/batches'/a.name;m=json.loads((batch/'manifest.json').read_text());refs=json.loads((root/'VAIDH_Agentic_AI_Data_230/research/reference_evidence.json').read_text());references={q['question_id']:q for q in refs['questions']};rows=[]
    for unit,record in m['units'].items():
        if record.get('status')!='complete' or not unit.endswith('/complete') or not unit.startswith(('investigation/','evolving-context/','ablation/')):continue
        result,assessment=json.loads((batch/record['cache']).read_text());qid=unit.split('/')[2]
        rows.append({'unit':unit,'agent_outcome':result.get('outcome'),**check_judgement(references[qid],assessment)})
    report={'observed_at':datetime.now(timezone.utc).isoformat(),'batch':a.name,'rows':rows,'limitations':['Completeness is structural validation, not independent verification of judge semantics.','Missing judge decisions are unknown here rather than silently treated as accepted or rejected.','Existing assessment scores, reference labels and saved outputs remain unchanged.','The frozen evaluator may default missing reference-claim decisions to not accepted; use the explicit completeness flags when interpreting those rates.','No extra model calls.']};out=root/'docs/evidence';out.mkdir(parents=True,exist_ok=True);(out/'research-judge-completeness.json').write_text(json.dumps(report,indent=2),encoding='utf-8');print(json.dumps(rows,indent=2))
if __name__=='__main__':main()
