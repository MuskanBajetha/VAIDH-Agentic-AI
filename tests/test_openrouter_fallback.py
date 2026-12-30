"""Offline coverage for the staged free-only OpenRouter adapter."""
import importlib.util,io,json,os,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
def load(name,file):
    spec=importlib.util.spec_from_file_location(name,ROOT/'revisions/openrouter-v5'/file);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module
adapter=load('vaidh.staged_openrouter','llm.py');config=load('vaidh.staged_openrouter_config','config.py');checkpoint=load('vaidh.staged_openrouter_batch','batch.py')
def settings(model='openai/gpt-oss-120b:free'):
    return {'provider':'openrouter','model':model,'key':'unit-test-placeholder','key_name':'OPENROUTER_API_KEY','timeout':10}
class OpenRouterFallbackTests(unittest.TestCase):
    def test_config_selects_dedicated_key_and_free_model(self):
        with patch.object(config,'load_env'),patch.dict(os.environ,{'OPENROUTER_API_KEY':'unit-test-placeholder'},clear=True):
            value=config.settings('openrouter')
        self.assertEqual(value['key_name'],'OPENROUTER_API_KEY');self.assertEqual(value['model'],'openai/gpt-oss-120b:free')
    def test_paid_or_different_models_are_rejected_before_network(self):
        with patch.object(adapter,'settings',return_value=settings('openai/gpt-oss-120b')),patch.object(adapter.urllib.request,'urlopen') as http:
            with self.assertRaises(adapter.ModelError):adapter.LLM(lambda *a,**kw:None).complete('Test',{},'prompt_candidate')
            http.assert_not_called()
    def test_free_request_requires_schema_zero_price_and_pinned_endpoint(self):
        reply={'provider':'Synthetic Endpoint','model':'openai/gpt-oss-120b:free','choices':[{'message':{'content':'{"addition":"test","hypothesis":"test"}'}}],'usage':{'prompt_tokens':20,'completion_tokens':12}}
        class Response(io.BytesIO):
            def __enter__(self):return self
            def __exit__(self,*args):self.close()
        requests=[];logs=[]
        def http(request,**kwargs):
            requests.append((request.full_url,json.loads(request.data)));return Response(json.dumps(reply).encode())
        with patch.object(adapter,'settings',return_value=settings()),patch.dict(os.environ,{'OPENROUTER_PROVIDER':'test-endpoint'}),patch.object(adapter.urllib.request,'urlopen',side_effect=http):
            result=adapter.LLM(lambda event,**kw:logs.append(kw)).complete('Test only',{},'prompt_candidate')
        url,body=requests[0];self.assertEqual(url,'https://openrouter.ai/api/v1/chat/completions')
        self.assertEqual(body['provider'],{'require_parameters':True,'allow_fallbacks':False,'max_price':{'prompt':0,'completion':0,'request':0},'only':['test-endpoint']})
        self.assertTrue(body['response_format']['json_schema']['strict']);self.assertEqual(body['reasoning'],{'effort':'low','exclude':True})
        self.assertNotIn('models',body);self.assertNotIn('plugins',body);self.assertEqual(logs[0]['routed_provider'],'Synthetic Endpoint');self.assertEqual(result['addition'],'test')
    def test_explicit_free_daily_limit_is_not_a_minute_limit(self):
        daily=checkpoint.provider_issue('Model request failed (HTTP 429): Rate limit exceeded: free-models-per-day')
        minute=checkpoint.provider_issue('Model request failed (HTTP 429): requests per minute exceeded')
        self.assertEqual(daily.kind,'daily_quota');self.assertEqual(minute.kind,'rate_limit')
    def test_missing_key_rejected_without_network(self):
        value=settings();value['key']=''
        with patch.object(adapter,'settings',return_value=value),patch.object(adapter.urllib.request,'urlopen') as http:
            with self.assertRaises(adapter.ModelError):adapter.LLM(lambda *a,**kw:None).complete('Test',{},'prompt_candidate')
            http.assert_not_called()
if __name__=='__main__':unittest.main()
