"""Native wire validation uses synthetic arguments, not assignment results."""
import copy,importlib.util,unittest
from pathlib import Path
path=Path(__file__).resolve().parents[1]/'revisions/native-json-v9/native_schema.py'
spec=importlib.util.spec_from_file_location('native_wire_contract_v9',path);wire=importlib.util.module_from_spec(spec);spec.loader.exec_module(wire)
def action(tool,args):return {'plan':[],'decision':'test','step':{'action':{'task_id':'t','tool':tool,'args':args},'additional_actions':[]}}
def final(entries=None):return {'plan':[],'decision':'test','step':{'final':{'outcome':'abstained','answer':'Synthetic fixture only.','facts_entries':entries or [],'evidence_ids':[],'rejected_evidence_ids':[],'claims':[],'clarification_questions':[],'next_steps':[]}}}
class NativeWireTests(unittest.TestCase):
    def test_native_read_arguments_preserve_types(self):
        args={'document_id':'source-new','version':'clean_v1','start':10,'end':35};v=wire.decode(action('read_court',args));self.assertEqual(v['actions'][0]['args'],args)
    def test_double_encoded_or_extra_arguments_fail_closed(self):
        for args in ('{"document_id":"source-new","version":null}',{'document_id':'source-new','version':None,'role':'admin'}):
            with self.assertRaises(wire.NativeWireError):wire.decode(action('read_document',args))
    def test_unknown_court_edition_and_boolean_offsets_fail(self):
        for version,start in [('v1',0),('clean_v1',False)]:
            with self.assertRaises(wire.NativeWireError):wire.decode(action('read_court',{'document_id':'source-new','version':version,'start':start,'end':10}))
    def test_optional_null_removed_but_memory_null_preserved(self):
        v=wire.decode(action('write_memory',{'key':'synthetic-key','value':None,'sources':[],'delete':None}));self.assertEqual(v['actions'][0]['args'],{'key':'synthetic-key','value':None,'sources':[]})
        self.assertEqual(wire.decode(action('list_documents',{'include_history':None}))['actions'][0]['args'],{})
    def test_scalar_and_string_list_facts_decode(self):
        entries=[{'key':'unknown','value':None},{'key':'allowed','value':False},{'key':'count','value':3},{'key':'items','value':['one','two']}]
        self.assertEqual(wire.decode(final(entries))['final']['facts'],{'unknown':None,'allowed':False,'count':3,'items':['one','two']})
    def test_duplicate_fact_and_payload_keys_rejected(self):
        repeated=[{'key':'same','value':'a'},{'key':'same','value':'b'}]
        for value in [final(repeated),action('prepare_action',{'intent_id':'test','payload_entries':repeated,'sources':[],'action_id':None,'approval_id':None})]:
            with self.assertRaises(wire.NativeWireError):wire.decode(value)
    def test_prepared_payload_conversion_preserves_fields(self):
        v=wire.decode(action('prepare_action',{'intent_id':'test','payload_entries':[{'key':'owner','value':'Test Person'},{'key':'due','value':'2035-01-02'}],'sources':['source:v2'],'action_id':None,'approval_id':None}))
        self.assertEqual(v['actions'][0]['args']['payload'],{'owner':'Test Person','due':'2035-01-02'})
    def test_schema_excludes_unavailable_capability(self):
        value=action('read_court',{'document_id':'source-new','version':'clean_v1','start':0,'end':4})
        with self.assertRaises(wire.NativeWireError):wire.validate(value,wire.build_schema({'read_memory':'description'}))
        with self.assertRaises(wire.NativeWireError):wire.validate(value,wire.build_schema({}))
    def test_unknown_fields_and_nonfinite_numbers_fail(self):
        value=final();value['extra']='no'
        with self.assertRaises(wire.NativeWireError):wire.decode(value)
        for number in (float('nan'),float('inf'),10**1000):
            with self.assertRaises(wire.NativeWireError):wire.decode(final([{'key':'number','value':number}]))
    def test_fact_objects_are_explicitly_outside_scalar_contract(self):
        with self.assertRaises(wire.NativeWireError):wire.decode(final([{'key':'nested','value':{'secret':'not a supported scalar'}}]))
