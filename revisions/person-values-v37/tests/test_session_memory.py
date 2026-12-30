import tempfile,unittest
from pathlib import Path
from vaidh.agent import Agent
from vaidh.store import Store
from vaidh.session_memory import decode
from vaidh.native_schema import NativeWireError
class SessionMemoryTests(unittest.TestCase):
 def run_session(self,updates,visibility=None,max_tools=4,existing=None):
  actor={'id':'user','org':'O','matter':'A','allowed_matters':['A'],'allowed_visibility':visibility or ['matter_shared','team_internal','lawyer_private']}
  with tempfile.TemporaryDirectory() as d:
   store=Store(Path(d)/'state.sqlite3',{'actor':actor,'memory':existing or {}});a=Agent(store,actor,available=['write_memory'],max_calls=1,max_tools=max_tools);a.provider='groq'
   class Extractor:
    strict_mode=True
    def complete(self,prompt,payload,purpose):
     if purpose!='session_memory':raise AssertionError('Unexpected generic tool-planner call')
     store.log('model_call',purpose=purpose,status='ok');return {'updates':updates}
   a.llm=Extractor();r=a.run('Record this explicit user preference for the current matter.',session_kind='session');s=store.get();store.close();return r,s
 def test_assignment_and_complete_format_are_persisted(self):
  r,s=self.run_session([{'key':'responsible','value':'Elena'},{'key':'format','value':'tabular memo'}]);self.assertEqual(r['outcome'],'success');self.assertEqual(s['memory'],{'responsible':'Elena','format':'tabular memo'});self.assertEqual(sum(t['event']=='model_call' for t in s['trace']),1)
 def test_unrelated_memory_preserved(self):
  r,s=self.run_session([{'key':'format','value':'narrative memo'}],existing={'hearing':'2034-09-12'});self.assertEqual(s['memory']['hearing'],'2034-09-12')
 def test_client_permissions_are_not_bypassed(self):
  r,s=self.run_session([{'key':'format','value':'tabular memo'}],visibility=['matter_shared']);self.assertEqual(r['outcome'],'failed');self.assertEqual(s['memory'],{})
 def test_existing_provenance_requirement_is_not_bypassed(self):
  r,s=self.run_session([{'key':'responsible','value':'Elena'}],existing={'responsible':'Samir'});self.assertEqual(r['outcome'],'failed');self.assertEqual(s['memory']['responsible'],'Samir')
 def test_budget_or_empty_extraction_does_not_write(self):
  for updates,limit in (([],4),([{'key':'format','value':'tabular memo'}],0)):
   r,s=self.run_session(updates,max_tools=limit);self.assertEqual(r['outcome'],'abstained');self.assertEqual(s['memory'],{})
 def test_duplicate_or_invalid_structured_output_is_rejected(self):
  with self.assertRaises(NativeWireError):decode({'updates':[{'key':'format','value':'one'},{'key':'format','value':'two'}]})

 def test_responsible_professional_prefix_is_canonicalized(self):
  for value,expected in [('lawyer Elena','Elena'),('Advocate J. Rao','J. Rao'),('attorney Samir Khan','Samir Khan'),('counsel Mary-Jane Chen','Mary-Jane Chen')]:
   with self.subTest(value=value):
    r,s=self.run_session([{'key':'responsible','value':value}]);self.assertEqual(s['memory']['responsible'],expected);self.assertEqual(r['facts']['responsible'],expected)
 def test_role_only_and_other_slots_remain_literal(self):
  for key,value in [('responsible','lawyer'),('responsible','Counsel & Partners LLP'),('format','lawyer Elena'),('responsible','Elena Lawyer')]:
   with self.subTest(key=key,value=value):self.assertEqual(decode({'updates':[{'key':key,'value':value}]}),[{'key':key,'value':value}])
