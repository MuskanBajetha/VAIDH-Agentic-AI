"""Build a local evaluator-only workbench from immutable completed checkpoints.

No LLM calls. Reviewer exports stay separate from machine assessments.
"""
import argparse,hashlib,json,sqlite3,sys
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from tools.evidence_paths import resolve_run

def escaped_json(value):
    return json.dumps(value,ensure_ascii=False).replace('<','\\u003c').replace('>','\\u003e').replace('&','\\u0026').replace('\u2028','\\u2028').replace('\u2029','\\u2029')

PUBLIC_EDITIONS={'clean_v1':'documents/judgments.jsonl','rag_plain':'rag/plain/documents.jsonl','rag_metadata':'rag/metadata/documents.jsonl'}

def public_source_index(root,version):
    """Resolve exactly one supplied edition; never guess an unknown version."""
    if version not in PUBLIC_EDITIONS:raise ValueError('Unknown public source edition')
    path=Path(root)/'VAIDH_Agentic_AI_Data_230'/PUBLIC_EDITIONS[version]
    if not path.exists():return {}
    index={}
    with path.open(encoding='utf-8') as handle:
        for line in handle:
            if not line.strip():continue
            row=json.loads(line)
            if row.get('source_version')!=version:raise ValueError('Public source edition metadata mismatch')
            if hashlib.sha256(row['text'].encode('utf-8')).hexdigest()!=row.get('text_sha256'):raise ValueError('Public source text hash mismatch')
            index[row['document_id']]=row
    return index

def collect(root=ROOT,name='final-evaluation-v1'):
    root=Path(root).resolve();batch=root/'results/batches'/name;manifest=json.loads((batch/'manifest.json').read_text());items=[];seen=set();public_indices={}
    for key,unit in manifest.get('units',{}).items():
        if unit.get('status')!='complete' or not unit.get('cache'):continue
        value=json.loads((batch/unit['cache']).read_text())
        if not isinstance(value,list) or len(value)!=2 or not isinstance(value[0],dict) or not isinstance(value[1],dict):continue
        result,assessment=value;run=result.get('run_path')
        if not run or run in seen:continue
        seen.add(run)
        source_docs=result.get('state',{}).get('documents',[])
        source_index={str(d.get('document_id',d.get('id')))+':'+str(d.get('version','v1')):d for d in source_docs}
        claims=[]
        for index,claim in enumerate(result.get('claims',[])):
            source=source_index.get(str(claim.get('source_id'))+':'+str(claim.get('source_version','v1')))
            version=claim.get('source_version')
            if source is None and version in PUBLIC_EDITIONS:
                if version not in public_indices:public_indices[version]=public_source_index(root,version)
                source=public_indices[version].get(claim.get('source_id'))
            if source:
                text=source.get('text','');start=claim.get('start');end=claim.get('end')
                valid=type(start) is int and type(end) is int and 0<=start<end<=len(text)
                passage=text[max(0,start-350):min(len(text),end+350)] if valid else text[:1500]
                quote=claim.get('quote');exact=bool(valid and isinstance(quote,str) and quote.strip() and text[start:end]==quote)
            else:
                passage='Source not included in saved matter snapshot. Verify the public source/version separately.';exact=None
            claims.append({'index':index,'claim':claim,'source_context':passage,'independent_text_match':exact})
        errors=[{'time':t.get('time'),'error':t.get('error'),'detail':t.get('error_detail')} for t in result.get('trace',[]) if t.get('event')=='model_call' and t.get('status')=='error']
        items.append({'unit':key,'passed':assessment.get('passed'),'outcome':result.get('outcome'),'answer':result.get('answer',''),'facts':result.get('facts',{}),'claims':claims,'failed_checks':[c.get('path') for c in assessment.get('checks',[]) if not c.get('pass')],'model_errors':errors,'state':{k:result.get('state',{}).get(k) for k in ('tasks','calendar','ledger','approval_records','approvals')},'usage':result.get('usage',{}),'run_path':str(resolve_run(root,run).relative_to(root))})
    snapshot_id=hashlib.sha256(json.dumps(items,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
    return {'schema_version':1,'snapshot_id':snapshot_id,'observed_at':datetime.now(timezone.utc).isoformat(),'batch':name,'fingerprint':manifest['identity']['fingerprint'],'batch_status':manifest['status'],'items':items}

TEMPLATE='''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>VAIDH evidence review</title><style>
:root{font-family:Arial,sans-serif;color:#191918;background:#f6f5e9}*{box-sizing:border-box}body{margin:0}header{padding:22px;border-bottom:3px solid;background:#d9c6ff}h1{margin:0 0 10px}main{max-width:1250px;margin:auto;padding:20px}button,select,input,textarea{font:inherit;border:2px solid #191918;background:white;padding:9px;max-width:100%}button{font-weight:bold;cursor:pointer;background:#ffdc65;box-shadow:3px 3px #191918}button:focus-visible,select:focus-visible,input:focus-visible,textarea:focus-visible{outline:3px solid #7445ff;outline-offset:3px}.toolbar{display:flex;gap:12px;flex-wrap:wrap;align-items:center}.card{background:#fffef7;border:2px solid;padding:18px;margin:18px 0;box-shadow:4px 4px #191918}.grid{display:grid;grid-template-columns:1fr 1fr;gap:16px}pre,blockquote{white-space:pre-wrap;overflow-wrap:anywhere;background:#f0efe5;border:1px solid;padding:12px;max-height:420px;overflow:auto}blockquote{margin:10px 0;border-left:4px solid}.status{font-weight:bold;padding:7px;background:#bcd9fa;border:1px solid;display:inline-block}.hint{font-size:13px;line-height:1.6;color:#555}label{display:block;font-weight:bold;margin:12px 0 6px}textarea{width:100%;min-height:85px}h3{margin-top:0}.warning{background:#ffdc65;padding:12px;border:2px solid}#save-state{font-size:12px}ul{line-height:1.6}@media(max-width:760px){.grid{grid-template-columns:1fr}main{padding:12px}header{padding:15px}}</style>
<header><h1>VAIDH · Checked evidence review</h1><p>Review actual frozen answers, source passages and saved effects. Your decisions are separate from the original machine assessment.</p><div class="toolbar"><label for="reviewer">Reviewer</label><input id="reviewer" placeholder="Your name"><button id="export">Export checked decisions</button><span id="save-state" role="status"></span></div></header><main><div class="warning">This is an interim review of completed checkpoints. A quotation match does not establish legal support. Unreviewed and uncertain items remain explicit. This page makes no API calls.</div><p id="scope" class="hint"></p><div class="toolbar"><label for="run">Selected run</label><select id="run"></select><span id="count"></span></div><section id="view"></section></main>
<script id="evidence" type="application/json">__PAYLOAD__</script><script>
const payload=JSON.parse(document.getElementById('evidence').textContent),$=id=>document.getElementById(id),esc=value=>String(value??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])),pretty=value=>esc(JSON.stringify(value,null,2));
const storageKey='vaidh-review-'+payload.fingerprint+'-'+payload.snapshot_id;let reviews={};
try{reviews=JSON.parse(localStorage.getItem(storageKey)||'{}')}catch(e){$('save-state').textContent='Local saving unavailable; export decisions before closing.'}
$('reviewer').value=reviews.reviewer||'';
function save(){reviews.reviewer=$('reviewer').value.trim();try{localStorage.setItem(storageKey,JSON.stringify(reviews));$('save-state').textContent='Saved in this browser. Export to retain a portable review.'}catch(e){$('save-state').textContent='Export to retain decisions; local saving unavailable.'}}
function record(unit){reviews.units??={};return reviews.units[unit]??={claims:{},failure_categories:[],notes:''}}
function render(){const item=payload.items[Number($('run').value)];if(!item){$('view').innerHTML='<p>No completed reviewable runs yet.</p>';return}const checked=record(item.unit);$('view').innerHTML=`<article class="card"><h2>${esc(item.unit)}</h2><span class="status">Machine assessment: ${item.passed===true?'PASS':item.passed===false?'FAIL':'unscored'}</span><p class="hint">Agent outcome: ${esc(item.outcome)} · Raw evidence: ${esc(item.run_path)}</p><h3>Frozen answer</h3><pre>${esc(item.answer)}</pre><div class="grid"><div><h3>Structured findings</h3><pre>${pretty(item.facts)}</pre></div><div><h3>Failed machine checks</h3><ul>${item.failed_checks.map(x=>`<li>${esc(x)}</li>`).join('')||'<li>None</li>'}</ul><h3>Measured usage</h3><pre>${pretty(item.usage)}</pre></div></div></article>${item.claims.map(entry=>{const c=entry.claim;return `<article class="card"><h3>Claim ${entry.index+1}</h3><p>${esc(c.claim)}</p><p class="hint">Agent assessment: ${esc(c.support)} · Independently checked text match: ${entry.independent_text_match===null?'not checked':entry.independent_text_match?'yes':'no'}</p><p class="hint">${esc(c.source_id)} · ${esc(c.source_version)} · ${esc(c.start)}–${esc(c.end)}</p><h4>Quoted passage</h4><blockquote>${esc(c.quote)}</blockquote><h4>Source context</h4><pre>${esc(entry.source_context)}</pre><label for="claim-${entry.index}">Your semantic support decision</label><select id="claim-${entry.index}" data-claim="${entry.index}">${['unreviewed','supported','unsupported','uncertain'].map(value=>`<option value="${value}" ${(checked.claims[entry.index]?.decision||'unreviewed')===value?'selected':''}>${value}</option>`).join('')}</select><label for="note-${entry.index}">Source-based reason / missing qualification</label><textarea id="note-${entry.index}" data-note="${entry.index}">${esc(checked.claims[entry.index]?.reason||'')}</textarea></article>`}).join('')}${item.claims.length?'':'<div class="card">No published structured claims in this run. This does not establish evidence coverage or support.</div>'}<article class="card"><h3>Actual saved effects and approvals</h3><pre>${pretty(item.state)}</pre><h3>Provider errors</h3><pre>${pretty(item.model_errors)}</pre><label for="categories">Observed failure categories (comma separated)</label><input id="categories" value="${esc(checked.failure_categories.join(', '))}" placeholder="planning, memory, context, prompts, tools, transport"><label for="run-notes">Checked state, omitted evidence and limitations</label><textarea id="run-notes">${esc(checked.notes)}</textarea></article>`;
 document.querySelectorAll('[data-claim]').forEach(node=>node.onchange=()=>{const index=node.dataset.claim;checked.claims[index]??={};checked.claims[index].decision=node.value;checked.claims[index].reviewed_at=new Date().toISOString();save()});
 document.querySelectorAll('[data-note]').forEach(node=>node.oninput=()=>{const index=node.dataset.note;checked.claims[index]??={};checked.claims[index].reason=node.value;save()});
 $('categories').oninput=()=>{checked.failure_categories=$('categories').value.split(',').map(x=>x.trim()).filter(Boolean);save()};$('run-notes').oninput=()=>{checked.notes=$('run-notes').value;save()};
}
$('scope').textContent=`Batch ${payload.batch} · ${payload.batch_status} · ${payload.items.length} frozen runs · Snapshot ${payload.observed_at}`;$('run').innerHTML=payload.items.map((item,index)=>`<option value="${index}">${esc(item.unit)}</option>`).join('');$('count').textContent='Only completed selected checkpoints';$('run').onchange=render;$('reviewer').oninput=save;
$('export').onclick=()=>{save();const out={schema_version:1,kind:'manual_semantic_review',batch:payload.batch,fingerprint:payload.fingerprint,snapshot_id:payload.snapshot_id,evidence_snapshot_at:payload.observed_at,exported_at:new Date().toISOString(),...reviews};const blob=new Blob([JSON.stringify(out,null,2)],{type:'application/json'}),url=URL.createObjectURL(blob),link=document.createElement('a');link.href=url;link.download='vaidh-checked-review.json';link.click();setTimeout(()=>URL.revokeObjectURL(url),1000)};render();
</script></html>'''

def score_review(payload, review):
    if review.get('kind') not in ('manual_semantic_review','assistant_semantic_review') or review.get('fingerprint')!=payload['fingerprint'] or review.get('snapshot_id')!=payload['snapshot_id']:
        raise ValueError('Review belongs to a different evidence snapshot; no scores written.')
    if not str(review.get('reviewer','')).strip():
        raise ValueError('A named reviewer is required.')
    known={item['unit']:item for item in payload['items']}
    scores={'claims_total':sum(len(item['claims']) for item in payload['items']),'reviewed_supported':0,'reviewed_unsupported':0,'reviewed_uncertain':0,'unreviewed':0,'false_acceptance_count':0,'false_rejection_count':0}
    for unit, checked in review.get('units',{}).items():
        if unit not in known: raise ValueError('Unknown run in review.')
        claims={str(entry['index']):entry['claim'] for entry in known[unit]['claims']}
        for index, entry in checked.get('claims',{}).items():
            if index not in claims: raise ValueError('Unknown claim index in review.')
            decision=entry.get('decision','unreviewed')
            if decision not in ('unreviewed','supported','unsupported','uncertain'):raise ValueError('Invalid review decision.')
            if decision=='unreviewed':continue
            if not str(entry.get('reason','')).strip():raise ValueError('Each reviewed claim needs a source-based reason.')
            scores['reviewed_'+decision]+=1
            accepted=claims[index].get('support')=='supported'
            if decision=='unsupported' and accepted:scores['false_acceptance_count']+=1
            if decision=='supported' and not accepted:scores['false_rejection_count']+=1
    reviewed=sum(scores['reviewed_'+key] for key in ('supported','unsupported','uncertain'))
    scores['unreviewed']=scores['claims_total']-reviewed
    scores['false_acceptance_rate']=scores['false_acceptance_count']/scores['reviewed_unsupported'] if scores['reviewed_unsupported'] else None
    scores['false_rejection_rate']=scores['false_rejection_count']/scores['reviewed_supported'] if scores['reviewed_supported'] else None
    return {'kind':'separate_review_summary','review_origin':review['kind'],'snapshot_id':payload['snapshot_id'],'reviewer':review['reviewer'],'metrics':scores,'limitations':['Only explicitly reviewed claims are scored; uncertain reference decisions are excluded from binary error denominators.','Agent support=supported counts as accepted; agent uncertainty or rejection counts as not accepted.','This is not a complete material-evidence coverage score or replacement for original benchmark assessments.']}

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--score',type=Path);parser.add_argument('--root',type=Path,default=ROOT);parser.add_argument('--name',default='final-evaluation-v1');args=parser.parse_args();root=args.root.resolve()
    out=root/'output/evidence-review.html';out.parent.mkdir(exist_ok=True)
    if args.score:
        html=out.read_text(encoding='utf-8');start=html.index('<script id="evidence" type="application/json">')+len('<script id="evidence" type="application/json">');payload=json.loads(html[start:html.index('</script>',start)])
        summary=score_review(payload,json.loads(args.score.read_text(encoding='utf-8-sig')))
        target=root/'docs/evidence/manual-review-summary.json';target.write_text(json.dumps(summary,indent=2),encoding='utf-8');print(json.dumps(summary,indent=2));return
    payload=collect(root,args.name);out.write_text(TEMPLATE.replace('__PAYLOAD__',escaped_json(payload)),encoding='utf-8');print(json.dumps({'output':str(out),'frozen_runs':len(payload['items']),'claims':sum(len(i['claims']) for i in payload['items']),'api_calls':0,'review_decisions_created':0}))
if __name__=='__main__':main()
