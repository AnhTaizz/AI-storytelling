import base64
import copy
import hashlib
import io
import json
import sqlite3
import tempfile
import unittest
import zipfile
from pathlib import Path
from contextlib import closing
from unittest.mock import patch

from tools.script_workspace import batch
from tools.script_workspace.workspace import Workspace, write_version


def encoded(text):
    return base64.b64encode(text.encode() if isinstance(text,str) else text).decode()


class BatchTests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path=Path(temp.name)/"batch.sqlite3"
        self.w=Workspace(self.path,create=True)
        self.target=self.bootstrap("book")
        self.other=self.bootstrap("other")
        self.plan=[dict(number=1,chapters="1–2",title="Đầu 😀"),dict(number=2,chapters="3",title="Sau")]
        self.apply("plan",dict(**self.scope(),episodes=self.plan))
        self.rows=self.w.execute("library",{})[:2]

    def scope(self):
        return dict(story=self.target["story"],season=self.target["season"])

    def apply(self,kind,request):
        preview=self.w.execute("batch_"+kind+"_preview",request)
        return self.w.execute("batch_"+kind+"_apply",dict(**request,token=preview["token"],confirm=True))

    def bootstrap(self,name):
        return self.apply("bootstrap",dict(id=name,title="Truyện "+name,season_title="Mùa 1",
            collection_title="Nguồn",language="ja",reference="local synthetic"))

    def counts(self):
        with closing(sqlite3.connect(self.path)) as db:
            return [db.execute("SELECT count(*) FROM "+t).fetchone()[0] for t in
                ("stories","seasons","episodes","versions","source_revisions","handoffs")]

    def script_request(self):
        return dict(**self.scope(),files=[dict(episode=row["id"],kind="external",sequential=True,filename=f"Đêm-{i}.txt",
                    bytes=encoded(f"Lời dẫn {i} 😀.\r\n\r\nĐoạn khác.")) for i,row in enumerate(self.rows)])

    def source_request(self,orders):
        return dict(story="book",collection=self.target["collection"],layout="keep",files=[
            dict(order=n,path=f"chapter_{n:03}.txt",bytes=encoded(f"第{n}章\r\n\r\nLời dẫn chương {n} 😀.\r\n")) for n in orders])

    def test_bootstrap_scope_preview_and_atomic_failure(self):
        before=self.counts()
        for changes in [dict(id="book"),dict(id="../unsafe"),dict(title=""),dict(language="")]:
            request=dict(id="new",title="N",season_title="S",collection_title="C",language="ja")|changes
            with self.subTest(changes=changes),self.assertRaises(ValueError): self.w.execute("batch_bootstrap_preview",request)
        request=dict(id="new",title="N",season_title="S",collection_title="C",language="ja")
        p=self.w.execute("batch_bootstrap_preview",request)
        for extra in [dict(confirm=False),dict(title="changed")]:
            with self.subTest(extra=extra),self.assertRaises(ValueError):
                self.w.execute("batch_bootstrap_apply",dict(**request,token=p["token"],confirm=True)|extra)
        with patch.object(batch.sources,"execute",side_effect=RuntimeError("interrupted")):
            with self.assertRaises(RuntimeError): self.w.execute("batch_bootstrap_apply",dict(**request,token=p["token"],confirm=True))
        self.assertEqual(self.counts(),before)
        with self.assertRaises(ValueError): self.w.execute("batch_unknown",{})

    def test_327_chapters_resume_after_lost_response_and_duplicate_identity(self):
        original={}
        for first in range(1,328,25):
            req=self.source_request(range(first,min(328,first+25)))
            preview=self.w.execute("batch_source_preview",req)
            self.assertTrue(all(r["status"]=="new" for r in preview["documents"]))
            result=self.w.execute("batch_source_apply",dict(**req,token=preview["token"]))
            original.update(zip((r["order"] for r in req["files"]),result["revisions"]))
            # Simulate losing the response/reopening after each committed batch.
            self.w=Workspace(self.path)
            repeated=self.w.execute("batch_source_preview",req)
            self.assertTrue(all(r["status"]=="identical" for r in repeated["documents"]))
            self.assertEqual(self.w.execute("batch_source_apply",dict(**req,token=repeated["token"])),result)
        self.assertEqual(self.counts()[4],327)
        copied=self.source_request([328]);copied["files"][0]["bytes"]=self.source_request([1])["files"][0]["bytes"]
        duplicate=self.w.execute("batch_source_preview",copied)["documents"][0]
        self.assertEqual(duplicate["status"],"new")
        self.assertEqual(duplicate["duplicate_chapters"],[1])
        identical=self.source_request([329,330]);identical["files"][1]["bytes"]=identical["files"][0]["bytes"]
        self.assertEqual([r["duplicate_chapters"] for r in self.w.execute("batch_source_preview",identical)["documents"]],[[330],[329]])
        for n in (1,163,327):
            raw=self.w.execute("source_original",dict(story="book",collection=self.target["collection"],revision=original[n]))
            self.assertEqual(base64.b64decode(raw["bytes"]),base64.b64decode(self.source_request([n])["files"][0]["bytes"]))
        bad=self.source_request([1,1])
        self.assertTrue(self.w.execute("batch_source_preview",dict(bad,files=[bad["files"][0],dict(bad["files"][1],path="different.txt")]))["errors"])
        for request in [self.source_request(range(26)),dict(self.source_request([1]),story="other"),
                        dict(self.source_request([1]),files=[dict(order=1,path="../unsafe.txt",bytes=encoded("x"))])]:
            with self.subTest(request=str(request)[:100]),self.assertRaises(ValueError): self.w.execute("batch_source_preview",request)

    def test_episode_planning_equivalence_isolation_and_stale_preview(self):
        alternate=self.w.execute("season",dict(story="book",title="Alternative"))["season"]
        req=dict(story="book",season=alternate,episodes=self.plan)
        p=self.w.execute("batch_plan_preview",req)
        self.assertTrue(all(r["episode"] is None for r in p["report"]))
        self.apply("plan",req)
        with self.assertRaises(ValueError): self.w.execute("batch_plan_apply",dict(**req,token=p["token"],confirm=True))
        equivalent=dict(**self.scope(),episodes=[dict(number=1,chapters="1 - 2",title="Do not replace metadata")])
        existing=self.apply("plan",equivalent)["episodes"][0]
        self.assertEqual(existing["episode"],self.rows[0]["id"])
        self.assertEqual(self.w.execute("library",{})[0]["title"],"Đầu 😀")
        self.apply("script",self.script_request())
        for episodes in [[dict(number=1,chapters="2–3")],[dict(number=1,chapters="")],
                         [dict(number=True,chapters="1")],[dict(number=3,chapters="4–3")],
                         [dict(number=3,chapters="1–20000")],self.plan*2,[]]:
            with self.subTest(episodes=episodes),self.assertRaises(ValueError):
                self.w.execute("batch_plan_preview",dict(**self.scope(),episodes=episodes))
        with self.assertRaises(ValueError): self.w.execute("batch_plan_preview",dict(story="other",season=self.target["season"],episodes=self.plan))
        for identity in (True,0,"1"):
            with self.subTest(season=identity),self.assertRaises(ValueError):
                self.w.execute("batch_plan_preview",dict(story="book",season=identity,episodes=self.plan))

    def test_script_mapping_original_bytes_lineage_pins_and_retry(self):
        req=self.script_request()
        first=self.apply("script",req)["versions"]
        self.w.execute("production",dict(episode=self.rows[0]["id"],version=first[0],review="done"))
        self.assertEqual(self.apply("script",req)["versions"],first)
        changed=copy.deepcopy(req);changed["files"][0]["bytes"]=encoded(json.dumps(dict(title_idea="Đêm",sections=[dict(beat_id="B1",text="Một bản mới.")]),ensure_ascii=False));changed["files"][0]["filename"]="Đêm.json"
        p=self.w.execute("batch_script_preview",changed)
        self.assertEqual(p["report"][0]["parent"],first[0])
        second=self.w.execute("batch_script_apply",dict(**changed,token=p["token"],confirm=True))["versions"]
        self.assertEqual(self.w.execute("history",dict(episode=self.rows[0]["id"]))[0]["parent"],first[0])
        self.assertEqual(json.loads(self.w.execute("library",{})[0]["production"])["version"],first[0])
        self.assertEqual(self.apply("script",req)["versions"],first)
        with closing(sqlite3.connect(self.path)) as db:
            self.assertEqual(db.execute("SELECT original FROM versions WHERE id=?",(first[0],)).fetchone()[0],base64.b64decode(req["files"][0]["bytes"]))
        newer=copy.deepcopy(changed);newer["files"][0]["bytes"]=encoded("Changed");newer["files"][0]["filename"]="new.txt"
        stale=self.w.execute("batch_script_preview",newer)
        self.w.execute("edit",dict(episode=self.rows[0]["id"],parent=second[0],texts=["Manual draft"]))
        with self.assertRaises(ValueError): self.w.execute("batch_script_apply",dict(**newer,token=stale["token"],confirm=True))

    def test_script_scope_binding_unknown_normalized_and_editorial_intent(self):
        self.w.execute("catalog",dict(story_id="book",season=self.target["season"],episodes=[dict(episode=3)]))
        episode=self.w.execute("library",{})[-1]["id"]
        request=dict(**self.scope(),files=[dict(episode=episode,kind="external",filename="candidate.txt",bytes=encoded("Ứng viên độc lập."))])
        p=self.w.execute("batch_script_preview",request)
        self.assertEqual(p["report"][0]["chapters"],"")
        self.assertIn("Chưa khai báo",p["report"][0]["scope_label"])
        before=self.counts()
        self.w.execute("episode",dict(episode=episode,chapters="5 - 6",ordering=3))
        with self.assertRaises(ValueError):self.w.execute("batch_script_apply",dict(**request,token=p["token"],confirm=True))
        self.assertEqual(self.counts(),before)
        p=self.w.execute("batch_script_preview",request)
        self.assertEqual(p["report"][0]["chapters"],"5–6")
        self.w.execute("episode",dict(episode=episode,chapters="5–6",ordering=3))
        first=self.w.execute("batch_script_apply",dict(**request,token=p["token"],confirm=True))["versions"][0]
        self.w.execute("production",dict(episode=episode,version=first,review="done"))
        revised=copy.deepcopy(request);revised["files"][0]["bytes"]=encoded("Bản biên tập nối tiếp.")
        with self.assertRaises(ValueError):self.w.execute("batch_script_preview",revised)
        alternative=self.w.execute("season",dict(story="book",title="Candidate độc lập"))["season"]
        self.w.execute("catalog",dict(story_id="book",season=alternative,episodes=[dict(episode=3,chapters=[5,6])]))
        independent=next(r for r in self.w.execute("library",{}) if r["season"]==alternative)
        separate=self.apply("script",dict(story="book",season=alternative,files=[dict(revised["files"][0],episode=independent["id"])]))["versions"][0]
        self.assertIsNone(self.w.execute("history",dict(episode=independent["id"]))[0]["parent"])
        revised["files"][0]["sequential"]=True
        second=self.apply("script",revised)["versions"][0]
        self.assertEqual(self.w.execute("history",dict(episode=episode))[0]["parent"],first)
        row=next(r for r in self.w.execute("library",{}) if r["id"]==episode)
        self.assertEqual(json.loads(row["production"])["version"],first)
        self.assertNotEqual(first,second)
        self.assertNotIn(separate,[r["id"] for r in self.w.execute("history",dict(episode=episode))])

    def test_episode_plan_missing_overlaps_require_explicit_intent(self):
        version=self.apply("script",self.script_request())["versions"][0]
        request=dict(**self.scope(),episodes=[dict(number=3,chapters="5–6"),dict(number=4,chapters="2–3")])
        p=self.w.execute("batch_plan_preview",request)
        self.assertEqual(p["ranges"]["missing"],[4])
        self.assertEqual(p["ranges"]["overlaps"],[dict(chapter=2,episodes=[1,4]),dict(chapter=3,episodes=[2,4])])
        before=self.counts()
        with self.assertRaises(ValueError):self.w.execute("batch_plan_apply",dict(**request,token=p["token"],confirm=True))
        self.assertEqual(self.counts(),before)
        self.apply("plan",dict(request,allow_overlap=True))
        rows=self.w.execute("library",{})
        self.assertEqual([(r["id"],r["chapters"]) for r in rows[:2]],[(r["id"],r["chapters"]) for r in self.rows])
        self.assertEqual(self.w.execute("history",dict(episode=self.rows[0]["id"]))[0]["id"],version)

    def test_script_batch_validation_and_transaction_rollback(self):
        req=self.script_request();before=self.counts()
        p=self.w.execute("batch_script_preview",req)
        count=0
        def interrupted(db,action,data):
            nonlocal count
            count+=1
            if count==2: raise RuntimeError("power loss")
            return write_version(db,action,data)
        with patch("tools.script_workspace.workspace.write_version",side_effect=interrupted):
            with self.assertRaises(RuntimeError): self.w.execute("batch_script_apply",dict(**req,token=p["token"],confirm=True))
        self.assertEqual(self.counts(),before)
        for changes in [dict(episode=self.rows[0]["id"]),dict(episode=999),dict(episode=True),dict(kind="manual"),dict(filename="../x.txt"),
                        dict(bytes=encoded("bad JSON"),filename="x.json"),dict(bytes=encoded(""))]:
            bad=copy.deepcopy(req);bad["files"][1].update(changes)
            with self.subTest(changes=changes),self.assertRaises(ValueError): self.w.execute("batch_script_preview",bad)

    def test_exact_version_context_export_checksums_and_stale_inputs(self):
        versions=self.apply("script",self.script_request())["versions"]
        episode=self.rows[0]["id"]
        self.w.execute("production",dict(episode=episode,version=versions[0],review="done"))
        source=self.source_request([1,2]);p=self.w.execute("batch_source_preview",source)
        revisions=self.w.execute("batch_source_apply",dict(**source,token=p["token"]))["revisions"]
        selection=dict(story="book",episode=episode,expected=0,selection=dict(collection=self.target["collection"],current=revisions,history=[]))
        self.w.execute("source_select",selection)
        request=dict(**self.scope(),items=[dict(episode=episode,version=versions[0],mode="production",context=True,expected=1,glossary=True),
            dict(episode=self.rows[1]["id"],version=versions[1],mode="saved")])
        p=self.w.execute("batch_export_preview",request)
        self.w.execute("edit",dict(episode=episode,parent=versions[0],texts=["New draft.","Still pinned."]))
        result=self.w.execute("batch_export",dict(**request,token=p["token"],confirm=True))
        raw=base64.b64decode(result["bytes"])
        self.assertEqual(self.w.execute("batch_export",dict(**request,token=p["token"],confirm=True))["bytes"],result["bytes"])
        self.assertEqual(hashlib.sha256(raw).hexdigest(),result["sha256"])
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            manifest=json.loads(z.read("manifest.json"))
            for name,metadata in manifest["files"].items():
                self.assertNotIn("..",name)
                self.assertEqual(hashlib.sha256(z.read(name)).hexdigest(),metadata["sha256"])
                self.assertEqual(len(z.read(name)),metadata["bytes"])
            narration=z.read(f"episode-{episode}/version-{versions[0]}/narration.txt").decode()
            self.assertNotIn("New draft",narration)
            with zipfile.ZipFile(io.BytesIO(z.read(f"episode-{episode}/version-{versions[0]}/context.zip"))) as c:
                self.assertIn("current.txt",c.namelist())
        self.w.execute("source_select",dict(selection,expected=1))
        with self.assertRaises(ValueError): self.w.execute("batch_export",dict(**request,token=p["token"],confirm=True))
        for item in [dict(episode=episode,version=versions[1]),dict(episode=episode,version=True),
                     dict(episode=episode,version=versions[0],mode="latest"),dict(episode=self.rows[1]["id"],version=versions[1],mode="production")]:
            with self.subTest(item=item),self.assertRaises(ValueError): self.w.execute("batch_export_preview",dict(**self.scope(),items=[item]))
        duplicate=dict(**self.scope(),items=[request["items"][1]]*2)
        with self.assertRaises(ValueError): self.w.execute("batch_export_preview",duplicate)
        mixed=dict(**self.scope(),items=[request["items"][1],dict(episode=episode,version=versions[1])])
        before=self.counts()
        with self.assertRaises(ValueError):self.w.execute("batch_export_preview",mixed)
        self.assertEqual(self.counts(),before)  # No partial package/history is written.
        with patch.object(batch,"MAX_EXPORT",1):
            with self.assertRaises(ValueError): self.w.execute("batch_export_preview",dict(**self.scope(),items=[request["items"][1]]))
