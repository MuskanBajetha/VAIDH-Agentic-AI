"""Offline request-policy checks for the selected Nvidia free endpoint."""
import importlib.util,io,json,os,unittest
from pathlib import Path
from unittest.mock import patch
path=Path(__file__).resolve().parents[1]/'revisions/integrated-openrouter-v8/llm.py'
spec=importlib.util.spec_from_file_location('vaidh.selected_nvidia_transport',path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
def config(model='nvidia/nemotron-3.5-super-vl:free'):
    return {'provider':'openrouter','model':model,'key':'unit-test-placeholder','key_name':'OPENROUTER_API_KEY','timeout':10}
class NvidiaPolicyTests(unittest.TestCase):
    def test_selected_endpoint_keeps_free_price_and_reasoning_policy(self):
        reply={'choices':[{'message':{'content':'{"addition":"test","hypothesis":"test"}'}}],'usage':{'prompt_tokens':20,'completion_tokens':10}}
        class Response(io.BytesIO):
            def __enter__(self):return self
            def __exit__(self,*args):self.close()
        requests=[]
        def http(request,**kwargs):requests.append(json.loads(request.data));return Response(json.dumps(reply).encode())
        with patch.object(module,'settings',return_value=config()),patch.dict(os.environ,{'OPENROUTER_PROVIDER':'nvidia'}),patch.object(module.urllib.request,'urlopen',side_effect=http):module.LLM(lambda *a,**kw:None).complete('Test only',{},'prompt_candidate')
        body=requests[0];self.assertEqual(body['provider']['only'],['nvidia']);self.assertFalse(body['provider']['allow_fallbacks']);self.assertTrue(body['provider']['require_parameters']);self.assertEqual(body['provider']['max_price'],{'prompt':0,'completion':0,'request':0});self.assertEqual(body['reasoning'],{'enabled':False,'exclude':True})
    def test_other_model_or_paid_variant_cannot_be_used(self):
        for model in ('nvidia/nemotron-3.5-super-vl','openai/gpt-oss-120b:free'):
            with patch.object(module,'settings',return_value=config(model)),patch.object(module.urllib.request,'urlopen') as http:
                with self.assertRaises(module.ModelError):module.LLM(lambda *a,**kw:None).complete('Test',{},'prompt_candidate')
                http.assert_not_called()
    def test_unverified_route_cannot_be_used(self):
        with patch.object(module,'settings',return_value=config()),patch.dict(os.environ,{'OPENROUTER_PROVIDER':'unverified'}),patch.object(module.urllib.request,'urlopen') as http:
            with self.assertRaises(module.ModelError):module.LLM(lambda *a,**kw:None).complete('Test',{},'prompt_candidate')
            http.assert_not_called()
