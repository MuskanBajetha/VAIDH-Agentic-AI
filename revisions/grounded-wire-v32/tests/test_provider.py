import io, json, unittest, urllib.error, tempfile, os
from pathlib import Path
from unittest.mock import patch
from vaidh.llm import safe_error_detail,LLM
from vaidh import config

class ProviderDiagnosticTests(unittest.TestCase):
    def test_redacts_exact_key_and_token(self):
        secret='gsk_example_secret_for_unit_test'; raw=json.dumps({'error':{'type':'permission_error','message':f'Forbidden: {secret} Bearer hf_exampletoken123'}}).encode()
        err=urllib.error.HTTPError('https://example.invalid',403,'Forbidden',{},io.BytesIO(raw)); detail=safe_error_detail(err,secret)
        self.assertIn('permission_error',detail);self.assertNotIn(secret,detail);self.assertNotIn('hf_exampletoken123',detail)
    def test_non_json_error(self):
        err=urllib.error.HTTPError('https://example.invalid',403,'Forbidden',{},io.BytesIO(b'<html>cloudflare</html>')); detail=safe_error_detail(err)
        self.assertIn('Cloudflare',detail);self.assertNotIn('<html>',detail)
    def test_env_file_overrides_stale_terminal(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(config,'ROOT',Path(tmp)), patch.dict(os.environ,{'LLM_PROVIDER':'groq','GOOGLE_MODEL':'gemini-old','GOOGLE_API_KEY':'exported-test-key'}):
            (Path(tmp)/'.env').write_text('LLM_PROVIDER=google\nGOOGLE_MODEL=gemini-new\nGOOGLE_API_KEY=\n',encoding='utf-8')
            s=config.settings(); self.assertEqual(s['provider'],'google');self.assertEqual(s['model'],'gemini-new');self.assertEqual(s['key'],'exported-test-key')
            self.assertEqual(config.settings('google','explicit-test-model')['model'],'explicit-test-model')
    def test_strict_schema_transport(self):
        # Mock provider response to check request contract and local decoding, not live availability.
        step={'plan':[],'decision':'done','actions':[],'final':{'outcome':'abstained','answer':'test','facts_json':'{"ok":true}', 'evidence_ids':[], 'rejected_evidence_ids':[], 'claims':[], 'clarification_questions':[], 'next_steps':[]}}
        step['final']['facts_entries']=[{'key':k,'value':v} for k,v in json.loads(step['final'].pop('facts_json')).items()]
        step={'plan':step['plan'],'decision':step['decision'],'step':{'final':step['final']}}
        reply={'choices':[{'message':{'tool_calls':[{'type':'function','function':{'name':'submit_agent_step','arguments':json.dumps(step)}}]}}],'usage':{'prompt_tokens':100,'completion_tokens':25}}
        class Response(io.BytesIO):
            def __enter__(self):return self
            def __exit__(self,*args):self.close()
        captured=[];logs=[]
        def http(req,**kwargs):captured.append(json.loads(req.data));return Response(json.dumps(reply).encode())
        with patch('vaidh.llm.settings',return_value={'provider':'groq','model':'openai/gpt-oss-120b','key':'mock-test-key','key_name':'GROQ_API_KEY','timeout':20}),patch('vaidh.rate_limit.TokenPacer.reserve',return_value=(None,0)),patch('vaidh.llm.urllib.request.urlopen',side_effect=http):
            model=LLM(lambda event,**kw:logs.append(kw));result=model.complete('Return a structured step',{},'agent_step')
        self.assertEqual(result['final']['facts'],{'ok':True});self.assertNotIn('facts_json',result['final']);self.assertNotIn('response_format',captured[0]);self.assertEqual(captured[0]['tool_choice']['function']['name'],'submit_agent_step');self.assertTrue(captured[0]['tools'][0]['function']['strict']);self.assertTrue(logs[0]['strict_schema'])
    def test_decode_local_action_arguments(self):
        from vaidh.llm import decode_agent_step,ModelError
        step=decode_agent_step({'actions':[{'task_id':'read','tool':'read_document','args_json':'{"document_id":"test"}'}],'final':None})
        self.assertEqual(step['actions'][0]['args'],{'document_id':'test'})
        with self.assertRaises(ModelError):decode_agent_step({'actions':[{'args_json':'[]'}]})
    def test_evaluator_schemas_have_typed_fields(self):
        from vaidh.llm import strict_purpose_schema
        self.assertEqual(strict_purpose_schema('frozen_trace_evaluator')['properties']['failed']['type'],'boolean');self.assertEqual(strict_purpose_schema('evaluator_research')['properties']['checked_claims']['items']['properties']['index']['type'],'integer');self.assertIsNone(strict_purpose_schema('unknown'))
