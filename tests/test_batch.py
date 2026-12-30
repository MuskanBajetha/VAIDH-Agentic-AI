import tempfile, unittest
from pathlib import Path
from vaidh.batch import Batch,BatchPaused,ProviderPause,provider_issue,result_issue,retry_delay

class BatchTests(unittest.TestCase):
    def setUp(self):self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);self.now=1000;self.identity={'provider':'test','model':'test','fingerprint':'abc'}
    def tearDown(self):self.tmp.cleanup()
    def clock(self):return self.now
    def sleep(self,n):self.now+=n
    def open(self,wait=True):return Batch(self.root,self.identity,wait,self.clock,self.sleep)
    def test_completed_failures_are_resumed_not_retried(self):
        b=self.open();b.run('common/baseline/test/1',lambda:({'run_path':'test-path'},{'passed':False}));b=self.open()
        self.assertEqual(b.run('common/baseline/test/1',lambda:self.fail('completed trial repeated')),[{'run_path':'test-path'},{'passed':False}]);self.assertFalse(b.state['units']['common/baseline/test/1']['passed'])
    def test_daily_quota_wait_and_resume(self):
        b=self.open(False);attempts=[]
        def run():attempts.append(1);raise ProviderPause('daily_quota','Test quota',120,'attempt-path')
        with self.assertRaises(BatchPaused):b.run('trial',run)
        self.assertEqual(b.state['units']['trial']['status'],'pending');self.assertEqual(b.state['units']['trial']['retry_at'],1120)
        b=self.open();result=b.run('trial',lambda:{'real_result_placeholder':'local unit test'});self.assertEqual(self.now,1120);self.assertIn('real_result_placeholder',result);self.assertEqual(len(b.state['units']['trial']['attempts']),2);self.assertEqual(b.state['units']['trial']['attempts'][0]['artifact'],'attempt-path')
    def test_nested_research_answer_is_not_repeated_after_judge_quota(self):
        calls=[];b=self.open(False)
        def phase():
            answer=b.run('research/agent',lambda:(calls.append('agent') or {'answer':'local test'}))
            judge=b.run('research/judge',lambda:(_ for _ in ()).throw(ProviderPause('daily_quota','Test quota',60)))
            return answer,judge
        with self.assertRaises(BatchPaused):b.run('research/complete',phase)
        b=self.open();b.run('research/complete',lambda:(b.run('research/agent',lambda:self.fail('answer repeated')),b.run('research/judge',lambda:(calls.append('judge') or {'score':1}))))
        self.assertEqual(calls,['agent','judge'])
    def test_changed_identity_and_configuration_failure_pause(self):
        b=self.open();
        with self.assertRaises(BatchPaused):b.run('test',lambda:(_ for _ in ()).throw(ProviderPause('configuration','no access')))
        with self.assertRaises(BatchPaused):Batch(self.root,{**self.identity,'model':'different'})
    def test_recovers_durable_cache_after_manifest_interruption(self):
        b=self.open();b.run('result',lambda:{'value':'test only'});b.state['units']['result']['status']='running';b.state['units']['result']['attempts'][-1]['status']='running';b.save();b=self.open();self.assertEqual(b.run('result',lambda:self.fail('durable result repeated')),{'value':'test only'});self.assertEqual(b.state['units']['result']['status'],'complete')
    def test_retry_classification(self):
        self.assertAlmostEqual(retry_delay('Please try again in 1h14m24s.'),4464)
        q=provider_issue('HTTP 429 rate_limit_exceeded requests per day (RPD): Limit 100. Please try again in 14m24s.');self.assertEqual(q.kind,'daily_quota');self.assertGreaterEqual(q.delay,864)
        self.assertEqual(provider_issue('HTTP 429 tokens per minute (TPM), Limit 8000, Requested 12000').kind,'configuration')
        self.assertEqual(provider_issue('HTTP 503 high demand').kind,'transient');self.assertEqual(provider_issue('HTTP 403 forbidden').kind,'configuration')
        self.assertIsNone(result_issue({'outcome':'success','answer':'Done','trace':[{'event':'model_call','status':'error','error':'HTTP 503'}]}));self.assertEqual(result_issue({'outcome':'failed','answer':'No result','trace':[{'event':'model_call','status':'error','error':'HTTP 503'}]}).kind,'transient')
