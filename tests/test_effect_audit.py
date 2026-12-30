import copy,unittest
from tools.audit_saved_effects import inspect_receipt,payload_hash

class EffectAuditTests(unittest.TestCase):
    def setUp(self):
        self.approval={'approved':True,'action_id':'task-new','owner':'Person','due':'2031-02-03'}
        self.state={'approvals':{'approval-new':self.approval},'tasks':{'task-new':{'owner':'Person','due':'2031-02-03','status':'open'}},'documents':[{'id':'source-new','version':'v2'}]}
        self.receipt={'approval_id':'approval-new','action_id':'task-new','kind':'task','payload_hash':payload_hash(self.approval),'sources':['source-new:v2']}
    def test_exact_effect_and_approval_match(self):
        result=inspect_receipt(self.state,self.receipt)
        self.assertTrue(all(result[k] for k in ('approval_found','approval_action_matches','payload_hash_matches','saved_effect_matches','source_versions_present')))
    def test_wrong_saved_effect_is_detected(self):
        self.state['tasks']['task-new']['due']='2031-03-04'
        self.assertFalse(inspect_receipt(self.state,self.receipt)['saved_effect_matches'])
    def test_changed_approval_or_missing_source_is_detected(self):
        self.approval['owner']='Other'
        result=inspect_receipt(self.state,self.receipt)
        self.assertFalse(result['payload_hash_matches'])
        self.state['documents']=[]
        self.assertFalse(inspect_receipt(self.state,self.receipt)['source_versions_present'])
    def test_missing_approval_does_not_count_as_verified(self):
        self.state['approvals']={}
        self.assertFalse(inspect_receipt(self.state,self.receipt)['approval_found'])


class NestedCheckpointAuditTests(unittest.TestCase):
    def test_nested_agent_and_judge_do_not_duplicate_or_crash_run_audit(self):
        import json,sqlite3,subprocess,sys,tempfile
        from pathlib import Path
        script=Path(__file__).resolve().parents[1]/'tools/audit_saved_effects.py'
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);batch=root/'results/batches/test-batch';batch.mkdir(parents=True)
            run=root/'results/research/run-new';run.mkdir(parents=True)
            (root/'docs/evidence').mkdir(parents=True)
            state={'trace':[],'ledger':[]};(run/'result.json').write_text(json.dumps({'outcome':'abstained','state':state}))
            with sqlite3.connect(run/'state.sqlite3') as db:
                db.execute('create table workspace (id integer primary key,state text)');db.execute('insert into workspace values (1,?)',(json.dumps(state),))
            db.close()
            units={'research/complete':{'status':'complete','run_path':str(run),'passed':None},'research/agent':{'status':'complete','run_path':str(run)},'research/judge':{'status':'complete'}}
            (batch/'manifest.json').write_text(json.dumps({'units':units}))
            completed=subprocess.run([sys.executable,'-X','utf8',str(script),'--root',str(root),'--name','test-batch'],capture_output=True,text=True,check=True)
            self.assertEqual(json.loads(completed.stdout)['runs_checked'],1)
            report=json.loads((root/'docs/evidence/saved-effects-audit.json').read_text());self.assertEqual(len(report['runs']),1)
