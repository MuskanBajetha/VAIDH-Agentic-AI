"""Evaluation-only reference-document ranking proxies for verified fresh query vectors.

Never imported by the agent, tools registry or prompt optimiser.
"""
import csv,json
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]

def main():
    path=ROOT/'docs/evidence/fresh-query-vector-audit.json'
    if not path.exists():raise SystemExit('Fresh-query encoder validation is not finished.')
    audit=json.loads(path.read_text())
    if audit.get('status')!='compatible_encoder_verified':raise SystemExit('Encoder compatibility is not verified; no retrieval scores written.')
    refs=json.loads((ROOT/'VAIDH_Agentic_AI_Data_230/research/reference_evidence.json').read_text())
    evidence={row['evidence_id']:row for row in refs['evidence']};questions={row['question_id']:row for row in refs['questions']};rows=[]
    for run in audit['retrieval_runs']:
        question=questions[run['question_id']];needed={e for finding in question['required_findings'] for e in finding['evidence_ids']};expected={evidence[e]['document_id'] for e in needed}
        returned=[hit['document_id'] for hit in run['results']];matches=expected&set(returned);first=next((index for index,doc in enumerate(returned,1) if doc in expected),None)
        rows.append({'question_id':run['question_id'],'profile':run['profile'],'method':run['method'],'top_k':len(returned),'reference_documents_found':len(matches),'reference_documents_total':len(expected),'reference_document_recall':len(matches)/len(expected) if expected else None,'first_reference_document_rank':first,'reciprocal_first_reference_rank':1/first if first else 0,'all_returned_spans_exact':all(hit['source_span_exact'] for hit in run['results'])})
    out=ROOT/'docs/evidence';report={'observed_at':datetime.now(timezone.utc).isoformat(),'scope':'Standalone matched full R01/R02 query vectors on both saved profiles; no LLM investigation, no model-generated rewrite.','source':path.name,'rows':rows,'limitations':['These are reference-document identity proxies, not semantic passage relevance, material-evidence coverage or legal claim support.','A relevant judgment can contain irrelevant passages; a document hit alone is not successful investigation.','Clean and retrieval source-version offsets are not treated as interchangeable.','Reference labels are evaluator-only and were not used to encode or retrieve the queries.','No original result, reference label or batch score was changed.']};(out/'fresh-vector-reference-document-proxies.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    with (out/'fresh-vector-reference-document-proxies.csv').open('w',encoding='utf-8',newline='') as handle:
        writer=csv.DictWriter(handle,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
    print(json.dumps(report,indent=2))
if __name__=='__main__':main()
