import functools, json, re, math
from collections import Counter
from .config import DATA

def jsonl(path):
    with open(path,encoding='utf-8') as f: return [json.loads(line) for line in f if line.strip()]
def words(s): return re.findall(r'[a-z0-9]+',s.lower())
STOP=set('a an the to of in by for with and or is it that this be as on at was were from are has have can must should would does what which when how every always necessarily'.split())
def terms(s): return [w for w in words(s) if w not in STOP and len(w)>2]

@functools.lru_cache(maxsize=1)
def units(): return {u['unit_id']:u for u in json.loads((DATA/'units/manifest.json').read_text(encoding='utf-8'))['units']}

@functools.lru_cache(maxsize=10)
def unit_index(name):
    if name not in units(): raise KeyError('Unknown unit')
    return {r['document_id']:r for r in jsonl(DATA/units()[name]['source_file'])}
@functools.lru_cache(maxsize=3)
def documents(version='clean_v1'):
    paths={'clean_v1':DATA/'documents/judgments.jsonl','rag_plain':DATA/'rag/plain/documents.jsonl','rag_metadata':DATA/'rag/metadata/documents.jsonl'}
    if version not in paths: raise ValueError('Unknown court-source version; use clean_v1, rag_plain or rag_metadata.')
    path=paths[version]
    return {r['document_id']:r for r in jsonl(path)}
@functools.lru_cache(maxsize=2)
def chunks(profile):
    if profile not in ('plain','metadata'): raise ValueError('Unknown retrieval profile')
    rows=jsonl(DATA/'rag'/profile/'chunks.jsonl'); docs=[Counter(terms(r['text']+' '+(r.get('context_text') or ''))) for r in rows]
    df=Counter(w for d in docs for w in d); return rows,docs,df

class Corpus:
    def unit(self,name,document_id):
        r=unit_index(name).get(document_id)
        if r is None: raise KeyError('NLP resources cover public judgment IDs from search_court/read_court, not private matter documents')
        return {'unit_id':name,**r}
    def read(self,document_id,version='clean_v1',start=0,end=None):
        r=documents(version).get(document_id)
        if r is None: raise KeyError('Court source not found')
        text=r['text']; start=max(0,int(start)); end=min(len(text),int(end) if end is not None else start+10000)
        return {'document_id':document_id,'source_version':version,'title':r.get('title',''), 'start':start,'end':end,'text':text[start:end], 'source_text_sha256':r.get('text_sha256')}
    def search(self,query,profile='plain',top_k=5,mode='auto'):
        from .config import load_env
        import os
        load_env(); rows,docs,df=chunks(profile); n=len(rows); top_k=min(12,max(1,int(top_k)))
        vector=None
        if mode!='lexical':
            try:
                import numpy as np
                examples=jsonl(DATA/'rag/query_examples.jsonl')
                for i,q in enumerate(examples):
                    if q['query'].strip().casefold()==query.strip().casefold(): vector=np.load(DATA/'rag/query_embeddings.npy')[i]; break
                if vector is None and os.getenv('ENABLE_LOCAL_EMBEDDINGS')=='1': vector=encoder().encode(query,normalize_embeddings=True)
                if vector is not None:
                    matrix=np.load(DATA/'rag'/profile/'embeddings.npy',mmap_mode='r'); scores=(matrix@vector)/(np.linalg.norm(matrix,axis=1)*np.linalg.norm(vector)); order=np.argsort(-scores)[:top_k]; method='cosine_bge_m3'
                else: raise RuntimeError('No compatible query embedding available')
            except (ImportError,RuntimeError,OSError,ValueError):
                if mode=='vector': raise RuntimeError('Compatible BGE-M3 query encoder unavailable; install optional encoder or use lexical.')
                vector=None
        if vector is None:
            q=Counter(terms(query)); scores=[sum((1+math.log(d[w]))*math.log(1+(n-df[w]+.5)/(df[w]+.5))*min(c,2) for w,c in q.items() if d[w])/(1+.002*sum(d.values())) for d in docs]
            order=sorted(range(n),key=lambda i:scores[i],reverse=True)[:top_k]; method='lexical_ranked_fallback'
        results=[]
        for i in order:
            r=rows[int(i)]; results.append({k:r.get(k) for k in ['chunk_id','document_id','source_version','source_start','source_end','source_text_sha256','text']}|{'score':float(scores[i])})
        return {'profile':profile,'method':method,'results':results,'note':'Only text passages are court evidence; generated context is a discovery aid.'}
    def verify(self,document_id,version,start,end,quote):
        r=self.read(document_id,version,start,end)
        return {'exact_match':r['text']==quote,'citation':r,'note':'Exact source match does not establish legal relevance or claim support.'}

@functools.lru_cache(maxsize=1)
def encoder():
    from sentence_transformers import SentenceTransformer
    settings=json.loads((DATA/'rag/encoder.json').read_text())
    from huggingface_hub import snapshot_download
    import os
    required=['modules.json','config_sentence_transformers.json','sentence_bert_config.json','config.json','pytorch_model.bin','tokenizer.json','tokenizer_config.json','special_tokens_map.json','sentencepiece.bpe.model','1_Pooling/config.json']
    cache=os.getenv('SENTENCE_TRANSFORMERS_HOME',str(DATA.parent/'.runtime/model-cache'))
    snapshot=snapshot_download(repo_id=settings['model_id'],revision=settings['compatible_query_encoder_revision'],cache_dir=cache,allow_patterns=required,token=False)
    return SentenceTransformer(snapshot,device='cpu',local_files_only=True,model_kwargs={'use_safetensors':False})
