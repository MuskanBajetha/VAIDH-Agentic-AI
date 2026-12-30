import unittest
from tools.audit_research_scores import check_judgement
class ResearchJudgeCompletenessTests(unittest.TestCase):
    def setUp(self):
        self.ref={'required_findings':[{'id':'finding-new'}],'checked_claims':[{'label':'supported'}]}
        self.assessment={'judgement':{'findings':[{'id':'finding-new','covered':False}],'checked_claims':[{'index':0,'accepted':False,'uncertain':False}]},'metrics':{'issue_coverage':0,'false_acceptance':0,'false_rejection':1}}
    def test_complete_explicit_decisions_preserve_zero_coverage(self):
        result=check_judgement(self.ref,self.assessment);self.assertTrue(result['coverage_decisions_complete']);self.assertTrue(result['claim_decisions_complete']);self.assertEqual(result['validated_issue_coverage'],0)
    def test_missing_claim_decision_is_unknown_not_measured_rejection(self):
        self.assessment['judgement']['checked_claims']=[];result=check_judgement(self.ref,self.assessment)
        self.assertFalse(result['claim_decisions_complete']);self.assertIsNone(result['validated_false_rejection']);self.assertEqual(result['validated_issue_coverage'],0)
    def test_duplicate_or_boolean_indices_are_rejected(self):
        self.assessment['judgement']['checked_claims']*=2;self.assertFalse(check_judgement(self.ref,self.assessment)['claim_decisions_complete'])
        self.assessment['judgement']['checked_claims']=[{'index':False,'accepted':False,'uncertain':False}];self.assertFalse(check_judgement(self.ref,self.assessment)['claim_decisions_complete'])
