import unittest
from vaidh.llm import groq_serving_schema
from vaidh.native_schema import build_schema,validate,NativeWireError
class GroqEmptySchemaTests(unittest.TestCase):
 def test_only_empty_required_removed_without_mutating_original(self):
  original=build_schema(['list_tasks','read_document']);serving=groq_serving_schema(original)
  args=serving['properties']['step']['anyOf'][0]['properties']['action']['anyOf'][0]['properties']['args']
  self.assertEqual(args,{'type':'object','properties':{},'additionalProperties':False})
  self.assertIn('required',original['properties']['step']['anyOf'][0]['properties']['action']['anyOf'][0]['properties']['args'])
  read=serving['properties']['step']['anyOf'][0]['properties']['action']['anyOf'][1]['properties']['args'];self.assertIn('document_id',read['required'])
 def test_local_empty_argument_validation_stays_strict(self):
  schema={'type':'object','properties':{},'required':[],'additionalProperties':False}
  validate({},schema)
  with self.assertRaises(NativeWireError):validate({'invented':'argument'},schema)
