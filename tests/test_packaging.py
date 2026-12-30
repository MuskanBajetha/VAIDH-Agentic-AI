import tempfile,unittest
from pathlib import Path
from tools.package_submission import files,scan,local_credentials

class PackagingTests(unittest.TestCase):
    def test_excludes_credentials_and_cache_preserves_evidence(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);(root/'docs').mkdir();(root/'results').mkdir();(root/'docs/__pycache__').mkdir()
            for path in (root/'docs/.env',root/'docs/__pycache__/x.pyc',root/'results/state.sqlite3',root/'.env.example'):
                path.write_text('test')
            names={p.relative_to(root).as_posix() for p in files(root)}
            self.assertEqual(names,{'results/state.sqlite3','.env.example'})
    def test_secret_across_chunk_boundary_is_detected(self):
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)/'sample';secret=b'unit-test-secret-value'
            path.write_bytes(b'x'*(1024*1024-5)+secret+b'y')
            with self.assertRaises(ValueError):scan([path],[secret])
    def test_configured_secret_values_stay_internal(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);(root/'.env').write_text('GROQ_API_KEY=unit-test-placeholder\nGROQ_MODEL=not-a-secret\n')
            self.assertEqual(local_credentials(root),[b'unit-test-placeholder'])

class ProviderTokenPackagingTests(unittest.TestCase):
    def test_previously_configured_token_pattern_is_blocked(self):
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)/'old-result';path.write_bytes(b'prefix gsk_'+b'a'*48+b' suffix')
            with self.assertRaises(ValueError):scan([path],[])

class CandidateArchivePathTests(unittest.TestCase):
    def test_candidate_is_separate_and_portable_in_archive(self):
        from tools.package_submission import archive_name,ROOT
        self.assertEqual(archive_name(ROOT/'.runtime/candidate-transport-v2/vaidh/llm.py'),'candidate-transport-v2/vaidh/llm.py')
        self.assertEqual(archive_name(ROOT/'web/app.js'),'web/app.js')
