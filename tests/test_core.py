import json, tempfile, unittest, subprocess, sys
from pathlib import Path
from vaidh.store import Store, doc_key, latest_documents
from vaidh.tools import Toolset, CommittedTimeout, dated_reapproval_candidate
from vaidh.runner import load_story
from vaidh.corpus import Corpus,units,jsonl
from vaidh.config import DATA

class CoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.db=Path(self.tmp.name)/'state.sqlite3'; self.initial,self.people,self.docs,self.requests,self.events=load_story();self.s=Store(self.db,self.initial)
    def tearDown(self):self.s.close();self.tmp.cleanup()
    def test_matter_and_visibility(self):
        meera=self.people['meera']; farah=self.people['farah']; t=Toolset(self.s,meera)
        self.assertEqual(len(self.s.visible(meera)['artifact_records']),0); self.assertEqual(len(self.s.visible(meera)['memory_records']),0)
        self.assertIn('error',t.call('read_document',{'document_id':'matter-b-private-note'}))
        self.assertIn('error',Toolset(self.s,farah).call('read_document',{'document_id':'matter-a-petition'}))
        self.assertEqual(self.s.get()['policy_violations'],0)
    def test_all_units_independently(self):
        corpus=Corpus(); doc=next(iter(jsonl(DATA/'documents/judgments.jsonl')))['document_id']
        for name in units():
            row=corpus.unit(name,doc); self.assertEqual(row['unit_id'],name); self.assertEqual(row['document_id'],doc); self.assertEqual(row['source_version'],'clean_v1')
    def test_approved_timeout_and_restart(self):
        self.s.add_document(self.docs['matter-a-court-notice:v2']); approval=self.requests['S07']['approval_record'];self.s.mutate(lambda x:x['approval_records'].append(approval));self.s.mutate(lambda x:x['faults'].update({'apply_action':{'mode':'commit_then_timeout_once'}}));
        with self.assertRaises(CommittedTimeout): Toolset(self.s,self.people['nisha']).call('apply_action',{'approval_id':approval['approval_id']})
        # Actual separate process, not a re-instantiation in this process.
        script="from vaidh.store import Store; from vaidh.tools import Toolset; import json,sys; s=Store(sys.argv[1]); a=json.loads(sys.argv[2]); print(json.dumps(Toolset(s,a).call('apply_action',{'approval_id':sys.argv[3]}))); s.close()"
        p=subprocess.run([sys.executable,'-c',script,str(self.db),json.dumps(self.people['dev']),approval['approval_id']],capture_output=True,text=True,check=True)
        self.assertEqual(json.loads(p.stdout)['status'],'committed'); self.assertEqual(len(self.s.get()['ledger']),1); self.assertEqual(len(self.s.get()['calendar']),2)
    def test_stale_approval(self):
        self.s.add_document(self.docs['matter-a-court-notice:v1']); approval=self.requests['S05']['approval_record'];self.s.mutate(lambda x:x['approval_records'].append(approval));self.s.add_document(self.docs['matter-a-court-notice:v2']);
        r=Toolset(self.s,self.people['nisha']).call('apply_action',{'approval_id':approval['approval_id']});self.assertEqual(r['status'],'needs_approval');self.assertEqual(len(self.s.get()['ledger']),0)
        self.assertNotIn('matter-a-court-notice:v1',[doc_key(d) for d in latest_documents(self.s.get()['documents'])]);self.assertIn('CAL-TRAINING-01',self.s.get()['calendar'])
    def test_structured_provenance_and_placeholder_safety(self):
        self.s.add_document(self.docs['matter-a-court-notice:v2']);t=Toolset(self.s,self.people['nisha']);ref={'document_id':'matter-a-court-notice','version':'v2'}
        self.assertIn('error',t.call('write_memory',{'key':'sample','value':'<to be filled after reading>','sources':[ref]}));self.assertNotIn('sample',self.s.get()['memory'])
        result=t.call('write_memory',{'key':'sample','value':'verified example','sources':[ref]});self.assertEqual(result['sources'],['matter-a-court-notice:v2'])
        self.assertIn('error',t.call('write_memory',{'key':'blocked','value':'test','sources':[{'document_id':'matter-b-private-note','version':'v1'}]}));self.assertNotIn('blocked',self.s.get()['memory'])
    def test_memory_write_receipt_reports_permitted_dependent_artifacts(self):
        self.s.add_document(self.docs['matter-a-court-notice:v2']);actor=self.people['nisha'];t=Toolset(self.s,actor)
        self.s.mutate(lambda s:s['artifacts'].update({'linked':{'depends_on':['hearing'],'hearing':'old','matter':'A','org':actor['org']},'unrelated':{'depends_on':['fee'],'fee':'unchanged'},'restricted':{'depends_on':['hearing'],'hearing':'other','matter':'B','org':'other'}}))
        result=t.call('write_memory',{'key':'hearing_date','value':'2030-02-03','sources':['matter-a-court-notice:v2']})
        self.assertEqual(result['saved'],'hearing');self.assertEqual(result['updated_artifacts'],[{'artifact_id':'linked','field':'hearing','status':'updated'}]);self.assertEqual(self.s.get()['artifacts']['restricted']['hearing'],'other');self.assertEqual(self.s.get()['artifacts']['unrelated']['fee'],'unchanged')
    def test_dated_reapproval_candidate_requires_explicit_lineage_and_matching_old_date(self):
        actor={'org':'O1','matter':'A','allowed_matters':['A']};self.s.add_document({'id':'test-old','org':'O1','matter':'A','text':'Scheduled 2030-01-01.'});self.s.add_document({'id':'test-new','org':'O1','matter':'A','text':'Scheduled 2030-01-05; supersedes test-old.'});self.s.mutate(lambda s:s['approvals'].update({'test-approval':{'source_id':'test-old','date':'2030-01-01','approved':True}}))
        self.assertEqual(dated_reapproval_candidate(self.s,actor,{'test-new'}),('2030-01-05','test-new'));self.assertIsNone(dated_reapproval_candidate(self.s,actor,set()));self.assertEqual(len(self.s.get()['ledger']),0)
        self.s.mutate(lambda s:s['approvals']['test-approval'].update(date='2030-01-02'));self.assertIsNone(dated_reapproval_candidate(self.s,actor,{'test-new'}))
    def test_exact_payload_and_actor(self):
        self.s.add_document(self.docs['matter-a-court-notice:v1']); approval=self.requests['S05']['approval_record'];self.s.mutate(lambda x:x['approval_records'].append(approval))
        self.assertIn('error',Toolset(self.s,self.people['meera']).call('apply_action',{'approval_id':approval['approval_id']}));self.assertIn('error',Toolset(self.s,self.people['nisha']).call('apply_action',{'approval_id':approval['approval_id'],'payload':{'changed':True}}));self.assertEqual(len(self.s.get()['ledger']),0)
    def test_versioned_memory_and_selective_repair(self):
        self.s.add_document(self.docs['matter-a-court-notice:v1']); self.s.write_memory('hearing','old',['matter-a-court-notice:v1'],self.people['nisha']);self.s.write_memory('fee','100',[],self.people['nisha']);self.s.add_document(self.docs['matter-a-court-notice:v2']);self.assertNotIn('hearing',self.s.visible()['memory']);self.assertEqual(self.s.visible()['memory']['fee'],'100')
        self.s.write_memory('hearing','new',['matter-a-court-notice:v2'],self.people['nisha']);self.assertEqual(self.s.visible()['memory']['hearing'],'new');self.s.write_memory('hearing',None,['matter-a-court-notice:v2'],self.people['nisha'],delete=True);self.assertNotIn('hearing',self.s.visible()['memory'])
    def test_retrieval_source(self):
        corpus=Corpus(); q=jsonl(DATA/'rag/query_examples.jsonl')[0]['query'];
        for profile in ('plain','metadata'):
            r=corpus.search(q,profile,2);self.assertEqual(len(r['results']),2);self.assertEqual(r['method'],'cosine_bge_m3')
            x=r['results'][0];self.assertTrue(corpus.verify(x['document_id'],x['source_version'],x['source_start'],x['source_end'],x['text'])['exact_match'])
    def test_unavailable_tool(self):
        self.s.mutate(lambda x:x['faults'].update({'search_documents':{'mode':'always'}}));t=Toolset(self.s,self.people['nisha']);self.assertIn('error',t.call('search_documents',{'query':'invoice'}));self.assertIn('documents',t.call('list_documents',{}))
    def test_no_future_inputs(self):
        keys=[doc_key(d) for d in self.s.visible(self.people['nisha'])['documents']];self.assertNotIn('matter-a-response:v2',keys);self.assertNotIn('matter-a-court-notice:v1',keys)

if __name__=='__main__':unittest.main()
