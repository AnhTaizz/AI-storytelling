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
import release_verify
from tools.script_workspace import intelligence_context as context, workbench


class ContextTests(unittest.TestCase):
    def setUp(self):self.f=MemoryFixture(self);self.w=self.f.w;self.ids=[self.f.imported(n) for n in range(1,5)]

    def request(self,**extra):
        return self.f.selection(self.ids,query="Minh chiếc ô",include_current=True,expected=1,owner_reviewed=True,notes="Owner notes",**extra)

    def create(self,req=None):
        req=req or self.request();p=self.w.execute("intelligence_context_preview",req)
        return self.w.execute("intelligence_context_create",dict(**req,token=p["token"],confirm=True))

    def counts(self):
        with closing(sqlite3.connect(self.f.path)) as db:
            return (db.execute("SELECT count(*) FROM memory_contexts").fetchone()[0],
                    db.execute("SELECT count(*) FROM workbench_artifacts WHERE kind='run'").fetchone()[0])

    def task(self,saved,**extra):
        return dict(story="book",episode=1,id=saved["id"],cutoff=3,expected=1,template="builtin-direct-v1",
                    committed_package=dict(id=saved["id"],sha256=saved["sha256"]),**extra)

    def test_current_and_historical_revision_conflicts_reject_without_package_or_run_writes(self):
        for chapter,variant in ((2,"text"),(1,"text"),(2,"layout")):
            with self.subTest(chapter=chapter,variant=variant):
                fixture=MemoryFixture(self);w=fixture.w
                ids=[fixture.imported(n) for n in range(1,4)]
                req=fixture.selection(ids,query="Minh",include_current=True,expected=1,owner_reviewed=True)
                preview=w.execute("intelligence_context_preview",req)
                saved=w.execute("intelligence_context_create",dict(**req,token=preview["token"],confirm=True))
                task=self.task(saved);task_preview=w.execute("intelligence_task_preview",task)
                original=w.execute("intelligence_context_download",dict(story="book",id=saved["id"],cutoff=3))
                source=dict(story="book",collection=fixture.collection,layout="keep",files=[dict(path=f"chapter_{chapter}.txt",order=chapter,
                    bytes=base64.b64encode(f"New revision chapter {chapter}\n\nSOURCE ONLY SECRET {chapter}.".encode()).decode())])
                if variant=="layout":
                    original_source=w.execute("source_original",dict(story="book",collection=fixture.collection,revision=fixture.revisions[chapter-1]))
                    source["layout"]="lines";source["files"][0]["bytes"]=original_source["bytes"]
                p=w.execute("source_preview",source);revision=w.execute("source_apply",dict(**source,token=p["token"]))["revisions"][0]
                self.assertNotEqual(revision,fixture.revisions[chapter-1])
                if variant=="layout":self.assertEqual(w.execute("source_original",dict(story="book",collection=fixture.collection,revision=revision))["sha256"],original_source["sha256"])
                selected=fixture.revisions[:3];selected[chapter-1]=revision
                w.execute("source_select",dict(story="book",episode=1,expected=1,selection=dict(collection=fixture.collection,current=selected[1:],history=selected[:1])))
                newer={**req,"expected":2}
                with closing(sqlite3.connect(fixture.path)) as db:
                    counts=lambda:(db.execute("SELECT count(*) FROM memory_contexts").fetchone()[0],db.execute("SELECT count(*) FROM workbench_artifacts WHERE kind='run'").fetchone()[0])
                    before=counts()
                    error=f"chương {chapter}.*#{fixture.revisions[chapter-1]}.*#{revision}"
                    for action,data in (("intelligence_context_preview",newer),("intelligence_context_create",dict(**newer,token=preview["token"],confirm=True)),
                                        ("intelligence_task_preview",{**task,"expected":2}),("intelligence_task_create",{**task,"expected":2,"token":task_preview["token"],"confirm":True})):
                        with self.subTest(action=action),self.assertRaisesRegex(ValueError,error):w.execute(action,data)
                    self.assertEqual(counts(),before)
                self.assertEqual(w.execute("intelligence_context_download",dict(story="book",id=saved["id"],cutoff=3)),original)
                self.assertTrue(w.execute("intelligence_views",fixture.selection(ids))["items"])
                standalone={**newer,"include_current":False}
                self.assertTrue(w.execute("intelligence_context_preview",standalone)["payload"])
                # Simulate a pre-fix v1 package that already mixed the revisions.
                with patch.object(context,"reconcile_sources"):
                    p=w.execute("intelligence_context_preview",newer)
                    legacy=w.execute("intelligence_context_create",dict(**newer,token=p["token"],confirm=True))
                legacy_task={**self.task(legacy),"expected":2}
                with self.assertRaisesRegex(ValueError,error):w.execute("intelligence_task_create",dict(**legacy_task,token="old-reviewed-token",confirm=True))
                self.assertEqual(w.execute("intelligence_context_download",dict(story="book",id=legacy["id"],cutoff=3))["sha256"],legacy["sha256"])
                with closing(sqlite3.connect(fixture.path)) as db:self.assertEqual(db.execute("SELECT count(*) FROM workbench_artifacts WHERE kind='run'").fetchone()[0],0)

    def test_same_revision_original_and_prepared_layouts_have_qualified_locators_and_compatible_tasks(self):
        collection=self.w.execute("source_collection",dict(story="book",title="Layout variants",language="vi"))["collection"]
        req=dict(story="book",collection=collection,layout="lines",files=[dict(path=f"chapter_{n}.txt",order=n,
            bytes=base64.b64encode(b"First line.\r\nSecond line.\r\n").decode()) for n in (1,2,3)])
        p=self.w.execute("source_preview",req);revisions=self.w.execute("source_apply",dict(**req,token=p["token"]))["revisions"]
        self.w.execute("source_select",dict(story="book",episode=1,expected=1,selection=dict(collection=collection,current=revisions[1:],history=revisions[:1])))
        for representation in ("original","prepared"):
            with self.subTest(representation=representation):
                files=[]
                for n,revision in enumerate(revisions,1):
                    source=self.w.execute("source_read",dict(story="book",collection=collection,revision=revision))
                    b=brief(n)
                    for item in [*b["events"],*b["relationships"],*b["characters"][0]["facts"]]:item.update(evidence=[f"{n}."+("1" if representation=="original" else "2")],quote="Second line.")
                    value=dict(format="story_memory/v0",chapter_order=n,source_version=source[representation+"_sha256"],producer="synthetic",brief_fingerprint="layout-test",brief=b)
                    files.append(dict(filename=f"{representation}_{n}.json",bytes=base64.b64encode(json.dumps(value).encode()).decode(),revision=revision,representation=representation))
                req=dict(story="book",collection=collection,files=files);p=self.w.execute("intelligence_import_preview",req)
                ids=self.w.execute("intelligence_import_apply",dict(**req,token=p["token"],confirm=True))["artifacts"]
                req=dict(story="book",collection=collection,episode=1,artifacts=ids,cutoff=3,query="Minh",expected=2,include_current=True,owner_reviewed=True)
                preview=self.w.execute("intelligence_context_preview",req);payload=preview["payload"]
                passage=next(p for p in payload["retrieval"]["evidence"] if p["binding"]["chapter"]==2)
                selected=next(p for p in payload["current_source_locators"] if p["chapter"]==2 and p["label"]==passage["label"])
                self.assertEqual(passage["locator"]["revision"],selected["revision"])
                if representation=="original":
                    self.assertNotEqual(passage["locator"]["source_version"],selected["source_version"])
                    self.assertNotEqual(passage["id"],selected["id"])
                    self.assertIn("Second line.",passage["text"])
                    self.assertIn("[2.1] First line.",payload["current_episode_source"]["files"]["current.txt"])
                    prepared=self.w.execute("source_read",dict(story="book",collection=collection,revision=revisions[1]))
                    same_label=next(p for p in prepared["passages"] if p["label"]==passage["label"])
                    self.assertNotEqual(same_label["text"],passage["text"])
                else:self.assertEqual(passage["id"],selected["id"])
                saved=self.w.execute("intelligence_context_create",dict(**req,token=preview["token"],confirm=True))
                task={**self.task(saved),"expected":2};p=self.w.execute("intelligence_task_preview",task)
                before=self.counts()
                for committed in (None,dict(id="another-package",sha256=saved["sha256"]),dict(id=saved["id"],sha256="0"*64)):
                    with self.subTest(committed=committed),self.assertRaises(ValueError):self.w.execute("intelligence_task_create",{**task,"committed_package":committed,"token":p["token"],"confirm":True})
                self.assertEqual(self.counts(),before)
                run=self.w.execute("intelligence_task_create",dict(**task,token=p["token"],confirm=True))
                self.assertEqual(run["payload"]["memory_evidence_binding"]["sha256"],saved["sha256"])
                if representation=="original":
                    inspect=context.inspect
                    def legacy_inspect(db,data):
                        result=inspect(db,data);result.pop("locator_policy")
                        for evidence in result["evidence"]:evidence["id"]=evidence.pop("label");evidence.pop("locator")
                        for item in result["results"]:item["evidence"]=item.pop("evidence_labels")
                        for item in result["omitted"]:item["id"]=item.pop("label");item.pop("locator")
                        return result
                    with patch.object(context,"inspect",side_effect=legacy_inspect):
                        legacy_request={**req,"max_passages":1}
                        p=self.w.execute("intelligence_context_preview",legacy_request)
                        legacy=self.w.execute("intelligence_context_create",dict(**legacy_request,token=p["token"],confirm=True))
                    data=dict(story="book",id=legacy["id"],cutoff=3)
                    original=self.w.execute("intelligence_context_download",data)
                    task={**self.task(legacy),"expected":2};p=self.w.execute("intelligence_task_preview",task)
                    self.assertTrue(all(e["id"].startswith("source:") and e["locator"]["representation"]=="original" for e in p["snapshot"]["memory_evidence_binding"]["retrieval"]["evidence"]))
                    self.assertTrue(p["snapshot"]["memory_evidence_binding"]["retrieval"]["omitted"])
                    self.assertTrue(all(e["id"].startswith("source:") for e in p["snapshot"]["memory_evidence_binding"]["retrieval"]["omitted"]))
                    self.w.execute("intelligence_task_create",dict(**task,token=p["token"],confirm=True))
                    self.assertEqual(self.w.execute("intelligence_context_download",data),original)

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

    def test_overlapping_document_identity_mismatch_fails_closed(self):
        request=self.request()
        original=self.w.execute("intelligence_context_preview",request)["payload"]["current_episode_source"]
        before=self.counts()
        for change in ("document","chapter"):
            with self.subTest(change=change):
                current=copy.deepcopy(original)
                document=next(d for d in current["manifest"]["documents"] if d["chapter"]==1)
                if change=="document":document["document_id"]="incompatible-document"
                else:document["chapter"]=99
                with patch.object(workbench,"context",return_value=current),self.assertRaisesRegex(ValueError,"Xung đột chương 1"):
                    self.w.execute("intelligence_context_create",dict(**request,token="old-token",confirm=True))
        self.assertEqual(self.counts(),before)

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
        task=dict(story="book",episode=1,id=saved["id"],committed_package=dict(id=saved["id"],sha256=saved["sha256"]),cutoff=3,template="builtin-direct-v1",expected=1)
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
        with self.assertRaises(ValueError):self.w.execute("intelligence_task_preview",dict(story="book",episode=1,id=saved["id"],committed_package=dict(id=saved["id"],sha256=saved["sha256"]),cutoff=3,expected=1,template="builtin-direct-v1"))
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

    def test_optional_evidence_task_omits_forced_history_separates_audit_and_estimates_tokens(self):
        saved=self.create()
        original_archive=self.w.execute("intelligence_context_download",dict(story="book",id=saved["id"],cutoff=3))
        task=self.task(saved)
        preview=self.w.execute("intelligence_task_preview",task)
        snap=preview["snapshot"]
        # Full history is NOT forced by default when attaching optional evidence.
        self.assertNotIn("history.txt",snap["context"]["files"])
        self.assertIn('"history": ""',snap["prompt"])
        self.assertNotIn("[1.1]",snap["prompt"])
        self.assertIn("SOURCE ONLY SECRET 2",snap["prompt"])
        # Compact generation evidence is appended to prompt; full audit stays in memory_evidence_binding.
        self.assertEqual(snap["generation_evidence"]["format"],"STUDIO_COMPACT_EVIDENCE/v1")
        self.assertIn("STUDIO_COMPACT_EVIDENCE/v1",snap["prompt"])
        self.assertNotIn("current_source_locators",snap["prompt"])
        self.assertNotIn("corpus_snapshot",snap["prompt"])
        binding=snap["memory_evidence_binding"]
        self.assertTrue(binding["audit_provenance_separated"])
        self.assertFalse(binding["full_history_included"])
        self.assertTrue(binding["observed"]["memories"])
        self.assertTrue(binding["current_source_locators"])
        # Clearly labeled token estimate is present on preview.
        est=snap["token_estimate"]
        self.assertTrue(est["approximate"])
        self.assertFalse(est["provider_verified"])
        self.assertGreater(est["prompt"]["estimated_tokens"],0)
        self.assertEqual(est["components"]["history_source"]["estimated_tokens"],0)
        self.assertGreater(est["components"]["supplemental_evidence"]["estimated_tokens"],0)
        # Explicit opt-in history=True still works and increases the prompt estimate.
        opt_in=self.w.execute("intelligence_task_preview",{**task,"history":True})["snapshot"]
        self.assertIn("history.txt",opt_in["context"]["files"])
        self.assertIn("[1.1]",opt_in["prompt"])
        self.assertTrue(opt_in["memory_evidence_binding"]["full_history_included"])
        self.assertGreater(opt_in["token_estimate"]["components"]["history_source"]["estimated_tokens"],0)
        # Saved evidence package remains byte-identical and immutable.
        run=self.w.execute("intelligence_task_create",dict(**task,token=preview["token"],confirm=True))
        self.assertEqual(run["payload"]["generation_evidence"]["package_sha256"],saved["sha256"])
        self.assertEqual(self.w.execute("intelligence_context_download",dict(story="book",id=saved["id"],cutoff=3)),original_archive)

    def test_release_verify_context_audit_supports_p1_legacy_and_rejects_malformed(self):
        saved=self.create()
        task=self.task(saved)
        preview=self.w.execute("intelligence_task_preview",task)
        run=self.w.execute("intelligence_task_create",dict(**task,token=preview["token"],confirm=True))
        with closing(sqlite3.connect(self.f.path)) as db:
            p1_audit=release_verify.context_audit(db)
        self.assertEqual(p1_audit["snapshot_mode"],"p1_compact")
        self.assertTrue(p1_audit["audit_provenance_separated"])
        self.assertFalse(p1_audit["full_history_included"])
        self.assertEqual(p1_audit["historical_full_source_text"]["utf8_bytes"],0)
        self.assertEqual(p1_audit["generation_evidence_sha256"],run["payload"]["memory_evidence_binding"]["generation_evidence_sha256"])
        self.assertIsNotNone(p1_audit["token_estimate"])
        self.assertTrue(p1_audit["token_estimate"]["approximate"])
        self.assertFalse(p1_audit["token_estimate"]["provider_verified"])
        # Build a strict legacy pre-P1 snapshot in an isolated in-memory copy without mutating saved artifacts.
        def audit_payload(payload):
            raw=workbench.packed(payload)
            digest=workbench.sha(raw)
            with closing(sqlite3.connect(":memory:")) as mem, closing(sqlite3.connect(self.f.path)) as src:
                src.backup(mem)
                for (trigger,) in mem.execute("SELECT name FROM sqlite_master WHERE type='trigger' AND tbl_name='workbench_artifacts'").fetchall():
                    mem.execute(f'DROP TRIGGER "{trigger}"')
                mem.execute("DELETE FROM workbench_artifacts WHERE kind='run'")
                mem.execute("INSERT INTO workbench_artifacts(id,story,episode,kind,parent,payload,original,sha256) VALUES(?,?,?,?,?,?,?,?)",
                    ("0"*32,"book",1,"run",None,raw.decode(),None,digest))
                return release_verify.context_audit(mem)
        legacy=copy.deepcopy(run["payload"])
        legacy.pop("generation_evidence")
        legacy.pop("token_estimate")
        legacy_binding=legacy["memory_evidence_binding"]
        for k in ("audit_provenance_separated","full_history_included","generation_evidence_sha256"):
            legacy_binding.pop(k)
        base_prompt=legacy["prompt"].split(release_verify.COMPACT_EVIDENCE_MARKER)[0]
        legacy["prompt"]=base_prompt+release_verify.LEGACY_EVIDENCE_MARKER+workbench.packed(legacy_binding).decode()+"\n"
        legacy["prompt_sha256"]=workbench.sha(legacy["prompt"].encode())
        legacy_audit=audit_payload(legacy)
        self.assertEqual(legacy_audit["snapshot_mode"],"legacy_full")
        self.assertFalse(legacy_audit["audit_provenance_separated"])
        self.assertIsNone(legacy_audit["token_estimate"])
        # Malformed snapshots must fail closed rather than falling back permissively.
        bad_cases=[]
        half=copy.deepcopy(run["payload"]);half["memory_evidence_binding"].pop("audit_provenance_separated")
        bad_cases.append(("half_migrated",half))
        bad_hash=copy.deepcopy(run["payload"]);bad_hash["memory_evidence_binding"]["generation_evidence_sha256"]="0"*64
        bad_cases.append(("bad_compact_hash",bad_hash))
        wrong_marker=copy.deepcopy(run["payload"])
        wrong_marker["prompt"]=wrong_marker["prompt"].replace(release_verify.COMPACT_EVIDENCE_MARKER,release_verify.LEGACY_EVIDENCE_MARKER,1)
        bad_cases.append(("wrong_marker",wrong_marker))
        leaked=copy.deepcopy(run["payload"]);leaked["generation_evidence"]["observed"]={}
        leaked_raw=workbench.packed(leaked["generation_evidence"])
        leaked["memory_evidence_binding"]["generation_evidence_sha256"]=workbench.sha(leaked_raw)
        leaked["prompt"]=leaked["prompt"].split(release_verify.COMPACT_EVIDENCE_MARKER)[0]+release_verify.COMPACT_EVIDENCE_MARKER+leaked_raw.decode()+"\n"
        bad_cases.append(("leaked_audit_field",leaked))
        bad_legacy=copy.deepcopy(legacy);bad_legacy["prompt"]=bad_legacy["prompt"]+"tampered"
        bad_cases.append(("legacy_tampered_prompt",bad_legacy))
        for name,bad_payload in bad_cases:
            with self.subTest(malformed=name),self.assertRaises(AssertionError):
                audit_payload(bad_payload)
