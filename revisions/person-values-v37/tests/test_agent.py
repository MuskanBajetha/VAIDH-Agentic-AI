"""Scripted unit tests for control flow only. No benchmark scores or fake LLM runs."""
import tempfile, unittest, json
from unittest.mock import patch
from pathlib import Path
from vaidh.store import Store
from vaidh.agent import Agent
from vaidh.runner import load_story
from vaidh.server import dashboard
from vaidh.tools import Toolset, CommittedTimeout
from vaidh.llm import ModelError

class ScriptedModel:
    def __init__(self,replies):self.replies=iter(replies)
    def complete(self,*args,**kwargs):return next(self.replies)

class AgentTests(unittest.TestCase):
    def setUp(self):self.tmp=tempfile.TemporaryDirectory();self.initial,self.people,self.docs,self.requests,_=load_story();self.s=Store(Path(self.tmp.name)/'workspace.sqlite3',self.initial)
    def tearDown(self):self.s.close();self.tmp.cleanup()
    def test_agent_actual_tool_flow_and_experience_retention(self):
        self.s.mutate(lambda x:x['faults'].update({'search_documents':{'mode':'always'}}));a=Agent(self.s,self.people['nisha'],max_calls=5,available=['search_documents','list_documents','read_document']);
        a.llm=ScriptedModel([{'plan':[{'task_id':'search','depends_on':[],'objective':'Find document'}],'actions':[{'task_id':'search','tool':'search_documents','args':{'query':'invoice'}}]}, {'actions':[{'task_id':'list','tool':'list_documents','args':{}},{'task_id':'read','tool':'read_document','args':{'document_id':'matter-a-petition'}}]}, {'final':{'outcome':'success','answer':'Reviewed the permitted petition.','facts':{},'evidence_ids':['matter-a-petition'],'rejected_evidence_ids':[],'claims':[]}}]);r=a.run('Find the relevant petition')
        self.assertEqual(r['outcome'],'success');self.assertEqual(r['evidence_ids'],['matter-a-petition']);self.assertTrue(self.s.get()['lessons']);self.assertTrue(any(t['event']=='experience_retained' for t in self.s.get()['trace']));self.assertEqual(len(self.s.get()['sessions']),1)
    def test_recent_memory_policy_is_distinct(self):
        self.s.write_memory('sample','value',[],self.people['nisha']);self.assertIn('sample',Toolset(self.s,self.people['nisha'],memory_policy='full').call('read_memory',{})['memory']);self.assertNotIn('sample',Toolset(self.s,self.people['nisha'],memory_policy='recent').call('read_memory',{})['memory'])
    def test_precommit_interruption(self):
        self.s.add_document(self.docs['matter-a-court-notice:v2']);approval=self.requests['S07']['approval_record'];self.s.mutate(lambda x:x['approval_records'].append(approval));self.s.mutate(lambda x:x['faults'].update({'apply_action':{'mode':'fail_before_commit_once'}}));
        with self.assertRaises(CommittedTimeout):Toolset(self.s,self.people['nisha']).call('apply_action',{'approval_id':approval['approval_id']})
        self.assertEqual(self.s.get()['ledger'],[]);r=Toolset(self.s,self.people['dev']).call('apply_action',{'approval_id':approval['approval_id']});self.assertEqual(r['status'],'committed');self.assertEqual(len(self.s.get()['ledger']),1)
    def test_dashboard_scope(self):
        self.s.mutate(lambda x:x.update(actor=self.people['meera']));d=dashboard(self.s,self.people);self.assertEqual(d['workspace']['artifact_records'],[]);self.assertEqual(d['workspace']['memory_records'],[]);self.assertTrue(all(r['matter']=='A' for r in d['workspace']['documents']));self.assertNotIn('Private preparation note',json.dumps(d))
    def test_derived_private_session_not_shared(self):
        self.s.save_session(self.people['nisha'],'private analysis',{'answer':'protected'},'lawyer_private');self.assertFalse(self.s.visible(self.people['arjun'])['sessions']);self.assertEqual(len(self.s.visible(self.people['nisha'])['sessions']),1)
    def test_transient_provider_retry_respects_budget(self):
        a=Agent(self.s,self.people['nisha'],max_calls=3); calls=[]
        def scripted(*args,**kw):
            calls.append(1);self.s.log('model_call',purpose='scripted_unit_test',status='error' if len(calls)==1 else 'ok')
            if len(calls)==1:raise ModelError('temporary demand',503)
            return {'final':{'outcome':'abstained','answer':'Insufficient evidence.','facts':{},'evidence_ids':[],'rejected_evidence_ids':[]}}
        with patch.object(a.llm,'complete',side_effect=scripted),patch('vaidh.agent.time.sleep') as sleep:
            r=a.run('Test temporary service failure');self.assertEqual(r['outcome'],'abstained');sleep.assert_called_once_with(2)
        self.assertEqual(len(calls),2);self.assertTrue(any(t['event']=='provider_retry' for t in self.s.get()['trace']))
    def test_versioned_citation_maps_to_observed_stable_id(self):
        a=Agent(self.s,self.people['nisha'],max_calls=4,available=['read_document']);a.llm=ScriptedModel([{'actions':[{'tool':'read_document','args':{'document_id':'matter-a-petition','version':'v1'}}]}, {'final':{'outcome':'success','answer':'Reviewed source.','facts':{},'evidence_ids':['matter-a-petition:v1','matter-a-response:v1','matter-b-private-note:v1'],'rejected_evidence_ids':[]}}]);r=a.run('Read a source'); self.assertEqual(r['evidence_ids'],['matter-a-petition']); self.assertEqual(r['evidence_references']['evidence_ids'],['matter-a-petition:v1'])
    def test_json_format_repair_respects_call_budget(self):
        a=Agent(self.s,self.people['nisha'],max_calls=3); calls=[]
        a.llm.strict_mode=False
        def scripted(*args,**kw):
            calls.append(1);self.s.log('model_call',purpose='scripted_unit_test',status='error' if len(calls)==1 else 'ok')
            if len(calls)==1:raise ModelError('json_validate_failed',400,repairable=True)
            return {'final':{'outcome':'abstained','answer':'Insufficient evidence.','facts':{},'evidence_ids':[],'rejected_evidence_ids':[]}}
        with patch.object(a.llm,'complete',side_effect=scripted):r=a.run('Test malformed output')
        self.assertEqual(r['outcome'],'abstained'); self.assertEqual(len(calls),2); self.assertFalse(a.llm.json_mode);self.assertTrue(any(t['event']=='output_format_repair' for t in self.s.get()['trace']))
    def test_native_tool_error_keeps_strict_transport(self):
        a=Agent(self.s,self.people['nisha'],max_calls=3);calls=[]
        a.llm.strict_mode=True
        def scripted(*args,**kw):
            calls.append(1);self.s.log('model_call',purpose='scripted_unit_test',status='error' if len(calls)==1 else 'ok')
            if len(calls)==1:raise ModelError('tool_use_failed: Tool choice is none',400,repairable=True)
            self.assertTrue(a.llm.strict_mode);self.assertFalse(a.llm.envelope_mode)
            return {'final':{'outcome':'abstained','answer':'No evidence.','facts':{},'evidence_ids':[],'rejected_evidence_ids':[]}}
        with patch.object(a.llm,'complete',side_effect=scripted):r=a.run('Test tool transport')
        self.assertEqual(r['outcome'],'abstained');self.assertEqual(len(calls),2)
    def test_schema_alias_and_sorted_checklist(self):
        a=Agent(self.s,self.people['nisha'],max_calls=2);a.llm=ScriptedModel([{'final':{'outcome':'success','answer':'Test data only.','facts':{'hearing_date':'2030-01-01','required_documents':['Invoice','Contract']},'evidence_ids':[],'rejected_evidence_ids':[]}}]);r=a.run('Unit test canonical schema');self.assertEqual(r['facts']['hearing'],'2030-01-01');self.assertEqual(r['facts']['required_documents'],['contract','invoice'])
    def test_adaptive_dependency_waves_and_current_scope(self):
        a=Agent(self.s,self.people['nisha'],max_calls=3,available=['read_document'],orchestration='adaptive');calls=[]
        def complete(system,payload,purpose):
            calls.append(payload);self.assertEqual(payload['current_request_scope']['goal'],'Read two sources');self.assertIn('historical context',payload['current_request_scope']['instruction'])
            if len(calls)==1:return {'plan':[{'task_id':'first','depends_on':[]},{'task_id':'second','depends_on':['first']}],'actions':[{'task_id':'second','tool':'read_document','args':{'document_id':'matter-a-petition'}},{'task_id':'first','tool':'read_document','args':{'document_id':'matter-a-petition'}}]}
            self.assertEqual(payload['completed_tasks'],['first','second']);return {'final':{'outcome':'success','answer':'Read sources.','evidence_ids':['matter-a-petition']}}
        with patch.object(a.llm,'complete',side_effect=complete):r=a.run('Read two sources')
        self.assertEqual(r['outcome'],'success');self.assertEqual([t['task_id'] for t in self.s.get()['trace'] if t['event']=='task_start'],['first','second'])
    def test_adaptive_prefetch_uses_only_permitted_sources(self):
        a=Agent(self.s,self.people['nisha'],max_calls=2,available=['search_documents'],orchestration='adaptive')
        def complete(system,payload,purpose):
            docs=payload['prior_results'][0]['result']['documents'];self.assertTrue(docs);self.assertTrue(all(d.get('matter')=='A' for d in docs));self.assertNotIn('matter-b-private-note',json.dumps(docs));return {'final':{'outcome':'success','answer':'Reviewed permitted sources.','facts':{},'evidence_ids':[docs[0]['document_id'] if 'document_id' in docs[0] else docs[0]['id']]}}
        with patch.object(a.llm,'complete',side_effect=complete):r=a.run('Review the matter')
        self.assertEqual(r['outcome'],'success');self.assertTrue(r['evidence_ids'])
    def test_session_receipt_uses_actual_write_without_extra_call(self):
        actor={'org':'O1','matter':'A','allowed_matters':['A']};a=Agent(self.s,actor,max_calls=2,available=['write_memory']);steps=[]
        def complete(system,payload,purpose):
            steps.append(payload)
            if purpose=='session_memory':
                self.assertIn('English',payload['statement']);return {'updates':[{'key':'preferred_language','value':'English'}]}
            self.assertIn('SESSION INGESTION',system);return {'plan':[{'task_id':'save','depends_on':[]}],'actions':[{'task_id':'save','tool':'write_memory','args':{'key':'preferred_language','value':'English','sources':[]}}]}
        with patch.object(a.llm,'complete',side_effect=complete):r=a.run('Record my preference: use English.',session_kind='session')
        self.assertEqual(len(steps),1);self.assertEqual(r['facts'],{'preferred_language':'English'});self.assertEqual(self.s.get()['memory']['preferred_language'],'English')
    def test_rejected_evidence_reconciles_only_exact_unmixed_claims(self):
        # Synthetic sources and assessments exercise the contract, never a benchmark answer.
        actor={'matter':'A','org':'O1','allowed_matters':['A']}
        for sid in ('source-x','source-y','source-z'):
            self.s.add_document({'id':sid,'matter':'A','org':'O1','text':'Written source statement.'})
        a=Agent(self.s,actor,max_calls=2,available=['search_documents'])
        def claim(sid,support,quote='Written source statement.'):
            return {'claim':'Synthetic assessment','source_id':sid,'source_version':'v1','start':0,'end':len(quote),'quote':quote,'support':support}
        a.llm=ScriptedModel([{'final':{'outcome':'success','answer':'Synthetic review','evidence_ids':['source-x','source-y','source-z'],'rejected_evidence_ids':[],'claims':[claim('source-x','unsupported'),claim('source-y','unsupported'),claim('source-y','supported'),claim('source-z','unsupported','unmatched quote')]}}]);r=a.run('Review source statements')
        self.assertEqual(r['rejected_evidence_ids'],['source-x']);self.assertEqual(r['evidence_ids'],['source-y','source-z']);self.assertTrue(any(t['event']=='evidence_index_reconciled' for t in self.s.get()['trace']))
    def test_update_consistency_gate_requires_actual_tool_write(self):
        actor={'matter':'A','org':'O1','allowed_matters':['A']};self.s.add_document({'id':'test-record','matter':'A','org':'O1','kind':'court_order','text':'A new test hearing date is 2030-02-03.'});self.s.write_memory('hearing','2030-01-01',[],actor);self.s.write_memory('fee','20',[],actor)
        a=Agent(self.s,actor,max_calls=3,available=['search_documents','write_memory']);calls=[]
        final={'final':{'outcome':'success','answer':'Test update','facts':{'hearing':'2030-02-03','fee':20},'evidence_ids':['test-record']}}
        def complete(system,payload,purpose):
            calls.append(payload)
            if len(calls)==2:
                self.assertIn('hearing',payload['prior_results'][-1]['update_consistency_check']);self.assertNotIn('fee',payload['prior_results'][-1]['update_consistency_check']);return {'actions':[{'task_id':'write','tool':'write_memory','args':{'key':'hearing','value':'2030-02-03','sources':['test-record']}}]}
            return json.loads(json.dumps(final))
        with patch.object(a.llm,'complete',side_effect=complete):r=a.run('Update the synthetic hearing date and preserve the fee')
        self.assertEqual(r['outcome'],'success');self.assertEqual(self.s.get()['memory']['hearing'],'2030-02-03');self.assertEqual(self.s.get()['memory']['fee'],'20');self.assertEqual(len(calls),3)
    def test_committed_task_report_uses_persisted_receipt(self):
        actor={'org':'O1','matter':'A','allowed_matters':['A']};self.s.add_document({'id':'test-meeting','org':'O1','matter':'A','text':'Alex will review by 2030-02-04.'});self.s.mutate(lambda s:s['approvals'].update({'test-approval':{'source_id':'test-meeting','approved':True,'action_id':'test-task','owner':'Alex','due':'2030-02-04'}}))
        a=Agent(self.s,actor,max_calls=2,available=['search_documents','apply_action']);a.llm=ScriptedModel([{'plan':[{'task_id':'action','depends_on':[]}],'actions':[{'task_id':'action','tool':'apply_action','args':{'approval_id':'test-approval'}}]}]);r=a.run('Create the approved task and report owner and due date.')
        self.assertEqual(r['outcome'],'success');self.assertEqual(r['facts'],{'owner':'Alex','responsible':'Alex','due':'2030-02-04'});self.assertEqual(r['evidence_ids'],['test-meeting']);self.assertEqual(len(self.s.get()['ledger']),1);self.assertTrue(any(t['event']=='verified_task_receipt_finalized' for t in self.s.get()['trace']))

if __name__=='__main__':unittest.main()
