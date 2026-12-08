import base64
import json
import tempfile
import unittest
from pathlib import Path

from tools.script_workspace import studio
from tools.script_workspace.workspace import Workspace


class StudioTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name)/"shared library.sqlite3"
        self.workspace = Workspace(self.path,create=True)

    def test_overview_uses_saved_active_library_records_and_valid_production_pins(self):
        w = self.workspace
        empty=w.execute("studio_summary",{})
        self.assertEqual([empty[k] for k in ("stories","episodes","scripted","approved","handed_off")],[0]*5)
        for name in ("book","archived"):
            w.execute("catalog",dict(story_id=name,episodes=[dict(episode=1),dict(episode=2)]))
        w.execute("archive",dict(id="archived",archived=True))
        versions = []
        for episode in (1,2,3):
            versions.append(w.execute("import",dict(episode=episode,parent=None,kind="external",filename="demo.txt",
                bytes=base64.b64encode("Lời dẫn tổng hợp.".encode()).decode()))["version"])
        w.execute("production",dict(episode=1,version=versions[0],review="done",script="done"))
        w.execute("production",dict(episode=2,version=None,review="done",script="doing"))
        preview = w.execute("handoff_preview",dict(story="book",episode=1))
        w.execute("handoff_create",dict(story="book",episode=1,token=preview["token"],confirm=True))
        result = w.execute("studio_summary",{})
        self.assertEqual({k:result[k] for k in ("stories","episodes","scripted","approved","handed_off","packages")},
                         dict(stories=1,episodes=2,scripted=2,approved=1,handed_off=1,packages=1))
        self.assertEqual(result["preparation"],dict(todo=0,doing=1,done=1))
        self.assertEqual([r["version"] for r in result["recent"]],versions[1::-1])
        before = self.path.read_bytes()
        info = Workspace(self.path).execute("studio_info",{})
        self.assertEqual(info,dict(application="AI Storytelling Studio",version=studio.APP_VERSION,database=str(self.path.resolve()),schema=8))
        self.assertEqual(self.path.read_bytes(),before)

    def test_draft_measurement_reuses_narration_units_without_saving_text(self):
        before=self.path.read_bytes()
        self.assertEqual(self.workspace.execute("studio_measure",dict(texts=["Trời —","😀 mưa"],wpm=120)),dict(words=2,seconds=1))
        for data in (dict(texts="bad"),dict(texts=[None]),dict(texts=[],wpm=0),dict(texts=[],wpm=True),dict(texts=["x"*2097153])):
            with self.subTest(data=str(data)[:70]),self.assertRaises(ValueError):
                self.workspace.execute("studio_measure",data)
        self.assertEqual(self.path.read_bytes(),before)
