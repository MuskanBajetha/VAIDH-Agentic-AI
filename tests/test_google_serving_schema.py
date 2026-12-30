import importlib.util,io,json,sys,unittest,urllib.error
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
def load(name,file):
 spec=importlib.util.spec_from_file_location(name,ROOT/'revisions/google-schema-v20'/file);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
llm=load('vaidh.compact_google_llm_test','llm.py');wire=load('compact_google_wire_test','native_schema.py');helper=load('compact_google_source_test','research_synthesis.py');contract=load('compact_google_contract_test','action_contracts.py');batch=load('vaidh.compact_google_batch_test','batch.py')
class GoogleServingSchemaTests(unittest.TestCase):
 def test_compaction_preserves_structure_and_property_names_without_mutating_local_schema(self):
  source={'type':'object','properties':{'maxItems':{'type':'string','maxLength':40},'rows':{'type':'array','maxItems':8,'items':{'anyOf':[{'type':'string','maxLength':20},{'type':'null'}]}}},'required':['maxItems','rows'],'additionalProperties':False}
  result=llm.google_serving_schema(source);self.assertEqual(source['properties']['rows']['maxItems'],8);self.assertIn('maxItems',result['properties']);self.assertNotIn('maxLength',result['properties']['maxItems']);self.assertNotIn('maxItems',result['properties']['rows']);self.assertEqual(result['required'],source['required']);self.assertIs(result['additionalProperties'],False)
 def test_server_bounds_can_be_compact_while_local_oversize_response_is_rejected(self):
  anchor={'quote_anchor':'q0','source_id':'fresh','source_version':'v1','start':0,'end':4,'quote':'text'};value={'outcome':'abstained','answer':'A source.','facts_entries':[],'evidence_ids':[],'rejected_evidence_ids':[],'claims':[{'claim':'An observation.','quote_anchor':'q0','support':'uncertain'}]*9,'clarification_questions':[],'next_steps':[]};captured=[]
  class Response(io.BytesIO):
   def __enter__(self):return self
   def __exit__(self,*args):self.close()
  def http(req,**kw):captured.append(json.loads(req.data));return Response(json.dumps({'candidates':[{'content':{'parts':[{'text':json.dumps(value)}]},'finishReason':'STOP'}],'usageMetadata':{'promptTokenCount':10,'candidatesTokenCount':30}}).encode())
  cfg={'provider':'google','model':'gemini-3.1-flash-lite','key':'mock-only','timeout':1}
  with patch.object(llm,'settings',return_value=cfg),patch.object(llm.urllib.request,'urlopen',side_effect=http),patch('vaidh.rate_limit.TokenPacer.reserve',return_value=(None,0)),patch.dict(sys.modules,{'vaidh.native_schema':wire}):
   with self.assertRaisesRegex(llm.ModelError,'Oversized'):llm.LLM(lambda *args,**kw:None).complete('Final writer.',{'request_meta':{'read_only_request':True},'observed_evidence':{'quote_anchors':[anchor]}},'research_synthesis')
  claims=captured[0]['generationConfig']['responseJsonSchema']['properties']['claims'];self.assertNotIn('maxItems',claims);self.assertEqual(claims['items']['properties']['quote_anchor']['enum'],['q0'])
 def test_payload_local_quote_ids_remain_unique_and_exact(self):
  text='\n'.join('A fictional observation number '+str(i)+' is recorded.' for i in range(140));anchors=helper.quote_anchors([{'document_id':'new-record','source_version':'clean_v1','start':17,'text':text}]);self.assertEqual(len(anchors),140);self.assertEqual(len({a['quote_anchor'] for a in anchors}),140);self.assertTrue(all(len(a['quote_anchor'])<=4 and text[a['start']-17:a['end']-17]==a['quote'] for a in anchors))
 def test_schema_complexity_is_configuration_not_model_output_repair(self):
  issue=batch.provider_issue('HTTP 400 INVALID_ARGUMENT schema produces too many states');self.assertEqual(issue.kind,'configuration')
  body=json.dumps({'error':{'code':400,'status':'INVALID_ARGUMENT','message':'The specified schema produces a constraint that has too many states for serving.'}}).encode();error=urllib.error.HTTPError('https://example.invalid',400,'Bad Request',{},io.BytesIO(body));cfg={'provider':'google','model':'gemini-3.1-flash-lite','key':'mock-only','timeout':1}
  with patch.object(llm,'settings',return_value=cfg),patch.object(llm.urllib.request,'urlopen',side_effect=error),patch('vaidh.rate_limit.TokenPacer.reserve',return_value=(None,0)),patch.dict(sys.modules,{'vaidh.native_schema':wire}):
   with self.assertRaises(llm.ModelError) as caught:llm.LLM(lambda *args,**kw:None).complete('Probe.',{'available_tools':[]},'agent_step')
  self.assertFalse(caught.exception.repairable)
 def test_optional_hearing_timestamp_cannot_be_a_date_only(self):
  value={'operation':'create_calendar_reminder','owner':'Casey','remind_at':'2035-08-02T10:00:00+05:30','hearing_at':'2035-08-03'}
  with self.assertRaises(contract.ContractError):contract.validate_proposal(value)
  value['hearing_at']='2035-08-03T11:00:00+05:30';contract.validate_proposal(value)
if __name__=='__main__':unittest.main()
