import unittest
from vaidh.fact_schema import canonical_fact,canonical_facts,unconfirmed_hearing

class FactSchemaTests(unittest.TestCase):
    def test_scope_is_metadata_not_part_of_recognized_keys(self):
        self.assertEqual(canonical_fact('responsible_X','Alex','X'),('responsible','Alex'))
        self.assertEqual(canonical_fact('responsible_Y','Alex','X'),('responsible_Y','Alex'))
        self.assertEqual(canonical_fact('memo_format_X','bulleted','X'),('format','bulleted memo'))
        self.assertEqual(canonical_fact('custom_X','keep','X'),('custom_X','keep'))
    def test_explicit_duration_units_and_ambiguous_text(self):
        self.assertEqual(canonical_facts({'notice_period':'21 days','exception':'5 days'}),{'notice_days':21,'exception_days':5})
        self.assertEqual(canonical_fact('exception','urgent application'),('exception','urgent application'))
        self.assertEqual(canonical_fact('notice_period','2 weeks'),('notice_period','2 weeks'))
    def test_canonical_names_take_precedence(self):
        self.assertEqual(canonical_facts({'filing_date':'2028-01-01','filing_deadline':'2028-02-01'}),{'filing_deadline':'2028-02-01'})
        self.assertEqual(canonical_facts({'filing_deadline':'2028-02-01','filing_date':'2028-01-01'}),{'filing_deadline':'2028-02-01'})
    def test_unconfirmed_date_contract_requires_explicit_grounding(self):
        goal='Is the hearing date confirmed?';answer='The court has not yet confirmed the hearing date.';claims=[{'exact_source_match':True,'support':'supported','quote':'As of today, no court confirmation has arrived.'}]
        self.assertTrue(unconfirmed_hearing(goal,answer,claims,{}));self.assertFalse(unconfirmed_hearing(goal,answer,[],{}));self.assertFalse(unconfirmed_hearing(goal,answer,claims,{'hearing':'2030-01-01'}));self.assertFalse(unconfirmed_hearing('Check the invoice',answer,claims,{}))
        claims[0]['support']='unsupported';self.assertTrue(unconfirmed_hearing(goal,answer,claims,{'confirmed_hearing':None}));self.assertFalse(unconfirmed_hearing(goal,answer,claims,{}))
        self.assertEqual(canonical_fact('court_confirmed_hearing',False),('confirmed_hearing',None))
