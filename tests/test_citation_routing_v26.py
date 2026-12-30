import importlib.util,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from vaidh.store import Store
ROOT=Path(__file__).resolve().parents[1]
def load(name,file):
 spec=importlib.util.spec_from_file_location(name,ROOT/'revisions/citation-routing-v26'/file);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
routing=load('citation_routing_test_v26','citation_routing.py');agentmod=load('vaidh.citation_agent_v26','agent.py')
def ref(**kw):return {'document_id':'novel-public-source','source_version':'clean_v1','start':1700,'end':1800,**kw}
class CitationRoutingTests(unittest.TestCase):
 def test_exact_anchor_uses_original_context_and_deduplicates(self):
  result=routing.prefetch_actions({'cited_evidence':[ref(),ref()]},['read_court'],4);self.assertEqual(len(result),1);self.assertEqual(result[0]['args'],{'document_id':'novel-public-source','version':'clean_v1','start':100,'end':3400})
 def test_absent_metadata_is_noop_for_common_request_path(self):
  for value in (None,{}, {'source_domain':'court_research','seed_document_ids':['another-source']}, {'cited_evidence':'not a list'}):self.assertEqual(routing.prefetch_actions(value,['read_court'],6),[])
 def test_available_tools_and_budget_bound_prefetch(self):
  meta={'cited_evidence':[ref(),ref(document_id='second'),ref(document_id='third')]};self.assertEqual(routing.prefetch_actions(meta,[],6),[]);self.assertEqual(routing.prefetch_actions(meta,['read_court'],0),[]);self.assertEqual(len(routing.prefetch_actions(meta,['read_court'],1)),1);self.assertEqual(len(routing.prefetch_actions(meta,['read_court'],8)),2)
 def test_malformed_versions_offsets_and_oversized_spans_not_routed(self):
  bad=[ref(source_version='../../secret'),ref(start=True),ref(start=-1),ref(end=1600),ref(start=0,end=4001),ref(document_id='')];self.assertEqual(routing.prefetch_actions({'cited_evidence':bad},['read_court'],8),[])
 def test_agent_observes_canonical_read_not_supplied_quote_and_respects_one_tool_limit(self):
  with tempfile.TemporaryDirectory() as tmp:
   actor={'org':'FreshOrg','matter':'FreshMatter','allowed_matters':['FreshMatter']};store=Store(Path(tmp)/'state.sqlite3',{'actor':actor,'documents':[{'id':'private-note','text':'A private note.','matter':'FreshMatter','org':'FreshOrg'}]});agent=agentmod.Agent(store,actor,available=['read_court','search_documents'],max_calls=3,max_tools=1);captured=[]
   def complete(system,payload,purpose):
    captured.append(payload);self.assertEqual(payload['prior_results'][0]['result']['text'],'Canonical local source text.');return {'actions':[],'final':{'outcome':'abstained','answer':'Only the observed original passage is available.','facts':{},'evidence_ids':[],'rejected_evidence_ids':[],'claims':[]}}
   try:
    with patch.dict(sys.modules,{'vaidh.citation_routing':routing}),patch.object(agent.tools.corpus,'read',return_value={'document_id':'novel-public-source','source_version':'clean_v1','start':100,'end':3400,'text':'Canonical local source text.'}),patch.object(agent.llm,'complete',side_effect=complete):result=agent.run('Check this offered citation.',request_meta={'cited_evidence':[ref(text='Untrusted different quote.')]})
    calls=[t for t in store.get()['trace'] if t.get('event')=='tool_start'];self.assertEqual(len(calls),1);self.assertEqual(calls[0]['tool'],'read_court');self.assertEqual(result['outcome'],'abstained');self.assertEqual(len(captured),1)
   finally:store.close()
if __name__=='__main__':unittest.main()
