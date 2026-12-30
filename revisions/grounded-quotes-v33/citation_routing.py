"""Bounded routing of user-supplied exact public citations; no reference answers."""
def prefetch_actions(metadata,available,remaining_tools):
 if 'read_court' not in available or remaining_tools<=0 or not isinstance(metadata,dict):return []
 refs=metadata.get('cited_evidence',[])
 if not isinstance(refs,list):return []
 actions=[];seen=set()
 for ref in refs:
  if not isinstance(ref,dict):continue
  sid=ref.get('document_id');version=ref.get('source_version');start=ref.get('start');end=ref.get('end')
  if not isinstance(sid,str) or not sid or len(sid)>200 or version not in ('clean_v1','rag_plain','rag_metadata') or type(start) is not int or type(end) is not int or not 0<=start<end or end-start>4000:continue
  key=(sid,version,start,end)
  if key in seen:continue
  seen.add(key);actions.append({'task_id':'supplied-citation-'+str(len(actions)+1),'tool':'read_court','args':{'document_id':sid,'version':version,'start':max(0,start-1600),'end':end+1600}})
  if len(actions)>=min(2,remaining_tools):break
 return actions
