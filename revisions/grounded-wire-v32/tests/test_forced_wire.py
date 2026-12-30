import io,json,unittest
from unittest.mock import patch
from vaidh.llm import LLM,ModelError
class ForcedWireTests(unittest.TestCase):
 def test_unexpected_application_function_is_rejected_after_logging_call(self):
  raw={'choices':[{'message':{'tool_calls':[{'type':'function','function':{'name':'read_document','arguments':'{}'}}]},'finish_reason':'tool_calls'}],'usage':{'prompt_tokens':20,'completion_tokens':10}}
  class Response(io.BytesIO):
   def __enter__(self):return self
   def __exit__(self,*args):self.close()
  logs=[]
  with patch('vaidh.llm.settings',return_value={'provider':'groq','model':'openai/gpt-oss-120b','key':'mock-test-key','key_name':'GROQ_API_KEY','timeout':20}),patch('vaidh.rate_limit.TokenPacer.reserve',return_value=(None,0)),patch('vaidh.llm.urllib.request.urlopen',return_value=Response(json.dumps(raw).encode())):
   with self.assertRaises(ModelError):LLM(lambda event,**kw:logs.append((event,kw))).complete('Return a step',{'available_tools':{}},'agent_step')
  self.assertEqual(len(logs),1);self.assertEqual(logs[0][0],'model_call');self.assertEqual(logs[0][1]['input_tokens'],20)
