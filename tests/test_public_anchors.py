import importlib.util,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from vaidh.store import Store
path=Path(__file__).resolve().parents[1]/'revisions/source-anchors-v12/agent.py'
spec=importlib.util.spec_from_file_location('vaidh.source_anchor_test',path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
class PublicAnchorTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.actor={'org':'O1','matter':'A','allowed_matters':['A']};self.store=Store(Path(self.tmp.name)/'state.sqlite3',{'actor':self.actor,'documents':[]})
    def tearDown(self):self.store.close();self.tmp.cleanup()
    def finish(self,source,quote,text,observed=True):
        agent=module.Agent(self.store,self.actor,available=[])
        if observed:self.store.log('tool_end',tool='search_court',status='ok',result={'results':[{'document_id':'court-synthetic','chunk_id':'chunk-synthetic','source_version':'clean_v1','text':text}]})
        final={'outcome':'success','answer':'Synthetic review.','facts':{},'evidence_ids':[source],'claims':[{'claim':'Synthetic quoted statement.','source_id':source,'source_version':'clean_v1','quote':quote,'start':0,'end':0,'support':'supported'}]}
        with patch('vaidh.corpus.documents',return_value={'court-synthetic':{'text':text}}):return agent._finish('Review the synthetic source.',final,[])
    def test_observed_chunk_alias_and_unique_quote_are_repaired(self):
        result=self.finish('chunk-synthetic','exact passage','Prefix exact passage suffix.')
        self.assertEqual(result['evidence_ids'],['court-synthetic']);self.assertEqual(result['claims'][0]['source_id'],'court-synthetic');self.assertTrue(result['claims'][0]['exact_source_match']);self.assertEqual(result['claims'][0]['start'],7)
    def test_unseen_or_ambiguous_or_paraphrased_quote_is_not_repaired(self):
        for source,quote,text,observed in [('chunk-unseen','exact','exact',True),('chunk-synthetic','exact','exact exact',True),('chunk-synthetic','paraphrase','different',True),('chunk-synthetic','exact','exact',False)]:
            with self.subTest(source=source,text=text,observed=observed):self.assertFalse(self.finish(source,quote,text,observed)['claims'][0]['exact_source_match'])
