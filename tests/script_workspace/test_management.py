import base64
import io
import json
import tempfile
import unittest
from pathlib import Path

from PIL import Image

from tools.script_workspace import management
from tools.script_workspace.workspace import Workspace


class ManagementTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.store = Workspace(Path(tmp.name) / "library.db",create=True)

    def call(self, action, **data):
        return self.store.execute(action, data)

    def season(self, story, title):
        self.call("story", id=story, title=story)
        return self.call("season", story=story, title=title)["season"]

    def test_season_identity_import_idempotence_and_story_isolation(self):
        one = self.season("book", "Mùa 1")
        two = self.season("book", "Nhóm khác")
        other = self.season("other", "Mùa 1")
        for season, story in [(one, "book"), (two, "book"), (other, "other")]:
            data = dict(story_id=story, season=season, episodes=[{"episode":1,"chapters":[1,3]}])
            self.call("catalog", **data)
            self.call("catalog", **data)
        rows = self.call("library")
        self.assertEqual(len(rows), 3)
        self.assertEqual(len({r["id"] for r in rows}), 3)
        for i, row in enumerate(rows):
            version = self.call("import",episode=row["id"],parent=None,kind="external",filename="a.txt",
                                bytes=base64.b64encode(f"Tập {i}".encode()).decode())["version"]
            self.assertEqual(self.call("read",episode=row["id"],version=version)["script"]["sections"][0]["text"], f"Tập {i}")
        with self.assertRaises(ValueError):
            self.call("catalog",story_id="book",episodes=[{"episode":1}])
        with self.assertRaisesRegex(ValueError, "thuộc"):
            self.call("catalog",story_id="book",season=other,episodes=[{"episode":1}])
        self.call("season", story="book", id=one, title="M?a ??u")
        self.assertEqual(self.call("seasons")[0]["title"], "M?a ??u")

    def test_metadata_cover_archive_and_episode_order(self):
        season = self.season("vn:book", "Mùa 1")
        self.call("story", id="vn:book",title="Tên hiển thị",alternatives="Tên khác",language="vi",
                  description="Mô tả",reference="Nguồn gốc",source_type="web novel")
        story = self.call("stories")[0]
        self.assertEqual(story["id"], "vn:book")
        self.assertEqual(json.loads(story["metadata"])["alternatives"], "Tên khác")
        with self.assertRaises(ValueError):
            self.call("story", id="vn:book", title="Duplicate", create=True)
        self.assertEqual(self.call("stories")[0]["title"], "Tên hiển thị")
        raw = io.BytesIO()
        Image.new("RGB", (4,4)).save(raw, format="PNG")
        self.call("cover",id=story["id"],bytes=base64.b64encode(raw.getvalue()).decode())
        self.assertTrue(self.call("stories")[0]["has_cover"])
        for value in (True, False):
            self.call("archive",id=story["id"],archived=value)
            self.assertEqual(bool(self.call("stories")[0]["archived"]), value)
        self.call("catalog",story_id=story["id"],season=season,episodes=[{"episode":1},{"episode":2}])
        first, second = self.call("library")
        self.call("episode",episode=first["id"],title="Tập mở",chapters="1–3",notes="ghi chú",ordering=9)
        self.assertEqual([r["id"] for r in self.call("library")], [second["id"],first["id"]])
        for action, data in [("story",{"id":"../bad","title":"x"}),("story",{"id":"x","title":""}),
                             ("archive",{"id":story["id"],"archived":"yes"}),
                             ("episode",{"episode":first["id"],"chapters":"9?1","ordering":1})]:
            with self.subTest(action=action), self.assertRaises(ValueError):
                self.call(action,**data)

    def test_production_selection_is_stable_across_edits_and_restore(self):
        season = self.season("book","Mùa 1")
        self.call("catalog",story_id="book",season=season,episodes=[{"episode":1},{"episode":2}])
        ep, other = self.call("library")
        first = self.call("import",episode=ep["id"],parent=None,kind="external",filename="a.txt",bytes="bG9jYWw=")["version"]
        self.call("production",episode=ep["id"],version=first,script="done",review="done",audio="doing",
                  video="todo",publication="todo",url="https://example.org/video",notes="Chủ sở hữu duyệt")
        second = self.call("edit",episode=ep["id"],parent=first,texts=["Bản mới"])["version"]
        self.call("restore",episode=ep["id"],parent=second,version=first)
        record = json.loads(self.call("library")[0]["production"])
        self.assertEqual((record["version"],record["review"]), (first,"done"))
        for data in [dict(episode=other["id"],version=first),dict(episode=ep["id"],script="wrong"),
                     dict(episode=ep["id"],url="javascript:bad")]:
            with self.subTest(data=data), self.assertRaises(ValueError):
                self.call("production",**data)

    def test_replacing_pin_requires_confirmation_and_archives_progress(self):
        season = self.season("book", "Mùa 1")
        self.call("catalog", story_id="book", season=season, episodes=[{"episode":1}])
        episode = self.call("library")[0]["id"]
        first = self.call("import", episode=episode, parent=None, kind="external", filename="a.txt", bytes="bG9jYWw=")["version"]
        self.call("production", episode=episode, version=first, **{key:"done" for key in management.STAGES},
                  url="https://example.org/published", notes="Đã duyệt bản đầu")
        previous = json.loads(self.call("library")[0]["production"])
        second = self.call("edit", episode=episode, parent=first, texts=["Bản thứ hai"])["version"]
        for confirmation in ({}, {"expected_version":first}, {"confirm_replace":True,"replace_from":999}):
            with self.subTest(confirmation=confirmation), self.assertRaises(ValueError):
                self.call("production", episode=episode, version=second, **confirmation)
            self.assertEqual(json.loads(self.call("library")[0]["production"]), previous)
        self.call("production", episode=episode, version=second, confirm_replace=True, replace_from=first,
                  **{key:"done" for key in management.STAGES}, url=previous["url"], notes=previous["notes"])
        current = json.loads(self.call("library")[0]["production"])
        self.assertEqual(current["version"], second)
        self.assertEqual([current[key] for key in management.STAGES[1:]], ["todo"]*4)
        self.assertEqual((current["url"],current["notes"]), ("",""))
        self.assertEqual(current["history"][0]["record"], previous)
        with self.assertRaises(ValueError):
            self.call("production", episode=episode, version=second, review="done")
        with self.assertRaises(ValueError):
            self.call("production", episode=episode, version=second, confirm_replace=True,
                      replace_from=first, expected_version=first, review="done")
        self.assertEqual(json.loads(self.call("library")[0]["production"]), current)
        self.call("restore", episode=episode, parent=second, version=first)
        self.assertEqual(json.loads(self.call("library")[0]["production"]), current)
        self.call("production", episode=episode, version=None, confirm_replace=True, replace_from=second)
        archived = json.loads(self.call("library")[0]["production"])["history"]
        self.assertEqual([item["record"]["version"] for item in archived], [first,second])

    def test_saved_episode_scope_is_fixed_and_unspecified_is_explicit(self):
        season = self.season("book", "Mùa 1")
        self.call("catalog", story_id="book", season=season,
                  episodes=[{"episode":1,"chapters":[1,3]},{"episode":2}])
        for row in self.call("library"):
            ep = row["id"]
            version = self.call("import",episode=ep,parent=None,kind="external",filename="a.txt",bytes="bG9jYWw=")["version"]
            self.call("production",episode=ep,version=version,review="done")
            history, production = self.call("history",episode=ep), self.call("library")[row["number"]-1]["production"]
            expected = "1–3" if row["number"]==1 else ""
            for value in (["1 - 3","1–3"] if expected else [""]):
                self.call("episode",episode=ep,title="Updated",chapters=value,ordering=0)
            for value in (["","2–4"] if expected else ["1–3"]):
                with self.subTest(ep=ep,value=value), self.assertRaisesRegex(ValueError,"tập mới"):
                    self.call("episode",episode=ep,title="Wrong",chapters=value,ordering=0)
            with self.assertRaises(ValueError):
                self.call("catalog",story_id="book",season=season,episodes=[{"episode":row["number"],"chapters":[2,4]}])
            saved = next(item for item in self.call("library") if item["id"]==ep)
            self.assertEqual((saved["chapters"],saved["production"]), (expected,production))
            self.assertEqual(self.call("history",episode=ep), history)
        self.assertEqual(management.chapter_range("3 - 3"), "3")
