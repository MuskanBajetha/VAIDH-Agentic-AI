import importlib.util,tempfile,unittest,sys
from pathlib import Path
from unittest.mock import patch
from vaidh.store import Store
ROOT=Path(__file__).resolve().parents[1]
def load(name,file):
 spec=importlib.util.spec_from_file_location(name,ROOT/'revisions/research-synthesis-v13'/file);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
helper=load('research_synthesis_test','research_synthesis.py');wire=load('research_final_wire_test','native_schema.py');agent_module=load('vaidh.synthesis_agent_test','agent.py')
class SynthesisEvidenceTests(unittest.TestCase):
 def test_only_successful_original_sources_are_selected_and_deduplicated(self):
  doc={'document_id':'source-new','source_version':'clean_v1','start':10,'end':21,'text':'Exact text.'};history=[{'action':{'tool':'read_court'},'result':doc},{'action':{'tool':'search_court'},'result':{'results':[doc]}},{'action':{'tool':'get_unit'},'result':{'document_id':'annotation','text':'Generated annotation.'}},{'action':{'tool':'read_court'},'result':{'error':'not available','document_id':'missing','text':'not evidence'}}]
  result=helper.evidence_for_writer(history);self.assertEqual(len(result['sources']),1);self.assertEqual(result['sources'][0]['document_id'],'source-new')
 def test_private_versions_and_public_offsets_are_retained(self):
  result=helper.evidence_for_writer([{'action':{'tool':'read_document'},'result':{'document':{'id':'private-new','version':'v2','text':'Matter evidence.'}}},{'action':{'tool':'search_court'},'result':{'results':[{'document_id':'court-new','source_version':'rag_plain','source_start':40,'source_end':45,'text':'quote'}]}}])
  self.assertEqual(result['sources'][0]['source_version'],'v2');self.assertEqual(result['sources'][1]['start'],40)
 def test_budget_omits_whole_blocks_not_silent_truncation(self):
  result=helper.evidence_for_writer([{'action':{'tool':'read_court'},'result':{'document_id':'large','source_version':'clean_v1','text':'x'*1000}}],limit=100)
  self.assertEqual(result['sources'],[]);self.assertEqual(result['selection']['omitted_blocks'],1)
 def test_final_schema_decodes_without_planning_envelope(self):
  value={'outcome':'abstained','answer':'Supported partial result.','facts_entries':[{'key':'unknown','value':None}],'evidence_ids':[],'rejected_evidence_ids':[],'claims':[],'clarification_questions':[],'next_steps':[]}
  self.assertEqual(wire.decode_final(value,True)['facts'],{'unknown':None})
  with self.assertRaises(wire.NativeWireError):wire.decode_final({**value,'plan':[]},True)
class SynthesisControllerTests(unittest.TestCase):
 def test_readonly_final_turn_uses_writer_purpose_without_tool_catalog(self):
  with tempfile.TemporaryDirectory() as temp:
   actor={'org':'O1','matter':'A','allowed_matters':['A']};store=Store(Path(temp)/'state.sqlite3',{'actor':actor,'documents':[]});agent=agent_module.Agent(store,actor,available=[],max_calls=1,max_tools=0)
   def complete(system,payload,purpose):
    self.assertEqual(purpose,'research_synthesis');self.assertNotIn('available_tools',payload);self.assertIn('observed_evidence',payload);store.log('model_call',status='ok',purpose='scripted_unit_test');return {'outcome':'abstained','answer':'No synthetic source evidence.','facts':{},'evidence_ids':[],'claims':[]}
   try:
    with patch.dict(sys.modules,{'vaidh.research_synthesis':helper}),patch.object(agent.llm,'complete',side_effect=complete):result=agent.run('Synthetic source inquiry.',request_meta={'read_only_request':True})
    self.assertEqual(result['outcome'],'abstained')
   finally:store.close()
