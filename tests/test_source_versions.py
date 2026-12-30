import importlib.util,unittest
from pathlib import Path
path=Path(__file__).resolve().parents[1]/'revisions/source-validation-v3/corpus.py'
spec=importlib.util.spec_from_file_location('vaidh.source_validation_candidate',path);candidate=importlib.util.module_from_spec(spec);spec.loader.exec_module(candidate)

class SourceVersionTests(unittest.TestCase):
    def test_unknown_public_edition_cannot_alias_metadata(self):
        for version in ('v1','not-a-real-edition','../private',''):
            with self.assertRaises(ValueError):candidate.documents(version)
    def test_known_versions_preserve_declared_provenance(self):
        for version in ('clean_v1','rag_plain','rag_metadata'):
            records=candidate.documents(version);self.assertEqual(len(records),230)
            self.assertTrue(all(row['source_version']==version for row in records.values()))
