"""Offline tests of quota scheduling, not provider or benchmark success."""
import tempfile
import unittest
from pathlib import Path
from tools.resume_evaluation import resume_plan, retry_seconds

class ResumeGuardTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        self.attempt={'started_at':990,'finished_at':1000,'status':'infrastructure_blocked','kind':'daily_quota','detail':'HTTP 429 requests per day (RPD): Limit 100, Used 100. Please try again in 14m24s.','artifact':str(self.root/'trial')}
        self.manifest={'status':'paused','units':{'trial':{'status':'pending','attempts':[self.attempt]}}}
    def test_accumulates_full_unit_budget_not_single_slot(self):
        plan=resume_plan(self.root,self.manifest,1000)
        self.assertEqual(plan['action'],'wait')
        self.assertEqual(plan['reserve_requests'],20)
        self.assertEqual(plan['wait_seconds'],20*864+120)
        self.assertEqual(resume_plan(self.root,self.manifest,1000+20*864+120)['action'],'resume')
    def test_running_or_completed_batch_never_resumes(self):
        for status in ('running','complete'):
            self.manifest['status']=status
            self.assertIn(resume_plan(self.root,self.manifest,999999)['action'],('stop','complete'))
    def test_nonquota_and_newer_interruption_stop(self):
        self.attempt['kind']='configuration'
        self.assertEqual(resume_plan(self.root,self.manifest,1000)['action'],'stop')
        self.attempt['kind']='daily_quota'
        self.manifest['units']['trial']['attempts'].append({'started_at':1100,'status':'interrupted'})
        self.assertEqual(resume_plan(self.root,self.manifest,1200)['action'],'stop')
    def test_complete_units_do_not_control_schedule(self):
        self.manifest['units']['done']={'status':'complete','attempts':[dict(self.attempt,finished_at=2000,kind='configuration')]}
        self.assertEqual(resume_plan(self.root,self.manifest,1000)['action'],'wait')
    def test_unknown_daily_token_reset_uses_full_day(self):
        self.attempt['detail']='HTTP 429 tokens per day (TPD): Limit 200000'
        self.assertEqual(resume_plan(self.root,self.manifest,1000)['wait_seconds'],86520)
    def test_large_budget_uses_actual_config(self):
        folder=self.root/'trial';folder.mkdir();(folder/'config.json').write_text('{"max_calls": 30}')
        self.assertEqual(resume_plan(self.root,self.manifest,1000)['reserve_requests'],30)
    def test_unfulfillable_budget_stops(self):
        self.attempt['detail']='requests per day (RPD): Limit 10'
        self.assertEqual(resume_plan(self.root,self.manifest,1000)['action'],'stop')
    def test_retry_parser(self):
        self.assertEqual(retry_seconds('Please try again in 1h14m24s.'),4464)

if __name__=='__main__': unittest.main()
