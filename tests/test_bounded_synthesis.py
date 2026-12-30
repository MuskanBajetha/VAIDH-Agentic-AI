import importlib.util
import json
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]

def load(name,file):
    spec=importlib.util.spec_from_file_location(name,ROOT/'revisions/bounded-synthesis-v15'/file)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module

wire=load('bounded_wire_test','native_schema.py')
llm=load('vaidh.bounded_llm_test','llm.py')

class BoundedSynthesisTests(unittest.TestCase):
    def test_strict_parser_rejects_truncated_outer_object_with_valid_inner_object(self):
        text='{"outcome":"success","facts_entries":[{"key":"x","value":"y"}],"claims":['
        with self.assertRaisesRegex(llm.ModelError,'incomplete JSON'):llm.parse_strict_json(text)
        self.assertEqual(llm.parse_strict_json('{"valid":true}'),{'valid':True})
        with self.assertRaises(llm.ModelError):llm.parse_strict_json('[{"inner":true}]')

    def test_schema_and_local_decoder_enforce_compact_output(self):
        anchor={'quote_anchor':'q-x','source_id':'new','source_version':'v1','start':0,'end':4,'quote':'text'}
        value={'outcome':'abstained','answer':'Supported partial answer.','facts_entries':[],
               'evidence_ids':[],'rejected_evidence_ids':[],'claims':[],
               'clarification_questions':[],'next_steps':[]}
        schema=wire.anchored_final_schema([anchor])
        self.assertEqual(schema['properties']['claims']['maxItems'],8)
        self.assertEqual(wire.decode_anchored_final(value,[anchor])['claims'],[])
        claim={'claim':'text','quote_anchor':'q-x','support':'supported'}
        for change in ({'answer':'x'*2401},{'claims':[claim]*9},
                       {'facts_entries':[{'key':'x','value':'v'}]*7},
                       {'next_steps':['step']*5}):
            with self.assertRaises(wire.NativeWireError):wire.decode_anchored_final({**value,**change},[anchor])

    def test_provider_length_finish_reason_is_retained_and_never_accepted(self):
        logs=[]
        cfg={'provider':'openrouter','model':'nvidia/nemotron-3.5-super-vl:free','key':'unit-test-placeholder','timeout':1}
        class Response:
            def __enter__(self):return self
            def __exit__(self,*args):return False
            def read(self):return json.dumps({'choices':[{'message':{'content':'{"nested":{"valid":true},'},'finish_reason':'length'}],'usage':{'prompt_tokens':10,'completion_tokens':20},'provider':'Nvidia'}).encode()
        with patch.object(llm,'settings',return_value=cfg),patch.object(llm.urllib.request,'urlopen',return_value=Response()),patch.dict('sys.modules',{'vaidh.native_schema':wire}):
            model=llm.LLM(lambda event,**kw:logs.append(kw),max_output=20)
            with self.assertRaisesRegex(llm.ModelError,'Output token budget exhausted'):
                model.complete('Final writer.',{'request_meta':{'read_only_request':True},'observed_evidence':{'quote_anchors':[]}},'research_synthesis')
        self.assertEqual(logs[0]['finish_reason'],'length')
        self.assertEqual(logs[0]['output_tokens'],20)

if __name__=='__main__':unittest.main()
