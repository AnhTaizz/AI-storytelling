"""SQLite persistence & opt-in Studio HTTP API tests for P1-02 Pilot integration."""

from __future__ import annotations

import json
import tempfile
import threading
import unittest
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from tools.script_workspace.pilot_store import PilotStore
from tools.script_workspace.server import server
from tools.script_workspace.workspace import Workspace


def _post_json(url: str, payload: dict) -> tuple[int, dict]:
    data = json.dumps(payload).encode("utf-8")
    req = Request(url, data=data, headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urlopen(req, timeout=5) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except HTTPError as err:
        body = err.read().decode("utf-8", errors="replace")
        try:
            return err.code, json.loads(body)
        except json.JSONDecodeError:
            return err.code, {"raw": body}


def _get_json(url: str) -> tuple[int, dict]:
    try:
        with urlopen(url, timeout=5) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except HTTPError as err:
        return err.code, {}


class TestPilotStoreAndServer(unittest.TestCase):
    def test_sqlite_persistence_across_store_reopen(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            studio_db = Path(td) / "pilot_library.sqlite3"
            store1 = PilotStore(studio_db)
            created = store1.create_session({"story_id": "s1", "story_title": "Story One", "mode": "MOCK"})
            sid = created["session_id"]
            store1.edit_beat(
                sid, 0, "Nội dung B1 đã lưu bền vững.",
                expected_revision=1,
                resolved_finding_ids=["F_SEEDED_01"],
                resolution_note="Resolved seeded finding",
            )
            store1.submit_review(sid, [8, 9, 8.5, 9, 9, 8, 7.5], decision="APPROVE")

            # Reopen fresh PilotStore instance on same DB
            store2 = PilotStore(studio_db)
            loaded = store2.get_session(sid)
            self.assertEqual(loaded["revision"], 2)
            self.assertEqual(loaded["sections"][0]["text"], "Nội dung B1 đã lưu bền vững.")
            self.assertEqual(loaded["owner_review"]["weighted_total"], 8.50)
            self.assertEqual(loaded["unresolved_findings"], [])

    def test_server_pilot_off_returns_404_and_pilot_on_serves_api(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            db_path = Path(td) / "studio.sqlite3"
            ws = Workspace(db_path, create=True)

            # 1. Pilot OFF (default)
            httpd_off = server(ws, 0, pilot_enabled=False)
            t_off = threading.Thread(target=httpd_off.serve_forever, daemon=True)
            t_off.start()
            try:
                base_off = f"http://127.0.0.1:{httpd_off.server_port}"
                st_info, info = _get_json(base_off + "/api/studio_info")
                self.assertEqual(st_info, 200)
                self.assertFalse(info["pilot_enabled"])
                st_api, _ = _post_json(base_off + "/api/pilot_list", {})
                self.assertEqual(st_api, 404)
            finally:
                httpd_off.shutdown()
                httpd_off.server_close()

            # 2. Pilot ON (--pilot)
            httpd_on = server(ws, 0, pilot_enabled=True)
            t_on = threading.Thread(target=httpd_on.serve_forever, daemon=True)
            t_on.start()
            try:
                base_on = f"http://127.0.0.1:{httpd_on.server_port}"
                st_info, info = _get_json(base_on + "/api/studio_info")
                self.assertEqual(st_info, 200)
                self.assertTrue(info["pilot_enabled"])

                st_cr, sess = _post_json(base_on + "/api/pilot_create", {"story_id": "api_story", "mode": "MOCK"})
                self.assertEqual(st_cr, 200)
                sid = sess["session_id"]

                st_exp, exp = _post_json(base_on + "/api/pilot_export", {"session_id": sid, "approved_export": False})
                self.assertEqual(st_exp, 200)
                self.assertEqual(exp["review_tag"], "DRAFT")
                self.assertTrue(Path(exp["txt_path"]).is_file())

                # Cover list, get, diff, edit, review, REPLAY, /pilot.js, and /pilot_download
                st_ls, ls = _post_json(base_on + "/api/pilot_list", {})
                self.assertEqual(st_ls, 200)
                self.assertEqual(len(ls["sessions"]), 1)

                st_get, got = _post_json(base_on + "/api/pilot_get", {"session_id": sid})
                self.assertEqual(st_get, 200)
                self.assertEqual(got["session_id"], sid)

                st_df, df = _post_json(base_on + "/api/pilot_diff", {"session_id": sid, "beat_index": 0, "new_text": "Sửa thử."})
                self.assertEqual(st_df, 200)
                self.assertIn("beat_id", df)

                st_ed, ed = _post_json(
                    base_on + "/api/pilot_edit",
                    {"session_id": sid, "beat_index": 0, "new_text": "Sửa qua API.", "expected_revision": 1},
                )
                self.assertEqual(st_ed, 200)
                self.assertEqual(ed["revision"], 2)

                st_rv, rv = _post_json(
                    base_on + "/api/pilot_review",
                    {"session_id": sid, "scores": [8, 9, 8.5, 9, 9, 8, 7.5], "decision": "UNDECIDED"},
                )
                self.assertEqual(st_rv, 200)
                self.assertEqual(rv["owner_review"]["weighted_total"], 8.50)

                st_rep, rep = _post_json(
                    base_on + "/api/pilot_create",
                    {"story_id": "rep_story", "mode": "REPLAY", "replay_text": "Đoạn 1.\n\nĐoạn 2.", "full_vi_reference_units": 100},
                )
                self.assertEqual(st_rep, 200)
                self.assertEqual(rep["mode"], "REPLAY")

                with urlopen(base_on + "/pilot.js", timeout=5) as r_js:
                    self.assertIn("PILOT OFFLINE", r_js.read().decode("utf-8"))
                with urlopen(base_on + f"/pilot_download?export_id={exp['export_id']}&kind=txt", timeout=5) as r_dl:
                    self.assertTrue(len(r_dl.read()) > 0)
            finally:
                httpd_on.shutdown()
                httpd_on.server_close()


if __name__ == "__main__":
    unittest.main()
