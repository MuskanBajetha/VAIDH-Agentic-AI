"""Synthetic control-flow tests for reserved finalization, without model calls."""
import importlib.util,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from vaidh.store import Store
path=Path(__file__).resolve().parents[1]/'revisions/bounded-finalization-v10/agent.py'
spec=importlib.util.spec_from_file_location('vaidh.bounded_finalization_test',path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
class FinalizationTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.actor={'org':'O1','matter':'A','allowed_matters':['A']};self.store=Store(Path(self.tmp.name)/'state.sqlite3',{'actor':self.actor,'documents':[{'id':'synthetic-source','org':'O1','matter':'A','text':'Synthetic evidence only.'}]})
    def tearDown(self):self.store.close();self.tmp.cleanup()
    def test_last_call_is_final_only_after_actual_read(self):
        agent=module.Agent(self.store,self.actor,available=['read_document'],max_calls=2,max_tools=5);calls=[]
        def response(system,payload,purpose):
            calls.append(payload);self.store.log('model_call',status='ok',purpose='scripted_unit_test')
            if len(calls)==1:return {'actions':[{'task_id':'read','tool':'read_document','args':{'document_id':'synthetic-source'}}]}
            self.assertEqual(payload['available_tools'],{});self.assertTrue(payload['finalization_required']);self.assertIn('FINALIZATION TURN',system)
            return {'final':{'outcome':'success','answer':'The synthetic source was read.','facts':{},'claims':[],'evidence_ids':['synthetic-source']}}
        with patch.object(agent.llm,'complete',side_effect=response):result=agent.run('Read and report the supplied synthetic source.')
        self.assertEqual(result['outcome'],'success');self.assertEqual(len(calls),2);self.assertEqual(sum(t['event']=='tool_start' for t in self.store.get()['trace']),1)
    def test_tool_request_during_finalization_does_not_execute(self):
        agent=module.Agent(self.store,self.actor,available=['read_document'],max_calls=1,max_tools=5)
        def response(*a,**kw):self.store.log('model_call',status='ok',purpose='scripted_unit_test');return {'actions':[{'task_id':'read','tool':'read_document','args':{'document_id':'synthetic-source'}}]}
        with patch.object(agent.llm,'complete',side_effect=response):result=agent.run('Synthetic bounded request.')
        self.assertEqual(result['outcome'],'abstained');self.assertFalse(any(t['event']=='tool_start' for t in self.store.get()['trace']))
    def test_single_turn_session_ingestion_still_writes(self):
        agent=module.Agent(self.store,self.actor,available=['write_memory'],max_calls=1,max_tools=2)
        def response(system,payload,purpose):
            self.assertIn('write_memory',payload['available_tools']);self.assertFalse(payload.get('finalization_required',False));self.store.log('model_call',status='ok',purpose='scripted_unit_test')
            return {'actions':[{'task_id':'save','tool':'write_memory','args':{'key':'preferred_language','value':'English','sources':[]}}]}
        with patch.object(agent.llm,'complete',side_effect=response):result=agent.run('Record my language preference: English.',session_kind='session')
        self.assertEqual(result['outcome'],'success');self.assertEqual(self.store.get()['memory']['preferred_language'],'English')
