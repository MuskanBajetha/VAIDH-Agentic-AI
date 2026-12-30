import importlib.util,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from vaidh.store import Store
ROOT=Path(__file__).resolve().parents[1]
def load(name,file):
 spec=importlib.util.spec_from_file_location(name,ROOT/'revisions/research-stages-v19'/file);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
stage=load('research_stages_test','research_stages.py');wire=load('stage_wire_test','native_schema.py');llm=load('vaidh.stage_llm_test','llm.py');agentmod=load('vaidh.stage_agent_test','agent.py');synthesis=load('stage_synthesis_test','research_synthesis.py')
def observed(tool,args=None,result=None):return {'action':{'tool':tool,'args':args or {}},'result':result if result is not None else {'ok':True}}
class ResearchStageTests(unittest.TestCase):
 def test_resource_then_counter_search_then_original_read(self):
  tools={'get_unit':1,'search_court':1,'read_court':1};history=[observed('search_court',{'query':'A novel rule'}, {'results':[{'document_id':'new-court','source_version':'rag_plain','text':'A fictional excerpt.'}]})]
  self.assertEqual(stage.required_stage(history,'iterative',tools,7)['name'],'resource_review')
  history.append(observed('get_unit'));self.assertEqual(stage.required_stage(history,'iterative',tools,6)['name'],'competing_search')
  history.append(observed('search_court',{'query':'A competing qualification'}));self.assertEqual(stage.required_stage(history,'iterative',tools,5)['name'],'original_followup')
  history.append(observed('read_court'));self.assertIsNone(stage.required_stage(history,'iterative',tools,4))
 def test_direct_and_spent_budget_are_exempt_and_failed_steps_do_not_count(self):
  history=[observed('search_court',{'query':'Original'}, {'document_id':'fresh','source_version':'clean_v1'}),observed('get_unit',result={'error':'unavailable'})]
  tools={'get_unit':1,'search_court':1}
  self.assertIsNone(stage.required_stage(history,'direct',tools,8));self.assertIsNone(stage.required_stage(history,'iterative',tools,2));self.assertEqual(stage.required_stage(history,'iterative',tools,5)['name'],'resource_review')
  self.assertEqual(stage.required_stage(history,'iterative',{'search_court':1},5)['name'],'competing_search')
 def test_required_phase_schema_excludes_final(self):
  with patch.dict(sys.modules,{'vaidh.native_schema':wire}):schema=llm.strict_purpose_schema('agent_step',['search_court'],True,{'required_research_step':'competing_search'})
  choices=schema['properties']['step']['anyOf'];self.assertEqual(len(choices),1);self.assertIn('action',choices[0]['properties']);self.assertNotIn('final',choices[0]['properties'])
 def test_early_research_final_is_routed_to_evidence_only_writer(self):
  with tempfile.TemporaryDirectory() as tmp:
   actor={'org':'NewOrg','matter':'FreshMatter','allowed_matters':['FreshMatter']};store=Store(Path(tmp)/'state.sqlite3',{'actor':actor,'documents':[]});agent=agentmod.Agent(store,actor,available=[],max_calls=4,max_tools=4);purposes=[]
   def complete(system,payload,purpose):
    purposes.append(purpose);store.log('model_call',status='ok',purpose=purpose)
    if purpose=='research_synthesis':self.assertNotIn('trusted_actor',payload);self.assertNotIn('available_tools',payload);self.assertNotIn('provisional',str(payload))
    return {'plan':[],'actions':[],'final':{'outcome':'abstained','answer':'provisional','facts':{},'evidence_ids':[],'claims':[]}} if purpose=='agent_step' else {'outcome':'abstained','answer':'No original sources observed.','facts':{},'evidence_ids':[],'claims':[]}
   try:
    with patch.dict(sys.modules,{'vaidh.research_stages':stage,'vaidh.research_synthesis':synthesis}),patch.object(agent.llm,'complete',side_effect=complete):result=agent.run('An unfamiliar source question.',request_meta={'read_only_request':True})
    self.assertEqual(purposes,['agent_step','research_synthesis']);self.assertEqual(result['answer'],'No original sources observed.')
   finally:store.close()
if __name__=='__main__':unittest.main()
