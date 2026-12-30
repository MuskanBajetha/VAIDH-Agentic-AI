"""Offline supplied-query retrieval demonstration; no LLM calls or evaluation labels."""
import json
import sys
import time
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from vaidh.corpus import Corpus,jsonl,units
from vaidh.config import DATA

def main():
    corpus=Corpus();queries=jsonl(DATA/'rag/query_examples.jsonl');runs=[]
    for query in queries:
        for profile in ('plain','metadata'):
            for mode in ('vector','lexical'):
                started=time.perf_counter();result=corpus.search(query['query'],profile,5,mode)
                elapsed=time.perf_counter()-started
                checked=[]
                for item in result['results']:
                    verify=corpus.verify(item['document_id'],item['source_version'],item['source_start'],item['source_end'],item['text'])
                    checked.append({**item,'source_span_exact':verify['exact_match']})
                runs.append({'query_id':query['query_id'],'query':query['query'],'profile':profile,'requested_mode':mode,'method':result['method'],'elapsed_seconds':round(elapsed,6),'results':checked})
    comparison=[]
    for query in queries:
        selected=[r for r in runs if r['query_id']==query['query_id']]
        vector={r['profile']:r for r in selected if r['requested_mode']=='vector'}
        ids=lambda r:{x['document_id'] for x in r['results']}
        comparison.append({'query_id':query['query_id'],'vector_top5_shared_document_count':len(ids(vector['plain']) & ids(vector['metadata'])),'plain_top1_document':vector['plain']['results'][0]['document_id'],'metadata_top1_document':vector['metadata']['results'][0]['document_id']})
    sample_doc=runs[0]['results'][0]['document_id']
    resources=[]
    for name in units():
        row=corpus.unit(name,sample_doc)
        resources.append({'unit_id':name,'document_id':sample_doc,'loaded':row['document_id']==sample_doc,'fields':sorted(row)})
    report={'observed_at':datetime.now(timezone.utc).isoformat(),'scope':'Four supplied ungraded loading examples, both retrieval profiles, vector versus lexical. Not the R01/R02 live investigation comparison.','encoder':json.loads((DATA/'rag/encoder.json').read_text()),'query_encoding':'Reused supplied compatible BGE-M3 query vectors; no new encoder or embeddings generated.','llm_calls':0,'runs':runs,'profile_overlap':comparison,'independent_units':resources,'all_source_spans_exact':all(x['source_span_exact'] for r in runs for x in r['results']),'limitations':['No semantic relevance or legal-support grading was performed.','Overlap is descriptive and is not retrieval quality.','First-run timings include loading/caching and are not matched latency benchmarks.','New arbitrary queries still lack the optional compatible encoder.']}
    out=ROOT/'docs/evidence/offline-retrieval-examples.json';out.write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8')
    print(json.dumps({'searches':len(runs),'vector_searches':sum(r['method']=='cosine_bge_m3' for r in runs),'lexical_searches':sum(r['method']=='lexical_ranked_fallback' for r in runs),'source_spans_checked':sum(len(r['results']) for r in runs),'all_source_spans_exact':report['all_source_spans_exact'],'independent_units_loaded':sum(r['loaded'] for r in resources),'profile_overlap':comparison,'output':str(out)},indent=2))
if __name__=='__main__':main()
