import copy,tempfile,unittest
from pathlib import Path
from vaidh.claim_grounding import prepare,apply
from vaidh.native_schema import NativeWireError
from vaidh.agent import Agent
from vaidh.store import Store
class ClaimGroundingTests(unittest.TestCase):
 def setUp(self):
  self.text='The respondent asserts that the full invoice was paid on 2 May 2034.'
  self.claim={'claim':'The respondent asserts payment.','source_id':'source-note','source_version':'v1','quote':'The full invoice was paid.','start':900,'end':930,'support':'uncertain'}
  self.history=[{'action':{'tool':'read_document'},'result':{'document_id':'source-note','version':'v1','text':self.text}}]
 def test_observed_anchor_hydrates_only_quote_fields(self):
  payload=prepare([self.claim],self.history,{});qid=payload['requests'][0]['allowed_anchors'][0];fixed,changed=apply([self.claim],payload,{'matches':[{'claim_index':0,'quote_anchor':qid}]})
  self.assertEqual(changed,[0]);self.assertEqual(fixed[0]['quote'],self.text);self.assertEqual(fixed[0]['support'],'uncertain');self.assertEqual(fixed[0]['claim'],self.claim['claim']);self.assertEqual(fixed[0]['original_model_quote'],self.claim['quote']);self.assertEqual(self.claim['start'],900)
 def test_no_match_preserves_original_warning_candidate(self):
  payload=prepare([self.claim],self.history,{});fixed,changed=apply([self.claim],payload,{'matches':[{'claim_index':0,'quote_anchor':'no_match'}]});self.assertEqual(fixed,[self.claim]);self.assertEqual(changed,[])
 def test_unobserved_and_exact_quotes_do_not_request_alignment(self):
  self.assertEqual(prepare([self.claim],[],{})['requests'],[]);c={**self.claim,'quote':self.text};self.assertEqual(prepare([c],self.history,{})['requests'],[])
 def test_unknown_duplicate_and_missing_decisions_rejected(self):
  payload=prepare([self.claim],self.history,{})
  for matches in ([],[{'claim_index':0,'quote_anchor':'unknown'}],[{'claim_index':0,'quote_anchor':'no_match'}]*2):
   with self.assertRaises(NativeWireError):apply([self.claim],payload,{'matches':matches})
 def test_other_source_is_not_offered(self):
  history=[{'action':{'tool':'read_document'},'result':{'document_id':'different','version':'v1','text':self.text}}];self.assertEqual(prepare([self.claim],history,{})['requests'],[])
 def test_valid_global_anchor_from_another_claim_still_rejected(self):
  other={**self.claim,'source_id':'other-note'};history=self.history+[{'action':{'tool':'read_document'},'result':{'document_id':'other-note','version':'v1','text':'A different source records a separate disputed payment position.'}}];payload=prepare([self.claim,other],history,{})
  wrong=payload['requests'][1]['allowed_anchors'][0]
  with self.assertRaises(NativeWireError):apply([self.claim,other],payload,{'matches':[{'claim_index':0,'quote_anchor':wrong},{'claim_index':1,'quote_anchor':'no_match'}]})
 def finish(self,budget_exhausted=False):
  actor={'id':'reader','org':'O','matter':'A','allowed_matters':['A'],'allowed_visibility':['matter_shared']}
  with tempfile.TemporaryDirectory() as d:
   store=Store(Path(d)/'state.sqlite3',{'actor':actor,'documents':[{'document_id':'source-note','version':'v1','text':self.text,'org':'O','matter':'A','visibility':'matter_shared'}]});agent=Agent(store,actor,max_calls=1);read=agent.tools.call('read_document',{'document_id':'source-note'});agent.observed_history=[{'action':{'tool':'read_document'},'result':read}];agent.provider='groq'
   class Grounder:
    ready=True;strict_mode=True;calls=0
    def complete(self,prompt,payload,purpose):
     self.calls+=1;store.log('model_call',status='ok',purpose=purpose);return {'matches':[{'claim_index':r['claim_index'],'quote_anchor':r['allowed_anchors'][0]} for r in payload['requests']]}
   grounder=Grounder();agent.llm=grounder
   if budget_exhausted:store.log('model_call',status='ok',purpose='agent_step')
   r=agent._finish('Summarize the source.',{'outcome':'success','answer':'The respondent asserts payment.','facts':{'custom':'unchanged'},'claims':[self.claim],'evidence_ids':['source-note']},[]);trace=store.get()['trace'];store.close();return r,grounder.calls,trace
 def test_grounding_call_obeys_budget_and_preserves_outcome_facts(self):
  r,calls,trace=self.finish();self.assertEqual(calls,1);self.assertTrue(r['claims'][0]['exact_source_match']);self.assertEqual(r['claims'][0]['support'],'uncertain');self.assertEqual(r['facts'],{'custom':'unchanged'});self.assertEqual(r['outcome'],'success');self.assertTrue(any(t['event']=='claim_grounding_completed' for t in trace))
 def test_no_budget_retains_unmatched_quote_and_warning(self):
  r,calls,trace=self.finish(True);self.assertEqual(calls,0);self.assertFalse(r['claims'][0]['exact_source_match']);self.assertEqual(len(r['verification_warnings']),1)
