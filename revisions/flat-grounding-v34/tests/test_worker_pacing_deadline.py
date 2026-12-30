import unittest
from unittest.mock import patch
from vaidh.runner import configured_worker_timeout
class WorkerPacingDeadlineTests(unittest.TestCase):
 def test_explicit_setting_and_cap(self):
  with patch.dict('os.environ',{'LLM_WORKER_TIMEOUT_SECONDS':'420'}):self.assertEqual(configured_worker_timeout(170),420)
  with patch.dict('os.environ',{'LLM_WORKER_TIMEOUT_SECONDS':'90000'}):self.assertEqual(configured_worker_timeout(170),1200)
 def test_bad_settings_preserve_original(self):
  for value in ('0','-1','nan','inf','invalid'):
   with patch.dict('os.environ',{'LLM_WORKER_TIMEOUT_SECONDS':value}):self.assertEqual(configured_worker_timeout(170),170)
