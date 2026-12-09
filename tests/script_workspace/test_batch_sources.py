import base64
import copy
import hashlib
import json
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

from tools.script_workspace import batch_sources, sources
from tools.script_workspace.workspace import Workspace
from tests.script_workspace.test_batch import encoded


class BatchSourcePlanTests(unittest.TestCase):
    def setUp(self):
        batch_sources.PLANS.clear()
        temp=tempfile.TemporaryDirectory();self.addCleanup(temp.cleanup)
        self.path=Path(temp.name)/"library.sqlite3"
        self.w=Workspace(self.path,create=True)
        self.w.execute("catalog",dict(story_id="book",episodes=[dict(episode=1,chapters=[1,3])]))
        self.collection=self.w.execute("source_collection",dict(story="book",title="Nguồn gốc",language="ja",reference="local",notes="Reviewed"))["collection"]

    def fixture(self,count=327,manifest=True,duplicate=False):
        uploaded,entries,descriptors=[],[],[]
        for n in range(1,count+1):
            raw=f"第{n}章\r\n\r\nNguyên tác {n} 😀.\r\n".encode()
            if duplicate and n==26:raw=base64.b64decode(uploaded[0]["bytes"])
            path=f"raw/chapter_{n:03}.txt";sha=hashlib.sha256(raw).hexdigest()
            uploaded.append(dict(path=path,bytes=encoded(raw)))
            entries.append(dict(path=path,order=n,document_id=f"original-document-{n}",expected_sha256=sha))
            descriptors.append(dict(path=path,order=n,size=len(raw),sha256=sha))
        req=dict(story="book",collection=self.collection,layout="keep",files=descriptors)
        document=dict(contract_version="LIGHT_NOVEL_INGESTION/v0",story_id="book",stream_id="original-stream",source_language="ja",documents=entries)
        raw=(json.dumps(document,ensure_ascii=False,indent=1)+"\r\n").encode()
        if manifest:req["manifest"]=dict(bytes=encoded(raw))
        return req,uploaded,raw

    def begin(self,request):return self.w.execute("batch_sources_begin",request)

    def chunk(self,plan,uploaded,index):
        by_path={f["path"]:f for f in uploaded}
        return dict(plan=plan["id"],index=index,files=[by_path[p] for p in plan["batches"][index]])

    def verify(self,plan,uploaded):
        return [self.w.execute("batch_sources_verify",self.chunk(plan,uploaded,i)) for i in range(len(plan["batches"]))]

    def count(self):
        with closing(sqlite3.connect(self.path)) as db:return db.execute("SELECT count(*) FROM source_revisions").fetchone()[0]

    def test_327_manifest_cross_batch_duplicates_lost_reply_provenance_and_resume(self):
        request,uploaded,raw=self.fixture(duplicate=True)
        plan=self.begin(request)
        self.assertEqual(plan["duplicates"][uploaded[0]["path"]],[26])
        self.assertEqual(plan["duplicates"][uploaded[25]["path"]],[1])
        reports=self.verify(plan,uploaded)
        self.assertTrue(reports[-1]["complete"])
        self.assertEqual(self.count(),0)
        ids=[]
        for index in range(len(plan["batches"])):
            chunk=self.chunk(plan,uploaded,index)
            result=self.w.execute("batch_sources_apply",dict(**chunk,confirm=True))
            ids.extend(result["revisions"])
            if index==0:
                # Successful server commit but lost HTTP reply: exact retry recovers it.
                retry=self.w.execute("batch_sources_apply",dict(**chunk,confirm=True))
                self.assertTrue(retry["recovered"])
                self.assertEqual(retry["revisions"],result["revisions"])
                self.assertEqual(self.count(),25)
        self.assertEqual(len(set(ids)),327)
        self.assertEqual(self.count(),327)
        with closing(sqlite3.connect(self.path)) as db:
            rows=db.execute("SELECT r.id,r.original,r.provenance,d.chapter,d.canonical_id FROM source_revisions r JOIN source_documents d ON d.id=r.document ORDER BY d.chapter").fetchall()
        anchor=rows[0][0];manifest_sha=hashlib.sha256(raw).hexdigest()
        for index,row in enumerate(rows):
            self.assertEqual(row[1],base64.b64decode(uploaded[index]["bytes"]))
            self.assertEqual(row[4],f"original-document-{index+1}")
            p=json.loads(row[2]);self.assertEqual(p["manifest_sha256"],manifest_sha)
            if index==0:self.assertEqual(base64.b64decode(p["manifest_bytes"]),raw)
            else:self.assertEqual(p["manifest_revision"],anchor)
            subset=json.loads(base64.b64decode(p["batch_manifest_bytes"]))
            self.assertLessEqual(len(subset["documents"]),25)
        batch_sources.PLANS.clear()
        with self.assertRaises(ValueError):self.w.execute("batch_sources_status",dict(plan=plan["id"]))
        self.w=Workspace(self.path)
        resumed=self.begin(request);reports=self.verify(resumed,uploaded)
        self.assertTrue(all(d["status"]=="identical" for r in reports for d in r["documents"]))
        for index in range(len(resumed["batches"])):
            self.assertTrue(self.w.execute("batch_sources_apply",dict(**self.chunk(resumed,uploaded,index),confirm=True))["recovered"])
        self.assertEqual(self.count(),327)

    def test_final_batch_hash_mismatch_cannot_commit_any_source(self):
        request,uploaded,_=self.fixture()
        plan=self.begin(request)
        for index in range(len(plan["batches"])-1):self.w.execute("batch_sources_verify",self.chunk(plan,uploaded,index))
        altered=copy.deepcopy(uploaded);altered[-1]["bytes"]=encoded("Incorrect final chapter.")
        with self.assertRaises(ValueError):self.w.execute("batch_sources_verify",self.chunk(plan,altered,len(plan["batches"])-1))
        with self.assertRaises(ValueError):self.w.execute("batch_sources_apply",dict(**self.chunk(plan,uploaded,0),confirm=True))
        self.assertEqual(self.count(),0)
        self.assertFalse(self.w.execute("batch_sources_status",dict(plan=plan["id"]))["complete"])

    def test_global_validation_and_manifest_contract_fail_before_writes(self):
        request,uploaded,raw=self.fixture(3)
        cases=[]
        missing=copy.deepcopy(request);missing["files"].pop();cases.append(missing)
        extra=copy.deepcopy(request);extra["files"].append(dict(extra["files"][0],path="raw/extra.txt"));cases.append(extra)
        sha=copy.deepcopy(request);sha["files"][-1]["sha256"]="0"*64;cases.append(sha)
        duplicate=copy.deepcopy(request);duplicate["files"][-1]["path"]=duplicate["files"][0]["path"];cases.append(duplicate)
        cases.extend([dict(request,manifest={}),dict(request,manifest=None)])
        for field,value in [("source_language","vi"),("stream_id","book")]:
            document=json.loads(raw);document[field]=value
            cases.append(dict(request,manifest=dict(bytes=encoded(json.dumps(document)))))
        for field,value in [("document_id","original-document-1"),("path","../chapter.txt"),("order",1)]:
            document=json.loads(raw);document["documents"][-1][field]=value
            cases.append(dict(request,manifest=dict(bytes=encoded(json.dumps(document)))))
        wide=copy.deepcopy(request);wide.pop("manifest");wide["files"][-1]["order"]=10002;cases.append(wide)
        for bad in cases:
            with self.subTest(bad=str(bad)[:90]),self.assertRaises(ValueError):self.begin(bad)
            self.assertEqual(self.count(),0)
        plain=copy.deepcopy(request);plain.pop("manifest");plan=self.begin(plain);self.verify(plan,uploaded)
        self.w.execute("batch_sources_apply",dict(**self.chunk(plan,uploaded,0),confirm=True))
        with self.assertRaises(ValueError):self.begin(request)  # Canonical IDs cannot silently replace raw IDs.
        self.assertEqual(self.count(),3)

    def test_reviewed_collection_metadata_external_changes_and_interrupted_apply(self):
        request,uploaded,_=self.fixture(26,manifest=False,duplicate=True)
        plan=self.begin(request);self.verify(plan,uploaded)
        for field,value in [("title","Other"),("language","vi"),("edition","Other"),("reference","other"),("notes","other"),("stream","other-stream")]:
            with closing(sqlite3.connect(self.path)) as db,db:
                previous=db.execute("SELECT "+field+" FROM source_collections WHERE id=?",(self.collection,)).fetchone()[0]
                db.execute("UPDATE source_collections SET "+field+"=? WHERE id=?",(value,self.collection))
            with self.subTest(field=field),self.assertRaises(ValueError):
                self.w.execute("batch_sources_apply",dict(**self.chunk(plan,uploaded,0),confirm=True))
            with closing(sqlite3.connect(self.path)) as db,db:db.execute("UPDATE source_collections SET "+field+"=? WHERE id=?",(previous,self.collection))
            self.assertEqual(self.count(),0)
        original=sources.execute
        def interrupted(db,action,data,**kwargs):
            result=original(db,action,data,**kwargs)
            if action=="source_apply":raise RuntimeError("interrupted before commit")
            return result
        with patch.object(sources,"execute",side_effect=interrupted):
            with self.assertRaises(RuntimeError):self.w.execute("batch_sources_apply",dict(**self.chunk(plan,uploaded,0),confirm=True))
        self.assertEqual(self.count(),0)
        self.w.execute("batch_sources_apply",dict(**self.chunk(plan,uploaded,0),confirm=True))
        # An externally committed revision is not an expected own-batch transition.
        rogue=dict(story="book",collection=self.collection,files=[dict(path="rogue.txt",order=500,bytes=encoded("External source"))],layout="keep")
        p=self.w.execute("source_preview",rogue);self.w.execute("source_apply",dict(**rogue,token=p["token"]))
        with self.assertRaises(ValueError):self.w.execute("batch_sources_apply",dict(**self.chunk(plan,uploaded,1),confirm=True))
        self.assertEqual(self.count(),26)

    def test_plan_bounds_expiry_database_scope_and_missing_layout_reports(self):
        request,uploaded,_=self.fixture(3,manifest=False)
        request["files"][-1]["order"]=5
        dense="第1章\r\n一。\r\n二。\r\n三。\r\n四。\r\n".encode()
        uploaded[0]["bytes"]=encoded(dense);request["files"][0].update(size=len(dense),sha256=hashlib.sha256(dense).hexdigest())
        request["layout"]="auto"
        plan=self.begin(request)
        self.assertEqual(plan["missing"],[3,4])
        report=self.verify(plan,uploaded)[0]
        self.assertTrue(all("warning" in d for d in report["documents"]))
        self.assertTrue(report["documents"][0]["warning"])
        self.assertEqual(report["documents"][0]["settings"]["layout"],"lines")
        for changes in [dict(index=True),dict(index=99),dict(files=uploaded[:-1])]:
            with self.subTest(changes=changes),self.assertRaises(ValueError):self.w.execute("batch_sources_verify",self.chunk(plan,uploaded,0)|changes)
        with self.assertRaises(ValueError):self.w.execute("batch_sources_apply",dict(**self.chunk(plan,uploaded,0),confirm=False))
        other=Workspace(self.path.parent/"other.sqlite3",create=True)
        with self.assertRaises(ValueError):other.execute("batch_sources_status",dict(plan=plan["id"]))
        for _ in range(batch_sources.MAX_PLANS):self.begin(request)
        with self.assertRaises(ValueError):self.w.execute("batch_sources_status",dict(plan=plan["id"]))
        with self.assertRaises(ValueError):self.w.execute("batch_sources_unknown",{})

    def test_existing_provenance_is_not_silently_replaced_by_equivalent_manifest(self):
        request,uploaded,raw=self.fixture(3)
        old=dict(story="book",collection=self.collection,layout="keep",files=uploaded,manifest=request["manifest"])
        p=self.w.execute("source_preview",old);self.w.execute("source_apply",dict(**old,token=p["token"]))
        same=self.begin(request);self.verify(same,uploaded)
        self.assertTrue(self.w.execute("batch_sources_apply",dict(**self.chunk(same,uploaded,0),confirm=True))["recovered"])
        document=json.loads(raw);document["story_editorial_label"]="Different manifest provenance"
        altered=self.begin(dict(request,manifest=dict(bytes=encoded(json.dumps(document)))))
        self.verify(altered,uploaded)
        with self.assertRaises(ValueError):self.w.execute("batch_sources_apply",dict(**self.chunk(altered,uploaded,0),confirm=True))
        self.assertEqual(self.count(),3)

    def test_equivalent_external_commit_is_not_mistaken_for_own_lost_reply(self):
        request,uploaded,_=self.fixture(2,manifest=False)
        plan=self.begin(request);self.verify(plan,uploaded)
        original=sources.execute
        def interrupted(db,action,data,**kwargs):
            if action=="source_apply":raise RuntimeError("write never committed")
            return original(db,action,data,**kwargs)
        with patch.object(sources,"execute",side_effect=interrupted):
            with self.assertRaises(RuntimeError):self.w.execute("batch_sources_apply",dict(**self.chunk(plan,uploaded,0),confirm=True))
        rogue=dict(story="book",collection=self.collection,layout="keep",files=[dict(f,order=i+1) for i,f in enumerate(uploaded)])
        p=self.w.execute("source_preview",rogue);self.w.execute("source_apply",dict(**rogue,token=p["token"]))
        with self.assertRaises(ValueError):self.w.execute("batch_sources_apply",dict(**self.chunk(plan,uploaded,0),confirm=True))
        self.assertEqual(self.count(),2)
