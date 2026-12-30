import unittest
from vaidh.fact_schema import canonical_facts,canonical_fact
class DurationAliasTests(unittest.TestCase):
 def test_semantic_duration_synonyms(self):
  for name in ('exception_notice_period','exception_notice_period_days','exception_notice_days'):
   self.assertEqual(canonical_fact(name,'17 days'),('exception_days',17));self.assertEqual(canonical_fact(name,23),('exception_days',23))
 def test_ambiguous_units_and_canonical_precedence(self):
  self.assertEqual(canonical_fact('exception_notice_period','two weeks'),('exception_notice_period','two weeks'))
  self.assertEqual(canonical_facts({'exception_notice_period':17,'exception_days':19}),{'exception_days':19})
