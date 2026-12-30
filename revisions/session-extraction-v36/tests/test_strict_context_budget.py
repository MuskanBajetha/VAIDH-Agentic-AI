import unittest,json,copy
from vaidh.agent import bounded_context
class StrictContextBudgetTests(unittest.TestCase):
 def test_whole_history_removed_without_changing_store_data(self):
  value={'memory':{'current_date':'2032-04-19'},'sessions':[{'answer':'x'*5000}],'records':[],'lessons':[]};original=copy.deepcopy(value);out=bounded_context(value,1000);self.assertLessEqual(len(json.dumps(out)),1000);self.assertEqual(out['memory'],original['memory']);self.assertEqual(out['sessions'],[]);self.assertTrue(out['context_truncated']);self.assertEqual(value,original)
 def test_small_context_is_preserved(self):
  value={'memory':{'preference':'numbered'},'sessions':[]};self.assertEqual(bounded_context(value,1000),value)
