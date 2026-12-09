import base64
import json
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from tools.script_workspace.workspace import Workspace, validate


class WorkspaceTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "library.sqlite3"
        self.store = Workspace(self.path,create=True)
        self.store.execute("catalog", {"story_id": "vn:demo", "episodes": [{"episode": 3, "chapters": [4, 6]}]})
        self.ep = self.store.execute("library", {})[0]["id"]

    def call(self, action, **data):
        return self.store.execute(action, {"episode": self.ep, **data})

    def upload(self, content, name="Lời kể.txt", parent=None, kind="external"):
        return self.call("import", parent=parent, filename=name, kind=kind,
                         bytes=base64.b64encode(content).decode())["version"]

    def test_unicode_lineage_and_restore_after_reopening(self):
        raw = "\ufeffTrời mưa. —\r\n\r\nĐèn sáng.".encode()
        first = self.upload(raw)
        initial = self.call("read", version=first)
        self.assertEqual((initial["words"], initial["wpm"], initial["seconds"]), (4, 220, 1))
        second = self.call("edit", parent=first, texts=["Chiều xuống.", "Đèn sáng."])["version"]
        with self.assertRaisesRegex(ValueError, "tải lại"):
            self.call("edit", parent=first, texts=["Sai", "Sai"])
        restored = self.call("restore", version=first, parent=second)["version"]
        self.store = Workspace(self.path)
        self.assertEqual(self.call("read", version=restored), initial)
        self.assertEqual(self.call("read", version=second)["script"]["sections"][0]["text"], "Chiều xuống.")
        history = self.call("history")
        self.assertEqual([(r["kind"], r["parent"], r["restored"]) for r in history],
                         [("restore", second, first), ("manual", first, None), ("external", None, None)])
        with closing(sqlite3.connect(self.path)) as db:
            self.assertEqual(db.execute("SELECT original FROM versions WHERE id=?", (first,)).fetchone()[0], raw)

    def test_pipeline_json_and_optional_metadata_survive_edit(self):
        script = {"title_idea": "Bến cũ", "pronouns": {"Hà":"cô"}, "sections":[{"beat_id":"B8","text":"Mây về."}]}
        first = self.upload(json.dumps(script).encode(), "script_v1.json", kind="generated")
        self.assertEqual(self.call("read", version=first)["script"], script)
        second = self.call("edit", parent=first, texts=["Gió về."])["version"]
        script["sections"][0]["text"] = "Gió về."
        self.assertEqual(self.call("read", version=second)["script"], script)
        self.assertEqual(self.call("history")[1]["kind"], "generated")

    def test_existing_unrelated_database_is_preserved(self):
        other = self.path.with_name("other.db")
        with closing(sqlite3.connect(other)) as db:
            db.execute("CREATE TABLE notes(text)")
        original = other.read_bytes()
        with self.assertRaises(sqlite3.DatabaseError):
            Workspace(other)
        self.assertEqual(other.read_bytes(), original)

    def test_invalid_import_is_atomic(self):
        for raw, name in [(b"\xff","a.txt"), (b"hello","../a.txt"), (b"x","a.bin"), (b"","a.txt"),
                          (b"{","a.json"), (b"{}","a.json"), (b"x\0y","a.txt")]:
            with self.subTest(name=name, raw=raw), self.assertRaises(ValueError):
                self.upload(raw, name)
        for sections in [[{"beat_id":"B1","text":" " }], [{"beat_id":"B1","text":"ok"}]*2]:
            with self.subTest(sections=sections), self.assertRaises(ValueError):
                validate({"title_idea":"A","sections":sections})
        self.assertEqual(self.call("history"), [])

    def test_interrupted_transaction_and_catalog_conflict(self):
        first = self.upload(b"First")
        db = sqlite3.connect(self.path)
        db.execute("INSERT INTO versions(episode,parent,kind,script) VALUES(?,?,?,?)", (self.ep,first,"manual","{}"))
        db.close()  # Process closes before COMMIT.
        self.assertEqual([r["id"] for r in self.call("history")], [first])
        with self.assertRaises(ValueError):
            self.store.execute("catalog", {"story_id":"vn:demo","episodes":[{"episode":9},{"episode":3,"chapters":[9,10]}]})
        self.assertEqual(len(self.call("library")), 1)
        self.store.execute("catalog", {"story_id":"vn:demo","episodes":[{"episode":4}]})
        other = self.call("library")[1]["id"]
        with self.assertRaises(ValueError):
            self.store.execute("restore", {"episode":other,"parent":None,"version":first})
