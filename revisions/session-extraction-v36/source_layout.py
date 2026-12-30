"""Recover exact original spans across whitespace/PDF Latin ligature layout only."""
import copy
from .research_synthesis import evidence_for_writer
LIGATURES={'\ufb00':'ff','\ufb01':'fi','\ufb02':'fl','\ufb03':'ffi','\ufb04':'ffl','\ufb05':'st','\ufb06':'st'}
def normalized(text):
 output=[];positions=[]
 for index,char in enumerate(text):
  for part in LIGATURES.get(char,char):
   if part.isspace():
    if output and output[-1]==' ':positions[-1]=(positions[-1][0],index+1)
    else:output.append(' ');positions.append((index,index+1))
   else:output.append(part);positions.append((index,index+1))
 return ''.join(output),positions

def literal_span(text,quote):
 if not isinstance(text,str) or not isinstance(quote,str):return None
 sought,_=normalized(quote);sought=sought.strip()
 if not 30<=len(sought)<=4000:return None
 haystack,positions=normalized(text);start=haystack.find(sought)
 if start<0 or haystack.find(sought,start+1)>=0:return None
 lo=positions[start][0];hi=positions[start+len(sought)-1][1];literal=text[lo:hi]
 # Reject matches beginning or ending inside an expanded ligature.
 if normalized(literal)[0].strip()!=sought:return None
 return {'start':lo,'end':hi,'quote':literal}

def align_claims(claims,history,aliases):
 sources=evidence_for_writer(history,14000)['sources'];result=copy.deepcopy(claims);changed=[]
 for i,c in enumerate(result):
  if not isinstance(c,dict):continue
  sid=aliases.get(c.get('source_id'),c.get('source_id'));matches={}
  for source in sources:
   if source['document_id']!=sid or source['source_version']!=c.get('source_version'):continue
   span=literal_span(source['text'],c.get('quote'))
   if span:
    span.update(start=span['start']+source['start'],end=span['end']+source['start']);matches[(span['start'],span['end'],span['quote'])]=span
  if len(matches)!=1:continue
  span=next(iter(matches.values()))
  if span['quote']==c.get('quote'):continue
  c.setdefault('original_model_quote',c.get('quote'));c['original_model_start']=c.get('start');c['original_model_end']=c.get('end');c.update(span);c['source_id']=sid;c['citation_grounding']='literal_layout';changed.append(i)
 return result,changed
