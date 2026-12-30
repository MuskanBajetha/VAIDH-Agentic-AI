import tempfile,unittest
from pathlib import Path
from tools.evidence_paths import resolve_run

class EvidencePathTests(unittest.TestCase):
    def test_windows_path_resolves_after_extraction(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);run=root/'results/common/trial';run.mkdir(parents=True)
            self.assertEqual(resolve_run(root,'D:\\original\\workspace\\results\\common\\trial'),run.resolve())
    def test_original_outside_path_does_not_override_bundle(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)/'bundle';run=root/'results/common/trial';run.mkdir(parents=True)
            self.assertEqual(resolve_run(root,'/old/computer/results/common/trial'),run.resolve())
    def test_missing_or_traversal_path_fails(self):
        with tempfile.TemporaryDirectory() as temp:
            for path in ('D:/old/results/../private','D:/old/results/missing','D:/no-results-folder'):
                with self.assertRaises((ValueError,FileNotFoundError)):resolve_run(temp,path)
