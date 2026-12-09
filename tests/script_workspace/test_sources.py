import base64
import copy
import io
import json
import sqlite3
import subprocess
import sys
import tempfile
import unittest
import zipfile
from contextlib import closing
from pathlib import Path

from tools.script_workspace import sources
from tools.script_workspace.workspace import Workspace
from tools.story_ingestion import light_novel_adapter_v0 as adapter


def encoded(raw):
    return base64.b64encode(raw).decode()


class SourceTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name)/"library.sqlite3"
        self.workspace = Workspace(self.path,create=True)
        for story in ("book","other"):
            self.workspace.execute("catalog",dict(story_id=story,episodes=[dict(episode=1,chapters=[2,3])]))
        self.collection = self.call("source_collection",title="Bản gốc",language="ja",edition="Web",reference="local-owner")["collection"]
        self.script = self.workspace.execute("import",dict(episode=1,parent=None,kind="external",filename="Đêm.txt",
                bytes=encoded("Đèn sáng.\n\nAn về nhà.".encode())))["version"]
        self.workspace.execute("production",dict(episode=1,version=self.script,review="done"))

    def call(self, action, **data):
        return self.workspace.execute(action,dict(story="book",**data))

    def request(self, orders=(1,2,3,4), **changes):
        return dict(collection=self.collection,layout="keep",files=[dict(order=n,path=f"raw/chapter_{n}.txt",
            bytes=encoded(f"第{n}章\r\n\r\nĐèn sáng {n}. 😀\r\n".encode())) for n in orders],**changes)

    def apply(self, request):
        preview = self.call("source_preview",**request)
        result = self.call("source_apply",**request,token=preview["token"])
        return preview,result["revisions"]

    def choose(self, current, history=()):
        state = self.call("source_state",episode=1)
        return self.call("source_select",episode=1,expected=state["selection_revision"],
            selection=dict(collection=self.collection,current=list(current),history=list(history)))

    def test_immutable_revisions_original_unicode_preparation_and_identity(self):
        request = self.request((2,))
        original = b"\xef\xbb\xbf"+"第2章\r\n一。\r\n二。\r\n三。\r\n四。\r\n".encode()
        request["files"][0]["bytes"] = encoded(original)
        request["layout"] = "auto"
        preview,ids = self.apply(request)
        self.assertIsNotNone(preview["documents"][0]["warning"])
        self.assertEqual(preview["documents"][0]["settings"]["layout"],"lines")
        read = self.call("source_read",collection=self.collection,revision=ids[0],query="二")
        saved_read = self.call("source_read",collection=self.collection,revision=ids[0])
        self.assertEqual(len(read["passages"]),5)
        self.assertEqual([p["label"] for p in read["passages"]],[f"2.{n}" for n in range(1,6)])
        self.assertEqual(sum(p["match"] for p in read["passages"]),1)
        export = self.call("source_original",collection=self.collection,revision=ids[0])
        self.assertEqual(base64.b64decode(export["bytes"]),original)
        self.assertEqual(export["sha256"],adapter.sha256_hex(original))
        repeated,again = self.apply(request)
        self.assertEqual(again,ids)
        self.assertEqual(repeated["documents"][0]["status"],"identical")
        changed = copy.deepcopy(request)
        changed["files"][0]["bytes"] = encoded(original+"五。".encode())
        _,new = self.apply(changed)
        self.assertNotEqual(new,ids)
        self.assertEqual(self.call("source_read",collection=self.collection,revision=ids[0]),saved_read)
        self.assertEqual(base64.b64decode(self.call("source_original",collection=self.collection,revision=ids[0])["bytes"]),original)
        self.call("source_collection",collection=self.collection,title="Tên biên tập mới",language="ja",edition="Tên ấn bản sửa")
        self.assertEqual(self.call("source_read",collection=self.collection,revision=ids[0]),saved_read)
        with self.assertRaises(ValueError):
            self.call("source_collection",collection=self.collection,title="Khác",language="ko")
        for sql in ("UPDATE source_revisions SET original=x'00'", "DELETE FROM source_revisions"):
            with self.subTest(sql=sql),closing(sqlite3.connect(self.path)) as db,self.assertRaises(sqlite3.IntegrityError):
                db.execute(sql)

    def test_interrupted_import_rolls_back_all_documents_and_revisions(self):
        request = self.request((2,3))
        preview = self.call("source_preview",**request)
        before = self.call("source_state",episode=1)
        request_path = self.path.with_name("request.json")
        request_path.write_text(json.dumps(dict(story="book",**request,token=preview["token"])),encoding="utf8")
        code = """
import json,os,sqlite3,sys
from pathlib import Path
from tools.script_workspace.workspace import Workspace
original=sqlite3.connect
count=0
def trace(sql):
    global count
    if sql.startswith('INSERT INTO source_revisions'):
        count+=1
        if count==2: os._exit(7)
def connect(*args,**kwargs):
    db=original(*args,**kwargs)
    db.set_trace_callback(trace)
    return db
sqlite3.connect=connect
Workspace(Path(sys.argv[1])).execute('source_apply',json.loads(Path(sys.argv[2]).read_text(encoding='utf8')))
"""
        result = subprocess.run([sys.executable,"-c",code,str(self.path),str(request_path)],capture_output=True)
        self.assertEqual(result.returncode,7,result.stderr)
        self.assertEqual(self.call("source_state",episode=1),before)
        with closing(sqlite3.connect(self.path)) as db:
            self.assertEqual(db.execute("SELECT count(*) FROM source_documents").fetchone()[0],0)
        self.assertEqual(len(self.apply(request)[1]),2)

    def test_import_validation_preview_gaps_duplicates_safe_paths_and_stale_token(self):
        preview = self.call("source_preview",**self.request((2,4)))
        self.assertEqual(preview["missing"],[3])
        self.assertEqual([d["chapter"] for d in preview["documents"]],[2,4])
        request = self.request((2,3))
        request["files"][1]["order"] = 2
        duplicate = self.call("source_preview",**request)
        self.assertTrue(duplicate["errors"])
        self.assertIsNone(duplicate["token"])
        for path in ("../owner.txt","/root.txt","C:/secret.txt","a\\b.txt","a/../b.txt","CON.txt","a./b.txt"):
            request = self.request((2,))
            request["files"][0]["path"] = path
            with self.subTest(path=path),self.assertRaises(ValueError):
                self.call("source_preview",**request)
        for raw in (b"\xff",b" ",b"\x00bad",b"x"*(sources.LIMIT+1)):
            request = self.request((2,))
            request["files"][0]["bytes"] = encoded(raw)
            with self.subTest(size=len(raw)),self.assertRaises((ValueError,UnicodeError)):
                self.call("source_preview",**request)
        request = self.request((2,))
        preview = self.call("source_preview",**request)
        self.apply(self.request((3,)))
        with self.assertRaisesRegex(ValueError,"xem trước"):
            self.call("source_apply",**request,token=preview["token"])
        self.assertEqual(len(self.call("source_state")["revisions"]),1)

    def test_manifest_import_explicit_identity_hashes_and_collection_isolation(self):
        request = self.request((2,3))
        manifest = dict(contract_version=adapter.CONTRACT_VERSION,story_id="book",stream_id="external-stream",source_language="ja",
            documents=[dict(document_id=f"external-doc-{item['order']}",order=item["order"],path=item["path"],
                expected_sha256=adapter.sha256_hex(base64.b64decode(item["bytes"]))) for item in request["files"]])
        request["manifest"] = dict(bytes=encoded(json.dumps(manifest).encode()))
        _,ids = self.apply(request)
        self.assertEqual(self.call("source_read",collection=self.collection,revision=ids[0])["document_id"],"external-doc-2")
        self.assertEqual(self.apply(request)[1],ids)
        changed = copy.deepcopy(manifest)
        changed["documents"][0]["document_id"] = "wrong-identity"
        bad = {**request,"manifest":dict(bytes=encoded(json.dumps(changed).encode()))}
        with self.assertRaises(ValueError):
            self.call("source_preview",**bad)
        for field,value in (("story_id","other"),("stream_id","other-stream"),("source_language","ko")):
            changed = {**manifest,field:value}
            with self.subTest(field=field),self.assertRaises(ValueError):
                self.call("source_preview",**{**request,"manifest":dict(bytes=encoded(json.dumps(changed).encode()))})
        bad = copy.deepcopy(request)
        bad["files"][0]["bytes"] = encoded(b"changed")
        with self.assertRaisesRegex(ValueError,"SHA256"):
            self.call("source_preview",**bad)
        alternate = self.call("source_collection",title="Bản khác",language="ja")["collection"]
        _,alt = self.apply({**self.request((2,)),"collection":alternate})
        self.assertNotEqual(ids[0],alt[0])
        with self.assertRaises(ValueError):
            self.call("source_read",collection=alternate,revision=ids[0])
        with self.assertRaises(ValueError):
            self.workspace.execute("source_read",dict(story="other",collection=self.collection,revision=ids[0]))
        provenance = self.call("source_read",collection=self.collection,revision=ids[0])["provenance"]
        self.assertEqual(base64.b64decode(provenance["manifest_bytes"]),json.dumps(manifest).encode())

    def test_manual_reference_exact_version_resolution_search_and_script_pin_preserved(self):
        _,ids = self.apply(self.request((2,3)))
        read = self.call("source_read",collection=self.collection,revision=ids[0])
        link = dict(episode=1,collection=self.collection,revision=ids[0],script_version=self.script,
                    section="B1",passage=read["passages"][1]["id"],notes="Chủ sở hữu ghi thủ công")
        self.call("source_link",**link)
        self.call("source_link",**link)
        saved = self.call("source_links",episode=1)
        self.assertEqual(len(saved),1)
        self.assertEqual(saved[0]["status"],"resolved")
        self.call("source_link",**{**link,"notes":"Ghi chú được sửa rõ ràng"})
        saved = self.call("source_links",episode=1)
        self.assertEqual(len(saved),1)
        self.assertEqual(saved[0]["notes"],"Ghi chú được sửa rõ ràng")
        self.apply(self.request((2,)))
        changed = self.request((2,))
        changed["files"][0]["bytes"] = encoded("Bản mới.".encode())
        self.apply(changed)
        self.assertEqual(self.call("source_links",episode=1),saved)
        hits = self.call("source_search",collection=self.collection,revisions=ids,query="đèn")
        self.assertEqual(len(hits),2)
        with self.assertRaises(ValueError):
            self.call("source_link",**{**link,"passage":"missing"})
        with self.assertRaises(ValueError):
            self.call("source_link",**{**link,"section":"wrong"})
        self.workspace.execute("edit",dict(episode=1,parent=self.script,texts=["Bản mới.","Giữ đoạn."]))
        self.assertEqual(self.call("source_links",episode=1),saved)
        self.assertEqual(json.loads(self.workspace.execute("library",{})[0]["production"])["version"],self.script)
        with closing(sqlite3.connect(self.path)) as db,db:
            db.execute("UPDATE source_links SET locator='{}'")
        self.assertEqual(self.call("source_links",episode=1)[0]["status"],"unresolved")

    def test_context_exact_selection_hash_integrity_no_future_and_glossary_scope(self):
        _,ids = self.apply(self.request())
        self.call("character_save",revision=0,character=dict(display="Hiện tại",first_chapter=1,known_through=3))
        self.call("character_save",revision=1,character=dict(display="Tương lai",first_chapter=4,known_through=4))
        for current,history in (([],[]),([ids[1]],[]),([ids[1],ids[2],ids[3]],[]),([ids[1],ids[2]],[ids[3]]),
                                ([ids[1],ids[1],ids[2]],[])):
            with self.subTest(current=current,history=history),self.assertRaises(ValueError):
                self.choose(current,history)
        self.choose(ids[1:3],[ids[0]])
        result = self.call("source_export",episode=1,expected=1,glossary=True,script_version=self.script)
        archive = zipfile.ZipFile(io.BytesIO(base64.b64decode(result["bytes"])))
        manifest = json.loads(archive.read("manifest.json"))
        for name,record in manifest["files"].items():
            self.assertEqual(adapter.sha256_hex(archive.read(name)),record["sha256"])
            self.assertEqual(len(archive.read(name)),record["bytes"])
        self.assertEqual(set(archive.namelist()),{"manifest.json","current.txt","history.txt","glossary.json"})
        self.assertIn("[2.1]",archive.read("current.txt").decode())
        self.assertNotIn("第4章",archive.read("current.txt").decode())
        self.assertNotIn("第1章",archive.read("current.txt").decode())
        self.assertEqual([c["display"] for c in json.loads(archive.read("glossary.json"))["characters"]],["Hiện tại"])
        self.assertEqual(manifest["script"]["narration_units"],5)
        self.assertEqual(manifest["documents"][0]["revision"],ids[1])
        changed = self.request((2,))
        changed["files"][0]["bytes"] = encoded("Later source.".encode())
        self.apply(changed)
        self.assertEqual(self.call("source_export",episode=1,expected=1,glossary=True,script_version=self.script)["manifest"],manifest)
        with self.assertRaisesRegex(ValueError,"cửa sổ khác"):
            self.call("source_select",episode=1,expected=0,selection=dict(collection=self.collection,current=ids[1:3]))
        self.workspace.execute("catalog",dict(story_id="book",season=1,episodes=[dict(episode=2)]))
        with self.assertRaisesRegex(ValueError,"phạm vi"):
            self.call("source_select",episode=3,expected=0,selection=dict(collection=self.collection,current=ids[1:3]))
        with self.assertRaises(ValueError):
            self.call("source_export",episode=3)

    def test_export_requires_exact_displayed_selection_revision_across_windows(self):
        _,ids = self.apply(self.request())
        self.choose(ids[1:3])
        first = self.call("source_export",episode=1,expected=1)
        self.assertEqual(first["manifest"]["selection_revision"],1)
        self.choose(ids[1:3],[ids[0]])
        before = self.call("source_state",episode=1)
        for expectation in ({},{"expected":1},{"expected":None},{"expected":True},{"expected":2.0},{"expected":"2"}):
            with self.subTest(expectation=expectation),self.assertRaisesRegex(ValueError,"Tải lại thư viện nguồn"):
                self.call("source_export",episode=1,**expectation)
            self.assertEqual(self.call("source_state",episode=1),before)
        result = self.call("source_export",episode=1,expected=2)
        archive = zipfile.ZipFile(io.BytesIO(base64.b64decode(result["bytes"])))
        self.assertEqual(result["manifest"]["selection_revision"],2)
        self.assertIn("history.txt",archive.namelist())
        self.assertEqual([d["revision"] for d in result["manifest"]["documents"]],ids[1:3]+ids[:1])
        self.assertEqual(json.loads(self.workspace.execute("library",{})[0]["production"])["version"],self.script)

    def test_reference_episode_scope_enforced_and_legacy_records_classified_without_rewrites(self):
        _,ids = self.apply(self.request())
        def link(revision,episode=1,version=None):
            read = self.call("source_read",collection=self.collection,revision=revision)
            return dict(episode=episode,collection=self.collection,revision=revision,
                        script_version=version or self.script,section="B1",passage=read["passages"][0]["id"],notes="Manual")
        for identity,scope in ((ids[0],"historical"),(ids[1],"current"),(ids[2],"current")):
            with self.subTest(scope=scope):
                self.assertEqual(self.call("source_link",**link(identity))["scope"],scope)
        self.assertEqual([r["scope"] for r in self.call("source_links",episode=1)],["historical","current","current"])
        with self.assertRaisesRegex(ValueError,"tương lai"):
            self.call("source_link",**link(ids[3]))
        self.workspace.execute("catalog",dict(story_id="book",season=1,episodes=[dict(episode=2)]))
        unscoped = self.workspace.execute("import",dict(episode=3,parent=None,filename="Unknown.txt",kind="external",bytes=encoded(b"Unknown scope")))["version"]
        with self.assertRaisesRegex(ValueError,"chưa xác minh"):
            self.call("source_link",**link(ids[0],3,unscoped))
        # Retain pre-fix future and unspecified-range records for review.
        for request in (link(ids[3]),link(ids[0],3,unscoped)):
            read = self.call("source_read",collection=self.collection,revision=request["revision"])
            with closing(sqlite3.connect(self.path)) as db,db:
                db.execute("""INSERT INTO source_links(episode,script_version,section,revision,passage,locator,notes)
                    VALUES(?,?,?,?,?,?,?)""",(request["episode"],request["script_version"],"B1",request["revision"],
                    request["passage"],sources.packed(read["passages"][0]["reference"]).decode(),"Legacy"))
        with closing(sqlite3.connect(self.path)) as db:
            before = db.execute("SELECT * FROM source_links ORDER BY id").fetchall()
        self.assertEqual(self.call("source_links",episode=1)[-1]["scope"],"future")
        self.assertEqual(self.call("source_links",episode=3)[0]["scope"],"unverified")
        self.assertEqual(self.call("source_links",episode=1)[-1]["status"],"resolved")
        with closing(sqlite3.connect(self.path)) as db:
            self.assertEqual(db.execute("SELECT * FROM source_links ORDER BY id").fetchall(),before)
        for chapters in ("","unknown"):
            self.assertEqual(sources.reference_scope({"chapters":chapters},2),"unverified")
        self.assertEqual(sources.reference_scope({"chapters":"2–3"},None),"unverified")
