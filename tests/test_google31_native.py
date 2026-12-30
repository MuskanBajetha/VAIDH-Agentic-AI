import importlib.util,io,json,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
def load(name,file):
 spec=importlib.util.spec_from_file_location(name,ROOT/'revisions/google31-native-v17'/file);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
llm=load('vaidh.google31_llm_test','llm.py');wire=load('google31_wire_test','native_schema.py')
class Google31NativeTests(unittest.TestCase):
 def call(self,content,reason='STOP'):
  captured=[];logs=[]
  class Response(io.BytesIO):
   def __enter__(self):return self
   def __exit__(self,*args):self.close()
  def request(req,**kwargs):
   captured.append(json.loads(req.data));return Response(json.dumps({'candidates':[{'content':{'parts':[{'text':content}]},'finishReason':reason}],'usageMetadata':{'promptTokenCount':12,'candidatesTokenCount':9}}).encode())
  cfg={'provider':'google','model':'gemini-3.1-flash-lite','key':'mock-only','timeout':1}
  with patch.object(llm,'settings',return_value=cfg),patch.object(llm.urllib.request,'urlopen',side_effect=request),patch('vaidh.rate_limit.TokenPacer.reserve',return_value=(None,0)),patch.dict('sys.modules',{'vaidh.native_schema':wire}):
   model=llm.LLM(lambda event,**kw:logs.append(kw));result=model.complete('Return final.',{'request_meta':{'read_only_request':True},'observed_evidence':{'quote_anchors':[]}},'research_synthesis')
  return result,captured,logs
 def test_google_sends_strict_schema_and_decodes_final(self):
  value={'outcome':'abstained','answer':'No source.','facts_entries':[],'evidence_ids':[],'rejected_evidence_ids':[],'claims':[],'clarification_questions':[],'next_steps':[]}
  result,captured,logs=self.call(json.dumps(value));self.assertEqual(result['facts'],{});self.assertIn('responseJsonSchema',captured[0]['generationConfig']);self.assertTrue(logs[0]['strict_schema']);self.assertEqual(logs[0]['finish_reason'],'STOP')
 def test_google_truncation_and_nested_json_cannot_be_accepted(self):
  with self.assertRaisesRegex(llm.ModelError,'Output token budget exhausted'):self.call('{"facts":{"valid":true},','MAX_TOKENS')
  with self.assertRaisesRegex(llm.ModelError,'incomplete JSON'):self.call('{"facts":{"valid":true},')
if __name__=='__main__':unittest.main()
