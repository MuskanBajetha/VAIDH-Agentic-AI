import importlib.util,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from vaidh.store import Store
ROOT=Path(__file__).resolve().parents[1]
def load(name,file):
 spec=importlib.util.spec_from_file_location(name,ROOT/'revisions/action-contracts-v18'/file);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
contract=load('action_contracts_test','action_contracts.py')
with patch.dict(sys.modules,{'vaidh.action_contracts':contract}):toolmod=load('vaidh.action_tools_test','tools.py')
class ActionContractTests(unittest.TestCase):
 def test_calendar_contract_rejects_aliases_and_naive_or_missing_datetime(self):
  for payload in ({'reminder_time':'10 AM'},{'operation':'create_calendar_reminder','owner':'Casey'}, {'operation':'create_calendar_reminder','owner':'Casey','remind_at':'2034-07-03T10:00:00'}):
   with self.assertRaises(contract.ContractError):contract.validate_proposal(payload)
  contract.validate_proposal({'operation':'create_calendar_reminder','owner':'Casey','remind_at':'2034-07-03T10:00:00+05:30'})
 def test_legacy_noncalendar_proposal_remains_supported(self):
  contract.validate_proposal({'owner':'Casey','due':'2034-07-03'})
  with self.assertRaises(contract.ContractError):contract.validate_proposal({'operation':'not-implemented'})
 def test_invalid_proposal_is_not_saved_and_valid_proposal_never_executes(self):
  with tempfile.TemporaryDirectory() as temp:
   actor={'org':'ExampleOrg','matter':'NewMatter','allowed_matters':['NewMatter']};source={'id':'fresh-input','version':'v1','text':'A fictional dated meeting note.','org':'ExampleOrg','matter':'NewMatter'}
   store=Store(Path(temp)/'state.sqlite3',{'actor':actor,'documents':[source]});tools=toolmod.Toolset(store,actor)
   try:
    bad=tools.call('prepare_action',{'intent_id':'hearing_reminder','payload':{'reminder_time':'10AM'},'sources':['fresh-input:v1']});self.assertIn('error',bad);self.assertEqual(store.get()['proposals'],{})
    payload={'operation':'create_calendar_reminder','owner':'Casey','remind_at':'2034-07-03T10:00:00+05:30'}
    result=tools.call('prepare_action',{'intent_id':'hearing_reminder','payload':payload,'sources':['fresh-input:v1']});self.assertEqual(result['payload'],payload);self.assertEqual(result['status'],'awaiting_approval');self.assertEqual(store.get()['ledger'],[]);self.assertEqual(store.get()['calendar'],{})
   finally:store.close()
 def test_catalog_publishes_fields_without_case_values(self):
  text=toolmod.DESCRIPTIONS['prepare_action'];self.assertIn('operation=create_calendar_reminder',text);self.assertIn('remind_at',text);self.assertNotIn('2026-04',text)
if __name__=='__main__':unittest.main()
