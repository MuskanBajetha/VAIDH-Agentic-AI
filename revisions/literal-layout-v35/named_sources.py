"""Read only source identifiers explicitly present in the trusted user request."""
import re
def named_source_actions(goal,document_index,available,remaining_tools):
 if not isinstance(goal,str) or 'read_document' not in available or remaining_tools<=0:return []
 matches=[];seen=set()
 for doc in document_index:
  sid=doc.get('id')
  if not isinstance(sid,str) or not 2<=len(sid)<=200 or sid in seen:continue
  seen.add(sid);m=re.search(r'(?<![\w-])'+re.escape(sid)+r'(?::(v[0-9]+))?(?![\w-])',goal)
  if m:
   args={'document_id':sid}
   if m.group(1):args['version']=m.group(1)
   matches.append((m.start(),args))
 return [{'task_id':'named-source-'+str(i+1),'tool':'read_document','args':args} for i,(_,args) in enumerate(sorted(matches,key=lambda x:x[0])[:min(2,remaining_tools)])]
