import base64
import copy
import hashlib
import io
import json
import sqlite3
import unittest
import zipfile
from contextlib import closing
from unittest.mock import patch

from test_intelligence import MemoryFixture, brief
from tools.script_workspace import intelligence_context as context, workbench


class ContextTests(unittest.TestCase):
    def setUp(self):self.f=MemoryFixture(self);self.w=self.f.w;self.ids=[self.f.imported(n) for n in range(1,5)]

    def request(self,**extra):
        return self.f.selection(self.ids,query="Minh chiếc ô",include_current=True,expected=1,owner_reviewed=True,notes="Owner notes",**extra)

    def create(self,req=None):
        req=req or self.request();p=self.w.execute("intelligence_context_preview",req)
        return self.w.execute("intelligence_context_create",dict(**req,token=p["token"],confirm=True))

    def test_baseline_cutoff_before_indexing_rank_budget_and_advisory_signals(self):
        req=self.f.selection(self.ids,cutoff=2,query="Minh chiếc ô")
        actual=self.w.execute("intelligence_search",req)
        earlier=self.w.execute("intelligence_search",{**req,"artifacts":self.ids[:2]})
        self.assertEqual(actual,earlier)
        self.assertTrue(actual["results"])
        self.assertTrue(all(h["chapter"]<=2 and h["score"]>0 and h["rank"]>0 for h in actual["results"]))
        self.assertTrue(actual["advisory"]["advisory_only"])
        self.assertNotIn("facet_coverage",actual["advisory"])
        limited=self.w.execute("intelligence_search",{**req,"characters":1})
        self.assertEqual(limited["evidence"],[])
        self.assertTrue(all(not i["complete_evidence_selected"] for i in limited["results"]))
        self.assertTrue(limited["omitted"])
        dossier=self.w.execute("intelligence_search",{**req,"query":"Minh","strategy":"entity_dossier"})
        self.assertTrue(all(h["rank"] is None and h["score"] is None for h in dossier["results"]))
        for change in (dict(k=0),dict(strategy="dense"),dict(cutoff=0),dict(query=""),dict(artifacts=self.ids[1:3]),dict(artifacts=[self.ids[0],self.ids[0]])):
            with self.subTest(change=change),self.assertRaises(ValueError):self.w.execute("intelligence_search",{**req,**change})

    def test_exact_package_checksums_snapshots_staleness_and_optional_workbench_task(self):
        req=self.request();preview=self.w.execute("intelligence_context_preview",req)
        saved=self.create(req);data=dict(story="book",id=saved["id"],cutoff=3)
        exported=self.w.execute("intelligence_context_download",data);raw=base64.b64decode(exported["bytes"])
        self.assertEqual(hashlib.sha256(raw).hexdigest(),saved["sha256"])
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            manifest=json.loads(z.read("manifest.json"));payload=json.loads(z.read("context.json"))
            self.assertEqual(payload["format"],"STUDIO_EVIDENCE_PACKAGE/v1")
            self.assertNotIn("SOURCE ONLY SECRET 4",json.dumps(payload))
            self.assertNotIn("Future character",json.dumps(payload))
            self.assertEqual(payload["observed"]["memories"][0]["id"],self.ids[0])
            for name,entry in manifest["files"].items():self.assertEqual(entry,dict(bytes=len(z.read(name)),sha256=hashlib.sha256(z.read(name)).hexdigest()))
            for identity in self.ids[:3]:
                source=self.w.execute("intelligence_original",dict(story="book",id=identity,cutoff=3))
                self.assertEqual(z.read("memory/"+identity+".json"),base64.b64decode(source["bytes"]))
        task=dict(story="book",episode=1,id=saved["id"],cutoff=3,template="builtin-direct-v1",expected=1)
        p=self.w.execute("intelligence_task_preview",task)
        run=self.w.execute("intelligence_task_create",dict(**task,token=p["token"],confirm=True))
        self.assertEqual(run["payload"]["memory_evidence_binding"]["sha256"],saved["sha256"])
        self.assertIn("SOURCE ONLY SECRET 2",run["payload"]["context"]["files"]["current.txt"])
        self.assertNotIn("SOURCE ONLY SECRET 4",run["payload"]["prompt"])
        package=self.w.execute("workbench_export",dict(story="book",episode=1,id=run["id"]))
        self.assertEqual(package["manifest"]["input_sha256"],run["sha256"])
        self.f.imported(1,brief=brief(1,"New independent E1 meaning"))
        self.assertEqual(base64.b64decode(self.w.execute("intelligence_context_download",data)["bytes"]),raw)
        state=self.w.execute("source_state",dict(story="book",episode=1))
        self.w.execute("source_select",dict(story="book",episode=1,expected=state["selection_revision"],selection=state["selection"]))
        with self.assertRaises(ValueError):self.w.execute("intelligence_context_create",dict(**req,token=preview["token"],confirm=True))
        with self.assertRaises(ValueError):self.w.execute("intelligence_task_create",{**task,"expected":2,"token":p["token"],"confirm":True})
        self.assertEqual(base64.b64decode(self.w.execute("intelligence_context_download",data)["bytes"]),raw)
        for change in (dict(story="other"),dict(cutoff=2)):
            with self.subTest(change=change),self.assertRaises(ValueError):self.w.execute("intelligence_context_download",{**data,**change})
        with closing(sqlite3.connect(self.f.path)) as db:
            with self.assertRaises(sqlite3.IntegrityError):db.execute("UPDATE memory_contexts SET payload='{}'")

    def test_future_notes_and_characters_do_not_change_earlier_context_and_oversize_rolls_back(self):
        req=self.f.selection(self.ids,cutoff=1,query="Minh chiếc ô",include_current=False,notes="Explicit note")
        before=self.w.execute("intelligence_context_preview",req)
        self.w.execute("intelligence_review",dict(story="book",id=self.ids[0],cutoff=4,revision=0,identities={},items={"c1.E1":dict(state="reviewed",callback="possible_foreshadowing",notes="FUTURE_ONLY_NOTE")}))
        chars=self.w.execute("characters",dict(story="book"))
        self.w.execute("character_save",dict(story="book",revision=chars["revision"],character=dict(display="FUTURE_ONLY_ALIAS",first_chapter=4,known_through=4)))
        after=self.w.execute("intelligence_context_preview",req)
        self.assertEqual(before,after)
        self.assertNotIn("FUTURE_ONLY",json.dumps(after))
        with patch.object(workbench,"PACKAGE_LIMIT",100),self.assertRaises(ValueError):self.create(req)
        self.assertEqual(self.w.execute("intelligence_catalog",dict(story="book",cutoff=4))["packages"],[])
        saved=self.create(req)
        with self.assertRaises(ValueError):self.w.execute("intelligence_task_preview",dict(story="book",episode=1,id=saved["id"],cutoff=3,expected=1,template="builtin-direct-v1"))
        with self.assertRaises(ValueError):self.create({**req,"cutoff":1,"include_current":True,"expected":1})

    def test_327_chapter_selection_has_no_future_terms_idf_alias_relation_or_event_leak(self):
        w=self.w;c=w.execute("source_collection",dict(story="book",title="327 synthetic chapters",language="vi"))["collection"]
        ids=[];revisions=[]
        for start in range(1,328,25):
            entries=[dict(path=f"chapter_{n}.txt",order=n,bytes=base64.b64encode(f"Chapter {n}\n\nSOURCE ONLY SECRET {n}".encode()).decode()) for n in range(start,min(start+25,328))]
            req=dict(story="book",collection=c,files=entries,layout="keep");p=w.execute("source_preview",req)
            revisions+=w.execute("source_apply",dict(**req,token=p["token"]))["revisions"]
        for start in range(1,328,25):
            files=[]
            for n in range(start,min(start+25,328)):
                original=w.execute("source_original",dict(story="book",collection=c,revision=revisions[n-1]))
                b=brief(n)
                if n>100:
                    b["events"][0]["summary"]="FUTURE_ONLY_EVENT"
                    b["characters"][0]["aliases"].append("FUTURE_ONLY_ALIAS")
                    b["relationships"][0]["state"]="FUTURE_ONLY_RELATION"
                raw=json.dumps(dict(format="story_memory/v0",chapter_order=n,source_version=original["sha256"],brief_fingerprint="synthetic",producer="synthetic",brief=b)).encode()
                files.append(dict(filename=f"memory_{n}.json",bytes=base64.b64encode(raw).decode(),revision=revisions[n-1],representation="original"))
            req=dict(story="book",collection=c,files=files);p=w.execute("intelligence_import_preview",req)
            ids+=w.execute("intelligence_import_apply",dict(**req,token=p["token"],confirm=True))["artifacts"]
        query=dict(story="book",collection=c,artifacts=ids,cutoff=100,query="Minh chiếc ô")
        all_selected=w.execute("intelligence_search",query)
        prefix=w.execute("intelligence_search",{**query,"artifacts":ids[:100]})
        self.assertEqual(all_selected,prefix)
        self.assertTrue(all(h["chapter"]<=100 for h in all_selected["results"]))
        for term in ("FUTURE_ONLY_EVENT","FUTURE_ONLY_ALIAS","FUTURE_ONLY_RELATION"):
            with self.subTest(term=term):self.assertEqual(w.execute("intelligence_search",{**query,"query":term})["results"],[])
        view=w.execute("intelligence_views",query)
        self.assertNotIn("FUTURE_ONLY",json.dumps(view))
        self.assertEqual(view["total"],300)
        self.assertEqual(len(view["items"]),50)
        package_request={**query,"include_current":False}
        package_preview=w.execute("intelligence_context_preview",package_request)
        self.assertEqual(package_preview,w.execute("intelligence_context_preview",{**package_request,"artifacts":ids[:100]}))
        saved=self.create(package_request)
        archive=w.execute("intelligence_context_download",dict(story="book",cutoff=100,id=saved["id"]))
        with zipfile.ZipFile(io.BytesIO(base64.b64decode(archive["bytes"]))) as z:
            self.assertEqual(len(z.namelist()),102)
            self.assertFalse(any(b"FUTURE_ONLY" in z.read(name) for name in z.namelist()))
        self.assertEqual(w.execute("intelligence_catalog",dict(story="book",cutoff=327))["total"],331)
