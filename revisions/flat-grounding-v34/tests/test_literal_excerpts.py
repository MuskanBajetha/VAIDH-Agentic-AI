import unittest
from vaidh.literal_excerpts import literal_excerpt
class LiteralExcerptTests(unittest.TestCase):
 def test_trailing_marker_only(self):
  q='The current court order fixes the hearing date.';t='Prefix '+q+' Additional text.'
  for marker in ('...','\u2026'):
   r=literal_excerpt(t,q+marker);self.assertEqual(r,{'quote':q,'start':7,'end':7+len(q)})
 def test_ambiguous_missing_short_or_internal_are_not_repaired(self):
  q='The current court order fixes the hearing date.'
  for t,s in ((q+q,q+'...'),(q,'Invented source wording with sufficient length...'),(q,'short...'),(q,'The current... fixes the hearing date....'),(q,q)):
   self.assertIsNone(literal_excerpt(t,s))
 def test_unicode_offsets_are_python_source_offsets(self):
  q='The court records the party\u2019s qualified position.';t='\u2696 '+q;r=literal_excerpt(t,q+'\u2026');self.assertEqual(t[r['start']:r['end']],q)
