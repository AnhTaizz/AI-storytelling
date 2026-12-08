import base64
import copy
import io
import json
import sqlite3
import subprocess
import sys
import tempfile
import unittest
import unicodedata
import zipfile
from contextlib import closing
from pathlib import Path

from tools.script_workspace import handoff
from tools.script_workspace.workspace import Workspace


def encoded(raw):
    return base64.b64encode(raw).decode()


def archive(content):
    stream=io.BytesIO()
    with zipfile.ZipFile(stream,"w") as z:
        for name,value in content.items():z.writestr(name,value)
    return stream.getvalue()


def rehashed(content):
    manifest=json.loads(content["manifest.json"])
    if "pronunciation.json" in content:
        manifest["pronunciation_rules_fingerprint"]=handoff.digest(json.loads(content["pronunciation.json"])["rules"])
    manifest["files"]={n:dict(sha256=handoff.sha(value),bytes=len(value)) for n,value in content.items() if n!="manifest.json"}
    content["manifest.json"]=handoff.packed(manifest)
    return archive(content)


class HandoffTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name)/"library.sqlite3"
        self.workspace = Workspace(self.path,create=True)
        for story in ("book","other"):
            self.workspace.execute("catalog",dict(story_id=story,episodes=[dict(episode=1,chapters=[2,3]),dict(episode=2)]))
        self.script = dict(title_idea="Ngày mưa",sections=[dict(beat_id="B1",text="  Lâm Uyển Nhi.\r\n"),
                                                          dict(beat_id="B2",text="\nĐèn sáng. 😀  ")])
        self.pin = self.workspace.execute("import",dict(episode=1,parent=None,filename="Script.json",kind="external",
                         bytes=encoded(json.dumps(self.script,ensure_ascii=False).encode())))["version"]
        self.workspace.execute("production",dict(episode=1,version=self.pin,review="done",notes="Private production notes"))
        for revision,c in enumerate([
            dict(display="Lâm Uyển Nhi",first_chapter=1,known_through=3,aliases=["Shared"],references=[{"chapter":3,"path":"C:\\private-owner\\book.txt"}],
                 pronunciation=dict(hint="Lâm Uyển Ny",aliases=["Shared"],confirmed=True)),
            dict(display="Unconfirmed identity",aliases=["Shared"],first_chapter=1,known_through=3),
            dict(display="Future character",first_chapter=9,known_through=9,pronunciation=dict(hint="Future hint",confirmed=True))]):
            self.call("character_save",revision=revision,character=c)
        self.collection = self.call("source_collection",title="Local text",language="ja",reference="C:\\private-owner\\book.txt")["collection"]
        request = dict(collection=self.collection,layout="keep",files=[dict(path=f"chapter_{n}.txt",order=n,
            bytes=encoded(f"第{n}章\n\nSOURCE ONLY SECRET {n}.".encode())) for n in range(1,5)])
        preview = self.call("source_preview",**request)
        self.revisions = self.call("source_apply",**request,token=preview["token"])["revisions"]
        self.select()
        for revision,section in ((self.revisions[1],"B1"),(self.revisions[0],"B2")):
            read = self.call("source_read",collection=self.collection,revision=revision)
            self.call("source_link",collection=self.collection,revision=revision,script_version=self.pin,section=section,passage=read["passages"][1]["id"])

    def call(self,action,**data):
        return self.workspace.execute(action,dict(story="book",episode=1,**data))

    def select(self):
        state = self.call("source_state")
        self.call("source_select",expected=state["selection_revision"],selection=dict(collection=self.collection,
            current=self.revisions[1:3],history=self.revisions[:1]))

    def preview(self,**data):
        return self.call("handoff_preview",mode="selected_references",**data)

    def create(self,**data):
        request = dict(mode="selected_references",**data)
        preview = self.call("handoff_preview",**request)
        return self.call("handoff_create",**request,token=preview["token"],confirm=True)

    def download(self,identity):
        return base64.b64decode(self.call("handoff_download",id=identity)["bytes"])

    def test_exact_pinned_script_unicode_dictionary_scope_privacy_and_round_trip(self):
        latest = self.workspace.execute("edit",dict(episode=1,parent=self.pin,texts=["New draft.","Other narration."]))["version"]
        preview = self.preview(glossary=True,wpm=180)
        self.assertEqual(preview["manifest"]["script_version"],self.pin)
        self.assertNotEqual(latest,self.pin)
        self.assertEqual(preview["script"],self.script)
        self.assertEqual(preview["manifest"]["manual_review"],"done")
        created = self.create(glossary=True,wpm=180)
        raw = self.download(created["id"])
        manifest = handoff.validate_package(raw)
        archive = zipfile.ZipFile(io.BytesIO(raw))
        self.assertEqual(set(archive.namelist()),handoff.FILES)
        self.assertEqual(archive.read("narration.txt"),"\n\n".join(s["text"] for s in self.script["sections"]).encode())
        self.assertEqual(json.loads(archive.read("script.json")),self.script)
        dictionary = json.loads(archive.read("pronunciation.json"))
        self.assertEqual(dictionary["entries"],[dict(source="Lâm Uyển Nhi",target="Lâm Uyển Ny")])
        self.assertNotIn("Shared",[e["source"] for e in dictionary["entries"]])
        self.assertNotIn(b"Future hint",archive.read("pronunciation.json"))
        refs = json.loads(archive.read("references.json"))
        self.assertEqual([r["section_id"] for r in refs["current"]],["B1"])
        self.assertEqual([r["section_id"] for r in refs["historical"]],["B2"])
        for name,entry in manifest["files"].items():
            self.assertEqual(entry,dict(sha256=handoff.sha(archive.read(name)),bytes=len(archive.read(name))))
        exported = b"\n".join(archive.read(n) for n in archive.namelist())
        self.assertNotIn(b"SOURCE ONLY SECRET",exported)
        self.assertNotIn(b"private-owner",exported)
        self.assertNotIn(b"Private production notes",exported)
        self.assertEqual(manifest["formal_m1_m9_gate"],"not_evaluated_by_workspace")

    def test_confirmation_stale_inputs_and_new_draft_does_not_replace_pin(self):
        preview = self.preview()
        for confirm in (None,False,1):
            with self.subTest(confirm=confirm),self.assertRaisesRegex(ValueError,"xác nhận rõ"):
                self.call("handoff_create",mode="selected_references",token=preview["token"],confirm=confirm)
        self.workspace.execute("edit",dict(episode=1,parent=self.pin,texts=["Draft after preview.","Still draft."]))
        result = self.call("handoff_create",mode="selected_references",token=preview["token"],confirm=True)
        self.assertEqual(result["script_version"],self.pin)
        for change in ("source","dictionary","production","options","reference"):
            preview = self.preview()
            if change=="source":
                self.select()
            elif change=="dictionary":
                state=self.call("characters");character=state["characters"][0]
                character["pronunciation"]["hint"]="New owner hint"
                self.call("character_save",revision=state["revision"],character=character)
            elif change=="production":
                self.workspace.execute("production",dict(episode=1,expected_version=self.pin,version=self.pin,review="doing"))
            elif change=="reference":
                with closing(sqlite3.connect(self.path)) as db,db:
                    db.execute("DELETE FROM source_links WHERE section='B2'")
            with self.subTest(change=change),self.assertRaisesRegex(ValueError,"đã đổi"):
                self.call("handoff_create",mode="selected_references",token=preview["token"],confirm=True,wpm=180 if change=="options" else 220)
        latest=self.workspace.execute("history",dict(episode=1))[0]["id"]
        preview = self.preview()
        self.workspace.execute("production",dict(episode=1,expected_version=self.pin,replace_from=self.pin,
            confirm_replace=True,version=latest))
        with self.assertRaisesRegex(ValueError,"đã đổi"):
            self.call("handoff_create",mode="selected_references",token=preview["token"],confirm=True)
        self.assertEqual(len(self.call("handoff_history")),1)

    def test_history_redownload_immutable_and_change_indicators_after_edits(self):
        created=self.create();before=self.download(created["id"])
        self.select()
        state=self.call("characters");c=state["characters"][0];c["pronunciation"]["hint"]="Later hint"
        self.call("character_save",revision=state["revision"],character=c)
        latest=self.workspace.execute("edit",dict(episode=1,parent=self.pin,texts=["New.","Draft."]))["version"]
        entry=self.call("handoff_history")[0]
        self.assertTrue(entry["changes"]["newer_draft"])
        self.assertFalse(entry["changes"]["production_pin"])
        self.assertTrue(entry["changes"]["source_selection"])
        self.assertTrue(entry["changes"]["pronunciation_rules"])
        self.workspace.execute("production",dict(episode=1,expected_version=self.pin,replace_from=self.pin,confirm_replace=True,version=latest))
        self.assertTrue(self.call("handoff_history")[0]["changes"]["production_pin"])
        self.assertEqual(self.download(created["id"]),before)
        self.workspace=Workspace(self.path)
        self.assertEqual(self.download(created["id"]),before)
        for sql in ("UPDATE handoffs SET archive=x'00'","DELETE FROM handoffs"):
            with self.subTest(sql=sql),closing(sqlite3.connect(self.path)) as db,self.assertRaises(sqlite3.IntegrityError):
                db.execute(sql)
        with self.assertRaises(ValueError):
            self.workspace.execute("handoff_download",dict(story="other",episode=3,id=created["id"]))
        with self.assertRaises(ValueError):
            self.call("handoff_download",id="missing")

    def test_manual_unverified_unknown_scope_missing_pin_and_reference_exclusions(self):
        unknown=self.workspace.execute("import",dict(episode=2,parent=None,kind="external",filename="Unknown.txt",bytes=encoded(b"Manual unknown range")))["version"]
        with self.assertRaisesRegex(ValueError,"bản sản xuất"):
            self.workspace.execute("handoff_preview",dict(story="book",episode=2))
        self.workspace.execute("production",dict(episode=2,version=unknown))
        preview=self.workspace.execute("handoff_preview",dict(story="book",episode=2))
        self.assertIn("NGUỒN CHƯA XÁC MINH"," ".join(preview["warnings"]))
        result=self.workspace.execute("handoff_create",dict(story="book",episode=2,token=preview["token"],confirm=True))
        raw=base64.b64decode(self.workspace.execute("handoff_download",dict(story="book",episode=2,id=result["id"]))["bytes"])
        self.assertEqual(set(zipfile.ZipFile(io.BytesIO(raw)).namelist()),{"narration.txt","script.json","manifest.json"})
        for mode in ("selected_references","unknown"):
            with self.subTest(mode=mode),self.assertRaises(ValueError):
                self.workspace.execute("handoff_preview",dict(story="book",episode=2,mode=mode))
        with self.assertRaises(ValueError):
            self.workspace.execute("handoff_preview",dict(story="book",episode=2,glossary=True))
        # Preserve legacy future/unresolved records but never package them as evidence.
        read=self.call("source_read",collection=self.collection,revision=self.revisions[3])
        with closing(sqlite3.connect(self.path)) as db,db:
            db.execute("UPDATE source_links SET locator='{}' WHERE section='B2'")
            db.execute("INSERT INTO source_links(episode,script_version,section,revision,passage,locator,notes) VALUES(1,?,'B1',?,?,?,'legacy')",
                (self.pin,self.revisions[3],read["passages"][0]["id"],handoff.packed(read["passages"][0]["reference"]).decode()))
        preview=self.preview()
        self.assertEqual(preview["manifest"]["verification"]["excluded_references"]["future"],1)
        self.assertEqual(preview["manifest"]["verification"]["excluded_references"]["unresolved"],1)
        archive=zipfile.ZipFile(io.BytesIO(self.download(self.create()["id"])))
        refs=json.loads(archive.read("references.json"))
        self.assertEqual(refs["historical"],[])
        self.assertEqual(len(refs["current"]),1)

    def test_validation_rejects_paths_hashes_versions_identity_scope_and_text_changes(self):
        raw=self.download(self.create()["id"])
        original={n:zipfile.ZipFile(io.BytesIO(raw)).read(n) for n in zipfile.ZipFile(io.BytesIO(raw)).namelist()}
        for issue in ("path","hash","version","pin","text","section_order","reference_identity","future","dictionary","span","coverage","consumer"):
            content=copy.deepcopy(original);m=json.loads(content["manifest.json"])
            if issue=="path":content["../private.txt"]=b"bad"
            elif issue=="hash":content["narration.txt"]+=b"changed"
            elif issue=="version":m["format"]="STORYTELLING_HANDOFF/v99"
            elif issue=="pin":m["production_version"]+=1
            elif issue=="text":content["narration.txt"]=content["narration.txt"].strip()
            elif issue=="section_order":m["section_ids"].reverse()
            elif issue=="future":m["source_revisions"][0]["chapter"]=4
            elif issue=="reference_identity":
                refs=json.loads(content["references.json"]);refs["story_id"]="other";content["references.json"]=handoff.packed(refs)
            elif issue=="dictionary":
                p=json.loads(content["pronunciation.json"]);p["entries"][0]["target"]="Changed";content["pronunciation.json"]=handoff.packed(p)
            elif issue=="span":
                refs=json.loads(content["references.json"]);refs["current"][0]["passage_ref"]["relative_char_end_exclusive"]+=1
                content["references.json"]=handoff.packed(refs)
            elif issue=="coverage":m["verification"]["uncovered_sections"]=["B1"]
            elif issue=="consumer":m["voice_studio"]["native_package_import"]=True
            if issue not in ("hash",):
                m["files"]={n:dict(sha256=handoff.sha(value),bytes=len(value)) for n,value in content.items() if n!="manifest.json"}
            content["manifest.json"]=handoff.packed(m)
            with self.subTest(issue=issue),self.assertRaises(ValueError):handoff.validate_package(archive(content))
        for raw_bad in (b"bad zip",b"x"*(handoff.MAX_ARCHIVE+1)):
            with self.subTest(size=len(raw_bad)),self.assertRaises(ValueError):handoff.validate_package(raw_bad)
        for text in ('{"x":1,"x":2}','{"x":NaN}'):
            with self.assertRaises(ValueError):handoff.read_json(text)

    def test_pronunciation_semantics_reject_rehashed_conflicts_and_allow_equivalent_identity_forms(self):
        raw=self.download(self.create()["id"])
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            original={n:z.read(n) for n in z.namelist()}
        for issue in ("other_identity","other_identity_same_target","other_target","alias_target","engine_target","empty_identity","empty_target","invalid_variants"):
            content=copy.deepcopy(original);p=json.loads(content["pronunciation.json"])
            p["conflicts"]=[]
            rule=copy.deepcopy(p["rules"][0])
            rule["name"]=unicodedata.normalize("NFD",rule["name"].upper())
            if issue.startswith("other_identity"):
                rule["character_id"]="b"*32
                if issue=="other_identity":rule["hint"]="Other identity hint"
            elif issue in ("other_target","alias_target"):
                rule["hint"]="Inconsistent target"
                if issue=="alias_target":rule["name"]="Separate alias"
            elif issue=="engine_target":rule["variants"]={"engine":"Different engine target"}
            elif issue=="empty_identity":rule["character_id"]=""
            elif issue=="empty_target":rule["hint"]="  "
            elif issue=="invalid_variants":rule["variants"]={"engine":None}
            rule["normalized_name"]=handoff.characters.key(rule["name"])
            p["rules"].append(rule)
            p["entries"]=[dict(source=r["name"],target=r["hint"]) for r in p["rules"]]
            content["pronunciation.json"]=handoff.packed(p)
            with self.subTest(issue=issue),self.assertRaisesRegex(ValueError,"phát âm"):
                handoff.validate_package(rehashed(content))
        # One owner may export several NFC/NFD/case/spacing forms with one target.
        content=copy.deepcopy(original);p=json.loads(content["pronunciation.json"])
        rule=copy.deepcopy(p["rules"][0]);rule["name"]=unicodedata.normalize("NFD","  "+rule["name"].upper()+"  ")
        rule["hint"]=unicodedata.normalize("NFD",rule["hint"])
        p["rules"].append(rule);p["entries"].append(dict(source=rule["name"],target=rule["hint"]))
        content["pronunciation.json"]=handoff.packed(p)
        self.assertEqual(handoff.validate_package(rehashed(content))["format"],handoff.FORMAT)
        self.assertEqual(handoff.validate_package(raw)["format"],handoff.FORMAT)

    def test_glossary_character_cutoffs_reject_rehashed_future_unknown_and_inconsistent_information(self):
        raw=self.download(self.create(glossary=True)["id"])
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            original={n:z.read(n) for n in z.namelist()}
        for issue in ("future_first","future_known","unknown_first","unknown_known","missing_first","missing_known",
                      "boolean_first","string_known","zero_first","inverted","future_reference","unknown_reference","unknown_import"):
            content=copy.deepcopy(original);g=json.loads(content["glossary.json"]);c=g["characters"][0]
            if issue=="future_first":c["first_chapter"]=4
            elif issue=="future_known":c["known_through"]=4
            elif issue=="unknown_first":c["first_chapter"]=None
            elif issue=="unknown_known":c["known_through"]=None
            elif issue=="missing_first":del c["first_chapter"]
            elif issue=="missing_known":del c["known_through"]
            elif issue=="boolean_first":c["first_chapter"]=True
            elif issue=="string_known":c["known_through"]="3"
            elif issue=="zero_first":c["first_chapter"]=0
            elif issue=="inverted":c.update(first_chapter=3,known_through=2)
            elif issue=="future_reference":c["source_refs"]=[dict(chapter_range=[1,4])]
            elif issue=="unknown_reference":c["source_refs"]=[dict(chapter=None)]
            elif issue=="unknown_import":c["import_sources"]=["unverifiable.json"]
            content["glossary.json"]=handoff.packed(g)
            with self.subTest(issue=issue),self.assertRaises(ValueError):
                handoff.validate_package(rehashed(content))
        content=copy.deepcopy(original);g=json.loads(content["glossary.json"])
        g["characters"][0].update(first_chapter=3,known_through=3,source_refs=[dict(chapter=3)])
        content["glossary.json"]=handoff.packed(g)
        self.assertEqual(handoff.validate_package(rehashed(content))["format"],handoff.FORMAT)
        self.assertEqual(handoff.validate_package(raw)["format"],handoff.FORMAT)

    def test_interrupted_creation_rolls_back_and_cli_validates_without_library(self):
        preview=self.preview()
        request=self.path.with_name("request.json")
        request.write_text(json.dumps(dict(story="book",episode=1,mode="selected_references",token=preview["token"],confirm=True)),encoding="utf8")
        code="""
import os,sqlite3,sys,json
from pathlib import Path
from tools.script_workspace.workspace import Workspace
original=sqlite3.connect
def connect(*args,**kwargs):
    db=original(*args,**kwargs)
    db.set_trace_callback(lambda sql: os._exit(7) if sql=='COMMIT' else None)
    return db
sqlite3.connect=connect
Workspace(Path(sys.argv[1])).execute('handoff_create',json.loads(Path(sys.argv[2]).read_text(encoding='utf8')))
"""
        result=subprocess.run([sys.executable,"-c",code,str(self.path),str(request)],capture_output=True)
        self.assertEqual(result.returncode,7,result.stderr)
        self.assertEqual(self.call("handoff_history"),[])
        created=self.create();raw=self.download(created["id"])
        path=self.path.with_name("handoff.zip");path.write_bytes(raw)
        result=subprocess.run([sys.executable,"-m","tools.script_workspace.handoff",str(path)],capture_output=True)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertTrue(json.loads(result.stdout)["valid"])
        path.write_bytes(b"invalid")
        self.assertEqual(subprocess.run([sys.executable,"-m","tools.script_workspace.handoff",str(path)],capture_output=True).returncode,2)

    def test_synthetic_interoperability_fixture_and_verified_consumer_field_mapping(self):
        folder=Path(__file__).with_name("fixtures")
        proposal=json.loads((folder/"voice-studio-consumer-proposal-v1.json").read_text(encoding="utf8"))
        self.assertFalse(proposal["native_package_importer"])
        self.assertFalse(proposal["tts_invoked"])
        self.assertEqual(proposal["reviewed_commit"],handoff.VOICE_REF)
        raw=(folder/proposal["fixture"]).read_bytes()
        manifest=handoff.validate_package(raw)
        archive=zipfile.ZipFile(io.BytesIO(raw))
        voice_text=archive.read(proposal["manual_text_input"]).decode("utf8",errors="strict")
        self.assertEqual(voice_text,handoff.narration(json.loads(archive.read("script.json"))))
        self.assertLessEqual(len(voice_text),proposal["max_script_characters"])
        self.assertLessEqual(len(archive.read("narration.txt")),proposal["max_text_file_bytes"])
        pronunciation=json.loads(archive.read(proposal["dictionary_file"]))
        self.assertEqual(proposal["dictionary_entry_fields"],["source","target"])
        self.assertTrue(all(set(entry)=={"source","target"} for entry in pronunciation["entries"]))
        self.assertEqual(manifest["voice_studio"]["reviewed_commit"],proposal["reviewed_commit"])
