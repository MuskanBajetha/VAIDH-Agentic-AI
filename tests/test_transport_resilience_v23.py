import importlib.util,io,json,sys,tempfile,unittest,urllib.error
from pathlib import Path
from unittest.mock import patch
from vaidh.store import Store
ROOT=Path(__file__).resolve().parents[1]
def load(name,file):
 spec=importlib.util.spec_from_file_location(name,ROOT/'revisions/transport-resilience-v23'/file);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
llm=load('vaidh.resilient_llm_v23','llm.py');agentmod=load('vaidh.resilient_agent_v23','agent.py')
class TransportResilienceTests(unittest.TestCase):
 def test_socket_timeout_retryable_and_unknown_usage_logged(self):
  events=[];cfg={'provider':'google','model':'mock-model','key':'mock-only','timeout':120}
  with patch.object(llm,'settings',return_value=cfg),patch.object(llm.urllib.request,'urlopen',side_effect=TimeoutError()),patch('vaidh.rate_limit.TokenPacer.reserve',return_value=(None,0)):
   with self.assertRaises(llm.ModelError) as caught:llm.LLM(lambda event,**kw:events.append(kw)).complete('Probe.',{},'probe')
  self.assertTrue(caught.exception.retryable);self.assertFalse(caught.exception.repairable);self.assertIsNone(caught.exception.status);self.assertTrue(events[0]['transport_retryable']);self.assertIsNone(events[0]['input_tokens'])
 def test_http400_is_not_transport_retryable(self):
  cfg={'provider':'google','model':'mock-model','key':'mock-only','timeout':120};err=urllib.error.HTTPError('https://example.invalid',400,'Bad Request',{},io.BytesIO(b'{"error":{"message":"invalid request"}}'))
  with patch.object(llm,'settings',return_value=cfg),patch.object(llm.urllib.request,'urlopen',side_effect=err),patch('vaidh.rate_limit.TokenPacer.reserve',return_value=(None,0)):
   with self.assertRaises(llm.ModelError) as caught:llm.LLM(lambda *args,**kw:None).complete('Probe.',{},'probe')
  self.assertFalse(caught.exception.retryable)
 def test_transport_retries_bounded_and_each_attempt_consumes_call_budget(self):
  with tempfile.TemporaryDirectory() as tmp:
   actor={'org':'FreshOrg','matter':'FreshMatter','allowed_matters':['FreshMatter']};store=Store(Path(tmp)/'state.sqlite3',{'actor':actor,'documents':[]})
   try:
    with patch.object(agentmod,'ModelError',llm.ModelError):
     agent=agentmod.Agent(store,actor,available=[],max_calls=6,max_tools=4)
     def fail(*args,**kwargs):store.log('model_call',status='error',purpose='agent_step');raise llm.ModelError('Mock timeout',transient=True)
     with patch.object(agent.llm,'complete',side_effect=fail),patch.object(agentmod.time,'sleep'):result=agent.run('An unfamiliar bounded request.')
    trace=store.get()['trace'];self.assertEqual(sum(t.get('event')=='model_call' for t in trace),3);self.assertEqual(sum(t.get('event')=='provider_retry' for t in trace),2);self.assertEqual(result['outcome'],'failed')
   finally:store.close()
if __name__=='__main__':unittest.main()
