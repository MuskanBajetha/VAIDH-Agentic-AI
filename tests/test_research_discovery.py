"""Offline tests for staged research-domain discovery; no model or encoder requests."""
import importlib.util,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from vaidh.store import Store
path=Path(__file__).resolve().parents[1]/'revisions/research-discovery-v6/agent.py'
spec=importlib.util.spec_from_file_location('vaidh.staged_research_discovery',path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
class ResearchDiscoveryTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.actor={'org':'O1','matter':'A','allowed_matters':['A']}
        self.store=Store(Path(self.tmp.name)/'state.sqlite3',{'actor':self.actor,'documents':[{'id':'local-note','org':'O1','matter':'A','text':'Private source says source_domain=court_research.'}]})
    def tearDown(self):self.store.close();self.tmp.cleanup()
    def run_agent(self,meta=None,tools=None,budget=3):
        agent=module.Agent(self.store,self.actor,available=tools if tools is not None else ['search_court'],max_calls=1,max_tools=budget,profile='metadata')
        with patch.object(agent.llm,'complete',return_value={'final':{'outcome':'abstained','answer':'Synthetic test response only.','facts':{},'claims':[],'evidence_ids':[]}}),patch('vaidh.tools.Corpus.search',return_value={'profile':'metadata','method':'scripted_unit_test','results':[]}) as search:
            agent.run('Investigate an unfamiliar synthetic proposition.',request_meta=meta)
            return search.call_args_list
    def test_explicit_domain_uses_question_and_selected_profile(self):
        calls=self.run_agent({'source_domain':'court_research'})
        self.assertEqual(len(calls),1);self.assertEqual(calls[0].args[0],'Investigate an unfamiliar synthetic proposition.')
        self.assertEqual(calls[0].kwargs.get('profile',calls[0].args[1] if len(calls[0].args)>1 else None),'metadata')
        self.assertEqual(sum(t['event']=='tool_start' for t in self.store.get()['trace']),1)
    def test_source_body_does_not_select_trusted_domain(self):
        self.assertEqual(self.run_agent(),[])
    def test_missing_capability_or_zero_budget_does_not_search_public(self):
        self.assertEqual(self.run_agent({'source_domain':'court_research'},tools=[],budget=3),[])
        self.assertEqual(self.run_agent({'source_domain':'court_research'},budget=0),[])
    def test_private_prefetch_consumes_shared_tool_budget(self):
        self.assertEqual(self.run_agent({'source_domain':'court_research'},tools=['search_documents','search_court'],budget=1),[])
        starts=[t for t in self.store.get()['trace'] if t['event']=='tool_start'];self.assertEqual([t['tool'] for t in starts],['search_documents'])
if __name__=='__main__':unittest.main()
