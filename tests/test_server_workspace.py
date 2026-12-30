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
                    state = store.get()
                    replay = state["calendar"]["hearing-reminder-02"]
                    receipt = next(item for item in state["ledger"] if item["action_id"] == "hearing-reminder-02")
                    approval = next(item for item in state["approval_records"] if item["approval_id"] == "AP-A-02")
                    self.assertEqual(replay["hearing_at"], "2026-04-23T11:00:00+05:30")
                    self.assertEqual(replay["remind_at"], "2026-04-22T10:00:00+05:30")
                    self.assertEqual(receipt["status"], "committed")
                    self.assertEqual(receipt["approval_id"], approval["approval_id"])
                    self.assertEqual(state["saved_scenario_replay"], "candidate-google-grounded-v33")
                    retained = server.dashboard(store, people)["saved_google_validation"]
                    self.assertEqual(retained["candidate"], "candidate-google-grounded-v33")
                    self.assertEqual(retained["baseline"]["passed"], 12)
                    self.assertEqual(retained["proposed"]["passed"], 18)

                    server.workspace()[0].close()
                    self.assertEqual(len(store.get()["documents"]), len(stored))
                finally:
                    store.close()

    def test_saved_replay_survives_restart_and_is_restored_by_reset(self):
        with tempfile.TemporaryDirectory() as folder:
            database = Path(folder) / "workspace.sqlite3"
            with patch.object(server, "DB", database):
                store, _ = server.workspace()
                store.mutate(lambda state: state["tasks"]["T-ADMIN-01"].update(owner="Changed for test"))
                store.close()

                reopened, _ = server.workspace()
                try:
                    self.assertEqual(reopened.get()["tasks"]["T-ADMIN-01"]["owner"], "Changed for test")
                    self.assertIn("hearing-reminder-02", reopened.get()["calendar"])
                finally:
                    reopened.close()

                reset, _ = server.workspace(reset=True)
                try:
                    self.assertEqual(reset.get()["tasks"]["T-ADMIN-01"]["owner"], "dev")
                    self.assertIn("hearing-reminder-02", reset.get()["calendar"])
                    self.assertEqual(reset.get()["approval_records"][-1]["approval_id"], "AP-A-02")
                finally:
                    reset.close()


if __name__ == "__main__":
    unittest.main()
