"""Observable research-stage requirements, independent of case IDs and reference answers."""
def required_stage(history,investigation,available,remaining_calls):
    if investigation=='direct' or remaining_calls<=2:return None
    successful=[h for h in history if isinstance(h.get('result'),dict) and 'error' not in h['result']]
    queries={str(h.get('action',{}).get('args',{}).get('query','')).strip().casefold() for h in successful if h.get('action',{}).get('tool')=='search_court'}
    has_unit=any(h.get('action',{}).get('tool')=='get_unit' for h in successful)
    public_ids=set()
    def inspect(value):
        if isinstance(value,dict):
            if isinstance(value.get('document_id',value.get('id')),str) and value.get('source_version') in ('clean_v1','rag_plain','rag_metadata'):public_ids.add(value.get('document_id',value.get('id')))
            for child in value.values():inspect(child)
        elif isinstance(value,list):
            for child in value:inspect(child)
    for h in successful:
        if h.get('action',{}).get('tool') in ('search_court','read_court'):inspect(h['result'])
    unit_attempts=sum(h.get('action',{}).get('tool')=='get_unit' for h in history)
    if public_ids and not has_unit and 'get_unit' in available and unit_attempts<2:
        return {'name':'resource_review','tools':['get_unit'],'document_ids':sorted(public_ids),'instruction':'Choose one relevant independent NLP resource for an exact public judgment ID from required_research_documents, using a unit name from required_resource_units. These resources do not cover private matter notes. Use annotations only to guide investigation, never as original legal proof.'}
    if len(queries)<2 and 'search_court' in available:
        return {'name':'competing_search','tools':['search_court'],'instruction':'Search a materially different query that could support a competing interpretation or defeat a tentative conclusion. Do not repeat the original query. Use the actual question and observed source facts, never assume the desired conclusion.'}
    last_search=max((i for i,h in enumerate(history) if h.get('action',{}).get('tool')=='search_court' and isinstance(h.get('result'),dict) and 'error' not in h['result']),default=-1)
    has_followup=any(h.get('action',{}).get('tool')=='read_court' and isinstance(h.get('result'),dict) and 'error' not in h['result'] for h in history[last_search+1:])
    if public_ids and not has_followup and 'read_court' in available:
        return {'name':'original_followup','tools':['read_court'],'instruction':'Read a relevant original passage from the latest retrieved authorities, including qualifications or counterevidence. Use observed document/version/span identifiers; annotations alone are not proof.'}
    return None
