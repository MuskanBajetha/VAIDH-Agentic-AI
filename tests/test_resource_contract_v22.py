import copy, importlib.util, sys, unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
def load(name,file):
 spec=importlib.util.spec_from_file_location(name,ROOT/'revisions/resource-contract-v22'/file);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
stage=load('resource_stage_v22','research_stages.py');wire=load('resource_wire_v22','native_schema.py');llm=load('vaidh.resource_llm_v22','llm.py')
def entry(tool,result,args=None):return {'action':{'tool':tool,'args':args or {}},'result':result}
class ResourceContractTests(unittest.TestCase):
 def test_only_public_tool_results_supply_resource_ids(self):
  history=[entry('read_document',{'document_id':'private-note','source_version':'clean_v1'}),entry('search_court',{'results':[{'document_id':'public-case','source_version':'rag_plain'}]},{'query':'first'})]
  phase=stage.required_stage(history,'iterative',{'get_unit':1,'search_court':1},7)
  self.assertEqual(phase['document_ids'],['public-case'])
 def test_failed_resource_lookups_are_bounded(self):
  history=[entry('search_court',{'document_id':'public-case','source_version':'clean_v1'},{'query':'first'})]
  history.extend([entry('get_unit',{'error':'missing'}) for _ in range(2)])
  self.assertEqual(stage.required_stage(history,'iterative',{'get_unit':1,'search_court':1},6)['name'],'competing_search')
 def test_failed_public_search_does_not_supply_resource_ids(self):
  history=[entry('search_court',{'error':'unavailable','document_id':'unknown','source_version':'clean_v1'})]
  self.assertEqual(stage.required_stage(history,'iterative',{'get_unit':1,'search_court':1},6)['name'],'competing_search')
 def test_main_and_additional_actions_constrained_without_global_mutation(self):
  before=copy.deepcopy(wire.ARGUMENTS)
  payload={'required_research_step':'resource_review','required_research_documents':['public-A'],'required_resource_units':['metadata','conclusions']}
  with patch.dict(sys.modules,{'vaidh.native_schema':wire}):schema=llm.strict_purpose_schema('agent_step',['get_unit'],True,payload)
  phase=schema['properties']['step']['anyOf'][0]['properties']
  for actions in (phase['action'],phase['additional_actions']['items']):
   args=actions['anyOf'][0]['properties']['args']['properties']
   self.assertEqual(args['document_id']['enum'],['public-A']);self.assertEqual(args['unit']['enum'],['metadata','conclusions'])
  self.assertEqual(wire.ARGUMENTS,before)
  with patch.dict(sys.modules,{'vaidh.native_schema':wire}):plain=llm.strict_purpose_schema('agent_step',['get_unit'],True,{})
  self.assertNotIn('enum',plain['properties']['step']['anyOf'][0]['properties']['action']['anyOf'][0]['properties']['args']['properties']['document_id'])
if __name__=='__main__':unittest.main()
