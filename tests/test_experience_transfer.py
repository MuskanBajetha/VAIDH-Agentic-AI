import copy,unittest
from tools.experience_transfer import transfer_fixture

class TransferFixtureTests(unittest.TestCase):
    def setUp(self):
        self.source={'actor':{'org':'O1','matter':'A'},'lessons':[{'lesson':'Use listing when search is unavailable.','source_execution':'test-only'}],'sessions':[{'result':{'answer':'OLD ANSWER'}}],'trace':[{'event':'test-only'}],'result':{'answer':'OLD ANSWER'},'documents':[{'id':'old','text':'OLD ANSWER'}],'faults':{'search_documents':{'mode':'always'}}}
    def test_only_lesson_intervention_differs(self):
        control=transfer_fixture(self.source,False);treatment=transfer_fixture(self.source,True)
        self.assertEqual([key for key in control if control[key]!=treatment[key]],['lessons'])
        self.assertFalse(control['lessons']);self.assertTrue(treatment['lessons'])
    def test_previous_answer_not_carried_into_new_context(self):
        fixture=transfer_fixture(self.source,True)
        self.assertFalse(fixture['sessions']);self.assertFalse(fixture['trace']);self.assertFalse(fixture['result']);self.assertNotIn('OLD ANSWER',str(fixture));self.assertEqual(len(fixture['documents']),10)
        self.assertEqual(self.source['result']['answer'],'OLD ANSWER')
    def test_cannot_fake_acquisition_from_no_lesson(self):
        self.source['lessons']=[]
        with self.assertRaises(ValueError):transfer_fixture(self.source,True)
