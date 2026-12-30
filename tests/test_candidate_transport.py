"""Offline candidate transport checks. No live API calls or benchmark scores."""
import copy
import importlib.util
import io
import json
from pathlib import Path
import unittest
from unittest.mock import patch

path=Path(__file__).resolve().parents[1]/'revisions/transport-v2/llm.py'
spec=importlib.util.spec_from_file_location('vaidh.candidate_transport',path)
candidate=importlib.util.module_from_spec(spec)
spec.loader.exec_module(candidate)

def final_step():
    return {'plan':[],'decision':'done','actions':[],'final':{'outcome':'abstained','answer':'No established fact.','facts_json':'{}','evidence_ids':[],'rejected_evidence_ids':[],'claims':[],'clarification_questions':[],'next_steps':[]}}

class CandidateTransportTests(unittest.TestCase):
    def test_rejects_flattened_final_and_extra_keys(self):
        for change in ('flattened','extra'):
            step=final_step()
            if change=='flattened': step.update(step.pop('final'))
            else: step['outcome']='success'
            with self.assertRaises(candidate.ModelError):candidate.decode_agent_step(step,strict=True)
    def test_actions_cannot_coexist_with_final(self):
        step=final_step();step['actions']=[{'task_id':'write','tool':'apply_action','args_json':'{}'}]
        with self.assertRaises(candidate.ModelError):candidate.decode_agent_step(step,strict=True)
    def test_valid_actions_decode_without_changing_arguments(self):
        args={'document_id':'arbitrary-new-document','version':'v7'}
        step={'plan':[{'task_id':'read','objective':'Read requested source','depends_on':[],'tool':'read_document'}],'decision':'read','actions':[{'task_id':'read','tool':'read_document','args_json':json.dumps(args)}],'final':None}
        self.assertEqual(candidate.decode_agent_step(step,strict=True)['actions'][0]['args'],args)
    def test_rejects_nonobject_dynamic_payloads(self):
        step=final_step();step['final']['facts_json']='[]'
        with self.assertRaises(candidate.ModelError):candidate.decode_agent_step(step,strict=True)
        step={'plan':[],'decision':'read','actions':[{'task_id':'read','tool':'read_document','args_json':'true'}],'final':None}
        with self.assertRaises(candidate.ModelError):candidate.decode_agent_step(step,strict=True)
    def test_claim_offsets_reject_bool_and_inverted_span(self):
        step=final_step();claim={'claim':'test','source_id':'source','source_version':'v1','start':False,'end':1,'quote':'x','support':'supported'}
        step['final']['claims']=[claim]
        with self.assertRaises(candidate.ModelError):candidate.decode_agent_step(copy.deepcopy(step),strict=True)
        claim.update(start=4,end=2)
        with self.assertRaises(candidate.ModelError):candidate.decode_agent_step(step,strict=True)
    def test_request_includes_nesting_contract_without_provider_switch(self):
        step=final_step();reply={'choices':[{'message':{'content':json.dumps(step)}}],'usage':{'prompt_tokens':30,'completion_tokens':20}}
        class Response(io.BytesIO):
            def __enter__(self):return self
            def __exit__(self,*args):self.close()
        requests=[];logs=[]
        def http(request,**kwargs):
            requests.append(json.loads(request.data));return Response(json.dumps(reply).encode())
        config={'provider':'groq','model':'openai/gpt-oss-120b','key':'unit-test-placeholder','key_name':'GROQ_API_KEY','timeout':10}
        with patch.object(candidate,'settings',return_value=config),patch('vaidh.rate_limit.TokenPacer.reserve',return_value=(None,0)),patch.object(candidate.urllib.request,'urlopen',side_effect=http):
            result=candidate.LLM(lambda event,**kw:logs.append(kw)).complete('Test-only instructions',{},'agent_step')
        self.assertIn('NESTING CONTRACT',requests[0]['messages'][0]['content'])
        self.assertEqual(requests[0]['model'],config['model'])
        self.assertTrue(requests[0]['response_format']['json_schema']['strict'])
        self.assertEqual(result['final']['facts'],{})
        self.assertEqual(len(logs),1)

if __name__=='__main__':unittest.main()
