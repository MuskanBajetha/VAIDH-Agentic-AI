"""Align draft quotations to observed original text; never invent evidence or scores."""
import copy,json
from .corpus import terms
from .research_synthesis import evidence_for_writer
from .literal_excerpts import literal_excerpt
PROMPT="""Align each draft claim to a permitted observed quote anchor. Choose only an allowed anchor for that claim, and only if the quoted passage is evidence for the claim as phrased. Distinguish an assertion by a party from proof that the asserted event occurred. Use no_match if no offered passage fits or a material qualification would be missing. Do not rewrite claims, facts, outcomes or source dispositions. Do not infer legal truth from a quotation. No tools or future work are requested. Return the matches schema only."""

def prepare(claims,history,aliases):
 observed=evidence_for_writer(history,14000);anchors=observed['quote_anchors'];requests=[];selected={}
 for index,c in enumerate(claims):
  if not isinstance(c,dict):continue
  sid=aliases.get(c.get('source_id'),c.get('source_id'));version=c.get('source_version');quote=c.get('quote','')
  sources=[s for s in observed['sources'] if s['document_id']==sid and s['source_version']==version]
  if not sources:continue
  if isinstance(quote,str) and quote and any(s['text'].count(quote)==1 or literal_excerpt(s['text'],quote) is not None for s in sources):continue
  candidates=[a for a in anchors if a['source_id']==sid and a['source_version']==version]
  query=set(terms(str(c.get('claim',''))+' '+str(quote)));candidates.sort(key=lambda a:(-len(query&set(terms(a['quote']))),a['start'],a['end']))
  allowed=[]
  for a in candidates[:3]:
   if a['quote_anchor'] not in selected and len(json.dumps(list(selected.values())+[a],ensure_ascii=False))>8500:continue
   selected[a['quote_anchor']]=a;allowed.append(a['quote_anchor'])
  if allowed:requests.append({'claim_index':index,'claim':str(c.get('claim',''))[:450],'source_id':sid,'source_version':version,'original_support':c.get('support'),'allowed_anchors':allowed})
  if len(requests)>=8:break
 return {'requests':requests,'quote_anchors':list(selected.values())}

def schema(payload):
 from .native_schema import obj
 # Keep Groq serving grammar unambiguous; pairing is enforced again locally.
 indices=[r['claim_index'] for r in payload['requests']]
 choices=list(dict.fromkeys(q for r in payload['requests'] for q in r['allowed_anchors']))+['no_match']
 item=obj({'claim_index':{'type':'integer','enum':indices},'quote_anchor':{'type':'string','enum':choices}})
 return obj({'matches':{'type':'array','items':item,'minItems':len(indices),'maxItems':len(indices)}})

def apply(claims,payload,response):
 from .native_schema import validate,NativeWireError
 validate(response,schema(payload));index={r['claim_index']:r for r in payload['requests']};anchors={a['quote_anchor']:a for a in payload['quote_anchors']};matches=response['matches']
 if len(matches)!=len(index) or {m['claim_index'] for m in matches}!=set(index):raise NativeWireError('Missing or duplicate grounding decisions')
 result=copy.deepcopy(claims);changed=[]
 for match in matches:
  i=match['claim_index'];qid=match['quote_anchor'];request=index[i]
  if qid=='no_match':continue
  anchor=anchors.get(qid)
  if anchor is None or qid not in request['allowed_anchors'] or anchor['source_id']!=request['source_id'] or anchor['source_version']!=request['source_version']:raise NativeWireError('Unobserved or cross-source grounding anchor')
  if type(anchor['start']) is not int or type(anchor['end']) is not int or anchor['start']<0 or anchor['end']<=anchor['start'] or not isinstance(anchor['quote'],str) or anchor['end']-anchor['start']!=len(anchor['quote']):raise NativeWireError('Invalid grounding span')
  claim=result[i];claim.setdefault('original_model_quote',claim.get('quote'));claim['original_model_start']=claim.get('start');claim['original_model_end']=claim.get('end');claim.update({k:anchor[k] for k in ('source_id','source_version','start','end','quote')});claim['citation_grounding']='observed_anchor';changed.append(i)
 return result,changed
