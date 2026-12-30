import tempfile,unittest
from pathlib import Path
from vaidh.agent import Agent
from vaidh.store import Store
class LiteralExcerptIntegrationTests(unittest.TestCase):
 def run_final(self,read=True,text=None):
  q='The payment statement remains disputed by the opposing party.'
  actor={'id':'reviewer','org':'O','matter':'A','allowed_matters':['A'],'allowed_visibility':['matter_shared']}
  document={'document_id':'source-note','version':'v1','text':text or q+' Further qualifications follow.','org':'O','matter':'A','visibility':'matter_shared'}
  with tempfile.TemporaryDirectory() as d:
   store=Store(Path(d)/'state.sqlite3',{'actor':actor,'documents':[document]});agent=Agent(store,actor)
   if read:agent.tools.call('read_document',{'document_id':'source-note'})
   claim={'claim':'A party disputes payment.','source_id':'source-note','source_version':'v1','start':0,'end':900,'quote':q+'...','support':'unsupported'}
   result=agent._finish('Review the permitted source.',{'outcome':'success','answer':'The party position is disputed.','facts':{},'claims':[claim],'evidence_ids':['source-note']},[]);trace=store.get()['trace'];store.close();return result,trace
 def test_exact_literal_repair_preserves_negative_support_and_original(self):
  result,trace=self.run_final();c=result['claims'][0];self.assertTrue(c['exact_source_match']);self.assertEqual(c['support'],'unsupported');self.assertTrue(c['original_model_quote'].endswith('...'));self.assertIn('source-note',result['rejected_evidence_ids']);self.assertTrue(any(t['event']=='citation_literal_excerpt_repaired' for t in trace))
 def test_unobserved_source_is_not_repaired(self):
  result,trace=self.run_final(False);self.assertFalse(result['claims'][0]['exact_source_match']);self.assertFalse(any(t['event']=='citation_literal_excerpt_repaired' for t in trace))
 def test_duplicate_literal_is_not_repaired(self):
  q='The payment statement remains disputed by the opposing party.';result,_=self.run_final(text=q+q);self.assertFalse(result['claims'][0]['exact_source_match'])
