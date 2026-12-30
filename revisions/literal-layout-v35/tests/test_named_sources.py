import unittest
from vaidh.named_sources import named_source_actions
class NamedSourceTests(unittest.TestCase):
 def test_exact_ids_user_order_versions_and_cap(self):
  docs=[{'id':'memo-4'},{'id':'note-8'},{'id':'draft-2'}];r=named_source_actions('Check note-8:v1, memo-4 and draft-2.',docs,['read_document'],9);self.assertEqual([a['args'] for a in r],[{'document_id':'note-8','version':'v1'},{'document_id':'memo-4'}])
 def test_no_substrings_unlisted_ids_or_budget_bypass(self):
  docs=[{'id':'memo-4'}]
  self.assertEqual(named_source_actions('memo-40 other-memo-4 hidden-note',docs,['read_document'],2),[])
  self.assertEqual(named_source_actions('memo-4',docs,[],2),[])
  self.assertEqual(named_source_actions('memo-4',docs,['read_document'],0),[])
 def test_metacharacters_are_literals_and_duplicate_ids_read_once(self):
  docs=[{'id':'note[3]'},{'id':'note[3]'}];r=named_source_actions('Check note[3].',docs,['read_document'],2);self.assertEqual(len(r),1)
