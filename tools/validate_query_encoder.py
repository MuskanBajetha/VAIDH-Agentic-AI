"""Validate compatible CPU query encoding in an isolated optional environment.

Writes supplementary retrieval evidence only; never edits supplied vectors/data.
"""
import argparse,json,time
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/'VAIDH_Agentic_AI_Data_230'

def lines(path):return [json.loads(line) for line in path.read_text(encoding='utf-8').splitlines() if line.strip()]

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--local-only',action='store_true');args=parser.parse_args()
    import numpy as np
    from sentence_transformers import SentenceTransformer
    config=json.loads((DATA/'rag/encoder.json').read_text())
    print('Loading the specified compatible BGE-M3 revision on CPU.',flush=True)
    from huggingface_hub import snapshot_download
    required=['modules.json','config_sentence_transformers.json','sentence_bert_config.json','config.json','pytorch_model.bin','tokenizer.json','tokenizer_config.json','special_tokens_map.json','sentencepiece.bpe.model','1_Pooling/config.json']
    snapshot=snapshot_download(repo_id=config['model_id'],revision=config['compatible_query_encoder_revision'],cache_dir=str(ROOT/'.runtime/model-cache'),allow_patterns=required,local_files_only=args.local_only,token=False)
    print('Loading only the pinned local snapshot; optional converted/ONNX weights excluded.',flush=True)
    encoder=SentenceTransformer(snapshot,device='cpu',local_files_only=True,model_kwargs={'use_safetensors':False})
    examples=lines(DATA/'rag/query_examples.jsonl');expected=np.load(DATA/'rag/query_embeddings.npy',allow_pickle=False)
    started=time.perf_counter();encoded=encoder.encode([row['query'] for row in examples],normalize_embeddings=True,convert_to_numpy=True,show_progress_bar=False)
    cosine=np.sum(encoded*expected,axis=1)/(np.linalg.norm(encoded,axis=1)*np.linalg.norm(expected,axis=1))
    verification={'dimension':int(encoded.shape[1]),'example_count':len(examples),'minimum_cosine_to_supplied_queries':float(cosine.min()),'per_query_cosine':[{'query_id':row['query_id'],'cosine':float(score)} for row,score in zip(examples,cosine)],'threshold':0.9999,'passed':bool(encoded.shape==expected.shape and np.isfinite(cosine).all() and cosine.min()>=0.9999),'encoding_seconds':round(time.perf_counter()-started,4)}
    if not verification['passed']:
        output={'observed_at':datetime.now(timezone.utc).isoformat(),'compatibility':verification,'retrieval_runs':[],'status':'incompatible_encoder_outputs'}
    else:
        questions=[q for q in lines(DATA/'research/questions.jsonl') if q['question_id'] in ('R01','R02')]
        vectors=encoder.encode([q['question'] for q in questions],normalize_embeddings=True,convert_to_numpy=True,show_progress_bar=False)
        runs=[]
        for profile in ('plain','metadata'):
            matrix=np.load(DATA/'rag'/profile/'embeddings.npy',mmap_mode='r',allow_pickle=False);rows=lines(DATA/'rag'/profile/'chunks.jsonl');docs={d['document_id']:d for d in lines(DATA/'rag'/profile/'documents.jsonl')};norms=np.linalg.norm(matrix,axis=1)
            for question,vector in zip(questions,vectors):
                begin=time.perf_counter();scores=matrix@vector/(norms*np.linalg.norm(vector));rank=np.argsort(-scores)[:10];hits=[]
                for index in rank:
                    row=rows[int(index)];text=docs[row['document_id']]['text'];hits.append({k:row.get(k) for k in ('chunk_id','document_id','source_version','source_start','source_end','text')}|{'score':float(scores[index]),'source_span_exact':text[row['source_start']:row['source_end']]==row['text']})
                runs.append({'question_id':question['question_id'],'query':question['question'],'profile':profile,'method':'cosine_bge_m3_fresh_query','results':hits,'ranking_seconds':round(time.perf_counter()-begin,6)})
        output={'observed_at':datetime.now(timezone.utc).isoformat(),'status':'compatible_encoder_verified','model':config['model_id'],'revision':config['compatible_query_encoder_revision'],'device':'cpu','compatibility':verification,'retrieval_runs':runs,'llm_calls':0,'limitations':['Supplementary retrieval demonstration, not completed live investigation-strategy evaluation.','Semantic relevance and legal-support grading are outstanding.','Original frozen batch retains its original disabled-encoder configuration.','Cosine ranking timings omit model loading/query encoding and are not end-to-end latency.']}
    folder=ROOT/'docs/evidence';folder.mkdir(exist_ok=True);path=folder/'fresh-query-vector-audit.json';path.write_text(json.dumps(output,indent=2,ensure_ascii=False),encoding='utf-8');print(json.dumps({'status':output['status'],'compatibility':verification,'retrieval_runs':len(output['retrieval_runs']),'output':str(path)},indent=2),flush=True)
if __name__=='__main__':main()
