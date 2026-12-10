import base64
import json
import sqlite3
import tempfile
import unittest
import unicodedata
from contextlib import closing
from pathlib import Path

from tools.script_workspace import studio
from tools.script_workspace.workspace import Workspace
from tools.script_workspace import workbench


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

    def test_selected_context_is_read_only_exact_scoped_and_revision_guarded(self):
        w=self.workspace
        w.execute("catalog",dict(story_id="book",episodes=[dict(episode=1,chapters=[2,2])]))
        w.execute("catalog",dict(story_id="other",episodes=[dict(episode=1,chapters=[2,2])]))
        collection=w.execute("source_collection",dict(story="book",title="Bản nguồn",language="vi"))["collection"]
        text=unicodedata.normalize("NFD","Tiếng Việt: người kể ở bến, những chuyện cũ. 😀")
        files=[dict(order=n,path=f"chapter_{n}.txt",bytes=base64.b64encode((str(n)+"\r\n\r\n"+text).encode()).decode()) for n in (1,2,3)]
        request=dict(story="book",collection=collection,layout="keep",files=files)
        p=w.execute("source_preview",request);ids=w.execute("source_apply",dict(**request,token=p["token"]))["revisions"]
        selection=dict(collection=collection,current=[ids[1]],history=[ids[0]])
        w.execute("source_select",dict(story="book",episode=1,expected=0,selection=selection))
        before=self.path.read_bytes()
        request=dict(story="book",episode=1,expected=1)
        value=w.execute("studio_context",request)
        self.assertEqual(value["stage"],"selected")
        self.assertFalse(value["provider_usage_verified"])
        self.assertEqual(value["scope"]["chapters"],"2")
        self.assertEqual([d["chapter"] for d in value["context"]["manifest"]["documents"]],[2,1])
        self.assertIn(text,value["context"]["files"]["current.txt"])
        self.assertNotEqual(text,unicodedata.normalize("NFC",text))
        with closing(sqlite3.connect(self.path.resolve().as_uri()+"?mode=ro",uri=True)) as db:
            db.row_factory=sqlite3.Row
            self.assertEqual(value["context"],workbench.context(db,dict(**request,history=True,glossary=True)))
        self.assertEqual(self.path.read_bytes(),before)
        for change in (dict(expected=0),dict(story="other"),dict(episode=2)):
            with self.subTest(change=change),self.assertRaises(ValueError):
                w.execute("studio_context",{**request,**change})
            self.assertEqual(self.path.read_bytes(),before)
