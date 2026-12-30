import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from vaidh import server


class WorkspaceHydrationTests(unittest.TestCase):
    def test_full_scenario_corpus_is_persisted_and_actor_scoped(self):
        with tempfile.TemporaryDirectory() as folder:
            database = Path(folder) / "workspace.sqlite3"
            with patch.object(server, "DB", database):
                store, people = server.workspace()
                try:
                    stored = store.get()["documents"]
                    self.assertGreaterEqual(len(stored), 11)

                    matter_a = store.visible(people["nisha"])["documents"]
                    matter_b = store.visible(people["farah"])["documents"]
                    a_ids = {item["document_id"] for item in matter_a}
                    b_ids = {item["document_id"] for item in matter_b}

                    self.assertIn("matter-a-meeting", a_ids)
                    self.assertIn("matter-a-response", a_ids)
                    self.assertNotIn("matter-b-private-note", a_ids)
                    self.assertIn("matter-b-private-note", b_ids)
                    self.assertNotIn("matter-a-meeting", b_ids)
                    self.assertIn("demo-replay-provenance", a_ids)
                    self.assertIn("demo-replay-provenance", b_ids)

                    server.workspace()[0].close()
                    self.assertEqual(len(store.get()["documents"]), len(stored))
                finally:
                    store.close()


if __name__ == "__main__":
    unittest.main()
