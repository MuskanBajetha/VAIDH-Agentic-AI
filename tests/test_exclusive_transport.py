"""Offline tests for a staged transport; no live provider calls or benchmark scores."""
import copy,importlib.util,io,json,unittest
from pathlib import Path
from unittest.mock import patch
path=Path(__file__).resolve().parents[1]/'revisions/transport-exclusive-v4/llm.py'
spec=importlib.util.spec_from_file_location('vaidh.exclusive_transport',path)
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
def final():
    return {'outcome':'abstained','answer':'No established fact.','facts_json':'{}','evidence_ids':[],'rejected_evidence_ids':[],'claims':[],'clarification_questions':[],'next_steps':[]}
def envelope(actions=None,result=None):
    phase={}
    if actions is not None:phase.update(action=actions[0] if actions else None,additional_actions=actions[1:])
    if result is not None:phase['final']=result
    return {'plan':[],'decision':'Test phase','step':phase}
class ExclusiveTransportTests(unittest.TestCase):
    def test_valid_final_decodes_into_existing_engine_contract(self):
        decoded=module.decode_agent_step(envelope(result=final()),strict=True)
        self.assertEqual(set(decoded),{'plan','decision','actions','final'})
        self.assertEqual(decoded['final']['facts'],{})
    def test_valid_action_preserves_concrete_arguments(self):
        args={'approval_id':'synthetic-approval'}
        decoded=module.decode_agent_step(envelope([{'task_id':'t','tool':'apply_action','args_json':json.dumps(args)}]),strict=True)
        self.assertEqual(decoded['actions'][0]['args'],args);self.assertIsNone(decoded['final'])
    def test_rejects_both_or_neither_phase(self):
        action={'task_id':'t','tool':'read_document','args_json':'{}'}
        for step in (envelope(),envelope([]),envelope([action],final())):
            with self.assertRaises(module.ModelError):module.decode_agent_step(step,strict=True)
    def test_rejects_flat_legacy_and_unknown_envelope_fields(self):
        step=envelope(result=final());step['outcome']='success'
        legacy={'plan':[],'decision':'old',**step['step']}
        for invalid in (step,legacy):
            with self.assertRaises(module.ModelError):module.decode_agent_step(invalid,strict=True)
    def test_rejects_malformed_action_and_fact_payloads(self):
        for value in ('[]','true','not JSON'):
            action=envelope([{'task_id':'t','tool':'apply_action','args_json':value}])
            answer=final();answer['facts_json']=value
            for invalid in (action,envelope(result=answer)):
                with self.assertRaises(module.ModelError):module.decode_agent_step(invalid,strict=True)
    def test_schema_constrains_each_phase_and_keeps_object_root(self):
        schema=module.strict_agent_schema();self.assertEqual(schema['type'],'object')
        phases=schema['properties']['step']['anyOf'];self.assertEqual(len(phases),2)
        action,answer=[p['properties'] for p in phases]
        self.assertEqual(set(action),{'action','additional_actions'});self.assertFalse(phases[0]['additionalProperties'])
        self.assertEqual(set(answer),{'final'});self.assertFalse(phases[1]['additionalProperties']);self.assertEqual(answer['final']['type'],'object')
    def test_provider_body_uses_new_envelope_and_same_model(self):
        reply={'choices':[{'message':{'content':json.dumps(envelope(result=final()))}}],'usage':{'prompt_tokens':30,'completion_tokens':20}}
        class Response(io.BytesIO):
            def __enter__(self):return self
            def __exit__(self,*args):self.close()
        requests=[]
        def http(request,**kwargs):
            requests.append(json.loads(request.data));return Response(json.dumps(reply).encode())
        config={'provider':'groq','model':'openai/gpt-oss-120b','key':'unit-test-placeholder','key_name':'GROQ_API_KEY','timeout':10}
        with patch.object(module,'settings',return_value=config),patch('vaidh.rate_limit.TokenPacer.reserve',return_value=(None,0)),patch.object(module.urllib.request,'urlopen',side_effect=http):
            result=module.LLM(lambda *a,**kw:None).complete('Test only',{},'agent_step')
        self.assertEqual(requests[0]['model'],config['model']);self.assertIn('Put either action plus additional_actions, or final INSIDE step',requests[0]['messages'][0]['content'])
        self.assertIn('step',requests[0]['response_format']['json_schema']['schema']['properties']);self.assertEqual(result['final']['facts'],{})
if __name__=='__main__':unittest.main()
