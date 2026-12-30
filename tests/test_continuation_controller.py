import unittest
from tools.continue_project import next_stage

class ContinuationControllerTests(unittest.TestCase):
    def test_never_runs_with_unchanged_or_blank_key(self):
        for key in ('initial',''):
            self.assertEqual(next_stage('initial',('groq','openai/gpt-oss-120b',key),'paused',False,'compatible_encoder_verified'),'wait_for_selected_key_update')
    def test_original_running_blocks_candidate(self):
        self.assertEqual(next_stage('initial',('groq','openai/gpt-oss-120b','updated'),'running',False,'compatible_encoder_verified'),'wait_for_original_checkpoint')
    def test_requires_smoke_before_full_batch(self):
        current=('groq','openai/gpt-oss-120b','updated')
        self.assertEqual(next_stage('initial',current,'paused',False,'compatible_encoder_verified'),'candidate_smoke')
        self.assertEqual(next_stage('initial',current,'paused',True,'not_finished'),'wait_for_encoder_validation')
        self.assertEqual(next_stage('initial',current,'paused',True,'compatible_encoder_verified'),'candidate_full_batch')
    def test_provider_model_change_stops(self):
        self.assertEqual(next_stage('initial',('google','other','updated'),'paused',False,'not_finished'),'stop_configuration_changed')
