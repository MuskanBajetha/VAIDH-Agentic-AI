import tempfile,unittest
from pathlib import Path
from tools.package_submission import files,scan
class PackageInputTests(unittest.TestCase):
    def test_transient_locks_secrets_and_sqlite_sidecars_are_excluded(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);folder=root/'results';folder.mkdir()
            for name in ('active.lock','.env','state.sqlite3-wal','state.sqlite3-shm','snapshot.json','state.sqlite3'):(folder/name).write_text('synthetic')
            selected={p.name for p in files(root)}
            self.assertEqual(selected,{'snapshot.json','state.sqlite3'})
    def test_openrouter_style_token_is_blocked_without_printing_value(self):
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)/'probe.txt';path.write_text('sk-or-v1-'+'x'*48)
            with self.assertRaises(ValueError):scan([path],[])
