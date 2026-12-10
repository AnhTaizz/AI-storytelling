import base64
import copy
import json
import hashlib
import io
import sqlite3
import unittest
import zipfile
from contextlib import closing
from unittest.mock import patch

import test_handoff as fixtures
from test_handoff import encoded
from tools.script_workspace import quality, quality_rules_v1 as rules, workbench
from tools.script_workspace.workspace import Workspace


class QualityTests(unittest.TestCase):
    def setUp(self):
        fixture=fixtures.HandoffTests();fixture.setUp();self.addCleanup(fixture.doCleanups)
        self.w,self.path,self.pin,self.collection,self.revisions=fixture.workspace,fixture.path,fixture.pin,fixture.collection,fixture.revisions
        self.data=dict(story="book",episode=1)

    def request(self,**extra):
        return dict({**self.data,"target":dict(kind="editorial",id=self.pin),"expected":1,"use_saved_context":True,"config":{}},**extra)

    def create(self,request=None):
        req=request or self.request();p=self.w.execute("quality_preview",req)
        return self.w.execute("quality_create",dict(**req,token=p["token"],confirm=True))

    def save(self,report,issues=None,semantic=None):
        return self.w.execute("quality_review",dict(**self.data,report=report["id"],revision=report["review"]["revision"],issues=issues or {},semantic=semantic or {}))

    def test_exact_input_history_stale_preview_immutable_reports_and_pins(self):
        req=self.request();preview=self.w.execute("quality_preview",req)
        head=self.w.execute("edit",dict(episode=1,parent=self.pin,texts=["A changed draft.","Other narration."]))["version"]
        with self.assertRaises(ValueError):self.w.execute("quality_create",dict(**req,token=preview["token"],confirm=True))
        old=self.create()
        self.assertEqual(old["payload"]["target"]["id"],self.pin)
        finding=old["payload"]["findings"][0]["id"]
        saved=self.save(old,{finding:dict(status="fixed",observations="Recorded against old version")})
        current=self.create(self.request(target=dict(kind="editorial",id=head)))
        self.assertEqual(current["review"]["issues"],{})
        comparison=self.w.execute("quality_compare",dict(**self.data,report=old["id"],other=current["id"]))
        self.assertTrue(all(m["current_status"]=="unresolved" for m in comparison["matches"]))
        self.w.execute("edit",dict(episode=1,parent=head,texts=["Next narration.","Other narration."]))
        reread=self.w.execute("quality_read",dict(**self.data,report=old["id"]))
        self.assertTrue(reread["stale"]["head"])
        self.assertEqual(reread["payload"],old["payload"])
        self.assertEqual(reread["review"],saved["review"])
        self.assertEqual(json.loads(self.w.execute("library",{})[0]["production"])["version"],self.pin)
        with closing(sqlite3.connect(self.path)) as db:
            for sql in ("UPDATE quality_reports SET payload='{}'","DELETE FROM quality_reports"):
                with self.subTest(sql=sql),self.assertRaises(sqlite3.IntegrityError):db.execute(sql)

    def test_exact_version_links_freshness_legacy_reports_and_immutable_evidence(self):
        head=self.w.execute("edit",dict(episode=1,parent=self.pin,texts=["A newer saved draft.","Other narration."]))["version"]
        old=self.create(self.request(target=dict(kind="editorial",id=head)));new=self.create()
        def read(report):return self.w.execute("quality_read",dict(**self.data,report=report["id"]))
        def raw(report):
            with closing(sqlite3.connect(self.path)) as db:return db.execute("SELECT payload,sha256 FROM quality_reports WHERE id=?",(report["id"],)).fetchone()
        original=raw(old);initial_state=old["payload"]["observed"]
        self.assertEqual(old["payload"]["metrics"]["linked_sections"],0)
        source=self.w.execute("source_read",dict(**self.data,collection=self.collection,revision=self.revisions[2]))
        link=dict(**self.data,collection=self.collection,revision=self.revisions[2],script_version=head,section="B2",passage=source["passages"][1]["id"])
        for notes in ("Added link", "Changed notes 😀"):
            with self.subTest(notes=notes):
                clean=self.create(self.request(target=dict(kind="editorial",id=head)));preview=self.w.execute("quality_critic_preview",dict(**self.data,report=clean["id"],template="builtin-review-v1"))
                self.w.execute("source_link",dict(**link,notes=notes))
                stale=read(clean)
                self.assertTrue(stale["stale"]["source_links_fingerprint"])
                self.assertFalse(any(v for k,v in stale["stale"].items() if k!="source_links_fingerprint"))
                self.assertFalse(read(new)["stale"]["source_links_fingerprint"])
                with self.assertRaises(ValueError):self.w.execute("quality_critic_create",dict(**self.data,report=clean["id"],template="builtin-review-v1",token=preview["token"],confirm=True))
                self.assertEqual(raw(old),original)
        fresh=self.create(self.request(target=dict(kind="editorial",id=head)))
        self.assertNotEqual(fresh["payload"]["observed"]["source_links_fingerprint"],initial_state["source_links_fingerprint"])
        self.assertEqual(fresh["payload"]["metrics"]["linked_sections"],1)
        self.assertIn("Changed notes 😀",json.dumps(fresh["payload"],ensure_ascii=False))
        with closing(sqlite3.connect(self.path)) as db,db:
            row=db.execute("SELECT id,locator FROM source_links WHERE script_version=? ORDER BY id LIMIT 1",(head,)).fetchone()
            db.execute("UPDATE source_links SET locator='{}' WHERE id=?",(row[0],))
        self.assertTrue(read(fresh)["stale"]["source_links_fingerprint"])
        broken=self.create(self.request(target=dict(kind="editorial",id=head)))
        self.assertTrue(any(f["rule"]=="source_reference" for f in broken["payload"]["findings"]))
        with closing(sqlite3.connect(self.path)) as db,db:db.execute("UPDATE source_links SET locator=? WHERE id=?",(row[1],row[0]))
        self.assertFalse(read(fresh)["stale"]["source_links_fingerprint"])
        # Simulate an immutable report from the reviewed version by inserting a new
        # legacy fixture; never update or delete an existing report to backfill it.
        payload=copy.deepcopy(fresh["payload"]);payload["observed"].pop("source_links_fingerprint")
        legacy=workbench.packed(payload)
        with closing(sqlite3.connect(self.path)) as db,db:
            db.execute("INSERT INTO quality_reports(id,story,episode,target_kind,target_id,payload,sha256) VALUES('legacy',?,?,?,?,?,?)",("book",1,"editorial",str(head),legacy.decode(),workbench.sha(legacy)))
        older=read(dict(id="legacy"))
        self.assertTrue(older["stale"]["source_links_fingerprint"])
        self.assertEqual(workbench.packed(older["payload"]),legacy)
        with self.assertRaises(ValueError):self.w.execute("quality_critic_preview",dict(**self.data,report="legacy",template="builtin-review-v1"))

    def test_critic_actual_export_inventory_near_limit_and_oversized_before_writes(self):
        for extent,valid in ((1380000,True),(1420000,False)):
            with self.subTest(extent=extent):
                col=self.w.execute("source_collection",dict(story="book",title=f"Large synthetic {extent}",language="vi"))["collection"]
                req=dict(story="book",collection=col,layout="keep",files=[dict(path=f"chapter_{n}.txt",order=n,bytes=encoded((str(n)+"A"*extent).encode())) for n in (2,3)])
                preview=self.w.execute("source_preview",req);ids=self.w.execute("source_apply",dict(**req,token=preview["token"]))["revisions"]
                state=self.w.execute("source_state",self.data)
                self.w.execute("source_select",dict(**self.data,expected=state["selection_revision"],selection=dict(collection=col,current=ids,history=[])))
                state=self.w.execute("source_state",self.data)
                report=self.create(self.request(expected=state["selection_revision"]))
                data=dict(**self.data,report=report["id"],template="builtin-review-v1")
                before=len(self.w.execute("workbench_list",self.data)["items"])
                if valid:
                    p=self.w.execute("quality_critic_preview",data)
                    run=self.w.execute("quality_critic_create",dict(**data,token=p["token"],confirm=True))
                    exported=self.w.execute("workbench_export",dict(**self.data,id=run["id"]))
                    raw=base64.b64decode(exported["bytes"])
                    self.assertEqual(hashlib.sha256(raw).hexdigest(),exported["sha256"])
                    with zipfile.ZipFile(io.BytesIO(raw)) as z:
                        inventory={n:z.read(n) for n in z.namelist()};manifest=json.loads(inventory["manifest.json"])
                        total=sum(map(len,inventory.values()))
                        self.assertLessEqual(total,workbench.PACKAGE_LIMIT);self.assertGreater(total,workbench.PACKAGE_LIMIT*.98)
                        self.assertEqual(set(inventory),{"input.json","prompt.txt","manifest.json"})
                        self.assertEqual(inventory["input.json"],workbench.packed(run["payload"]))
                        self.assertEqual(inventory["prompt.txt"],run["payload"]["prompt"].encode())
                        for name,entry in manifest["files"].items():
                            self.assertEqual(entry,dict(bytes=len(inventory[name]),sha256=hashlib.sha256(inventory[name]).hexdigest()))
                else:
                    # Prove the reviewed approximation admitted this actual oversize.
                    with patch.object(workbench,"run_package_files"):
                        snapshot=quality.critic_task(report,workbench.builtins()[-1])
                    previous=len(snapshot["prompt"].encode())+len(workbench.packed(snapshot["quality_binding"]))+len(workbench.packed(snapshot["context"]))+4096
                    self.assertLessEqual(previous,workbench.PACKAGE_LIMIT)
                    for action,extra in (("quality_critic_preview",{}),("quality_critic_create",dict(token="stale",confirm=True))):
                        with self.subTest(action=action),self.assertRaisesRegex(ValueError,"Giảm nguồn"):
                            self.w.execute(action,dict(**data,**extra))
                    self.assertEqual(len(self.w.execute("workbench_list",self.data)["items"]),before)

    def test_character_cutoff_mechanical_references_and_exports(self):
        # Legacy future links must be diagnosed without exporting future narration/source text.
        source=self.w.execute("source_read",dict(**self.data,collection=self.collection,revision=self.revisions[-1]))
        with closing(sqlite3.connect(self.path)) as db,db:
            db.execute("INSERT INTO source_links(episode,script_version,section,revision,passage,locator,notes) VALUES(?,?,?,?,?,?,?)",
                (1,self.pin,"B1",self.revisions[-1],source["passages"][0]["id"],json.dumps(source["passages"][0]["reference"]),"Future private note"))
        report=self.create()
        self.assertIn("source_reference",{f["rule"] for f in report["payload"]["findings"]})
        raw=json.dumps(report["payload"],ensure_ascii=False)
        self.assertNotIn("SOURCE ONLY SECRET 4",raw)
        self.assertNotIn("Future private note",raw)
        self.assertNotIn("Future character",raw)
        exported=self.w.execute("quality_export",dict(**self.data,report=report["id"]))
        parsed=json.loads(base64.b64decode(exported["json_bytes"]))
        self.assertEqual(parsed["payload"]["target"]["sha256"],report["payload"]["target"]["sha256"])
        self.assertEqual(parsed["payload"]["context_origin"],"saved_selection_for_inspection")
        self.assertIn("không phải",base64.b64decode(exported["text_bytes"]).decode())
        self.assertIn(report["payload"]["findings"][0]["id"],base64.b64decode(exported["text_bytes"]).decode())
        self.assertIn("templates",self.w.execute("quality_catalog",self.data))

        chars=self.w.execute("characters",dict(story="book"))
        character=chars["characters"][0]
        character.update(confirmed=True,original_names=["林婉儿"],romanized_names=["Lin Waner"],pronoun="cô")
        self.w.execute("character_save",dict(story="book",revision=chars["revision"],character=character))
        version=self.w.execute("edit",dict(episode=1,parent=self.pin,texts=["Lin Waner bước vào và nhìn về cửa sổ.","Lâm Uyển Nhi chờ hắn bên ngoài."]))["version"]
        named=self.create(self.request(target=dict(kind="editorial",id=version)))
        findings=named["payload"]["findings"]
        self.assertTrue(any(f["rule"]=="character_confirmed_name" and f["confidence"]=="deterministic" for f in findings))
        self.assertTrue(any(f["rule"]=="character_pronoun_warning" and f["confidence"]=="heuristic" for f in findings))
        for f in findings:
            if f["rule"].startswith("character_"):
                section=named["payload"]["script"]["sections"][f["section"]]["text"]
                self.assertEqual(section[f["location"]["start"]:f["location"]["end"]],f["excerpt"])

    def test_manual_resolution_concurrency_isolation_and_rule_changes(self):
        report=self.create();f=report["payload"]["findings"][0]["id"]
        owner=self.save(report,{f:dict(status="confirmed",evidence="Source position",observations="Read manually",proposed_edit="Edit later")},dict(fidelity=dict(status="unresolved",observations="Need source reading")))
        with self.assertRaises(ValueError):self.save(report,{f:dict(status="dismissed")})
        self.assertEqual(self.w.execute("quality_read",dict(**self.data,report=report["id"]))["review"],owner["review"])
        for changes in (dict(story="other",episode=3),dict(episode=2)):
            with self.subTest(changes=changes),self.assertRaises(ValueError):self.w.execute("quality_read",dict(self.data,report=report["id"],**changes))
        for issues,semantic in [({"unrelated":dict(status="fixed")},{}),({f:dict(status="passed")},{}),({},dict(ai_score=dict(status="fixed")))]:
            with self.subTest(issues=issues,semantic=semantic),self.assertRaises(ValueError):self.save(owner,issues,semantic)
        with patch.object(rules,"REVISION","STUDIO_QUALITY_RULES/test-v2"):
            self.assertTrue(self.w.execute("quality_read",dict(**self.data,report=report["id"]))["stale"]["rules_revision"])
            newer=self.create()
            matches=self.w.execute("quality_compare",dict(**self.data,report=report["id"],other=newer["id"]))["matches"]
            self.assertTrue(all(m["match"]=="ambiguous_or_new" for m in matches))
        for config in (dict(wpm=True),dict(minimum=20),dict(section_min=100,section_max=10),dict(terminology={"":"x"})):
            with self.subTest(config=config),self.assertRaises(ValueError):self.create(self.request(config=config))
        with patch.object(workbench,"PACKAGE_LIMIT",100),self.assertRaises(ValueError):self.create()

    def test_offline_critic_pins_findings_manual_notes_and_advisory_import(self):
        report=self.create();rdata=dict(**self.data,report=report["id"],template="builtin-review-v1")
        preview=self.w.execute("quality_critic_preview",rdata)
        updated=self.save(report,semantic=dict(fidelity=dict(status="confirmed",evidence="Manual evidence")))
        with self.assertRaises(ValueError):self.w.execute("quality_critic_create",dict(**rdata,token=preview["token"],confirm=True))
        preview=self.w.execute("quality_critic_preview",rdata)
        run=self.w.execute("quality_critic_create",dict(**rdata,token=preview["token"],confirm=True))
        self.assertEqual(run["payload"]["quality_binding"]["manual_review"],updated["review"])
        self.assertNotIn("Future character",run["payload"]["prompt"])
        response=dict(format="STUDIO_QUALITY_CRITIQUE/v1",report_id=report["id"],target_sha256=report["payload"]["target"]["sha256"],observations=[dict(section=0,excerpt=report["payload"]["script"]["sections"][0]["text"].strip(),category="fidelity",observation="Possible issue, unverified",evidence="Needs source reading",proposed_edit="Consider edit manually")])
        for variant,valid in [(response,True),({**response,"report_id":"wrong"},False),({**response,"target_sha256":"0"*64},False),({**response,"observations":[{**response["observations"][0],"excerpt":"not in narration"}]},False)]:
            request=dict(**self.data,run=run["id"],committed_run=run["id"],file=dict(filename="critique.json",bytes=encoded(json.dumps(variant,ensure_ascii=False).encode())))
            p=self.w.execute("workbench_output",request)
            self.assertEqual(p["report"]["valid"],valid)
            self.w.execute("workbench_output",dict(**request,token=p["token"],confirm=True))
        advisory=self.w.execute("quality_critiques",dict(**self.data,report=report["id"]))
        self.assertEqual(len(advisory["observations"]),4)
        self.assertEqual(self.w.execute("quality_read",dict(**self.data,report=report["id"]))["review"],updated["review"])
        self.assertEqual(len(self.w.execute("history",dict(episode=1))),1)
        self.assertEqual(Workspace(self.path).execute("quality_read",dict(**self.data,report=report["id"]))["payload"],report["payload"])

    def test_candidate_isolation_original_context_and_contract_reuse(self):
        req=dict(**self.data,template="builtin-direct-v1",expected=1,history=True,glossary=True)
        p=self.w.execute("workbench_prepare_preview",req)
        run=self.w.execute("workbench_prepare",dict(**req,token=p["token"],confirm=True))
        request=dict(**self.data,run=run["id"],committed_run=run["id"],file=dict(filename="candidate.txt",bytes=encoded("Lời dẫn độc lập có đủ các chi tiết cần xem lại.".encode())))
        p=self.w.execute("workbench_output",request);candidate=self.w.execute("workbench_output",dict(**request,token=p["token"],confirm=True))
        self.assertEqual(self.w.execute("quality_catalog",self.data)["candidates"],
                         [dict(id=candidate["id"],sha256=candidate["sha256"],filename="candidate.txt")])
        report=self.create(self.request(target=dict(kind="candidate",id=candidate["id"]),use_saved_context=False))
        self.assertEqual(report["payload"]["target"]["sha256"],candidate["sha256"])
        self.assertEqual(report["payload"]["context_origin"],"pinned_workbench_context")
        self.assertIn("reviewed_plan_contract",{f["rule"] for f in report["payload"]["findings"]})
        self.assertEqual(self.w.execute("workbench_read",dict(**self.data,id=candidate["id"]))["original_bytes"],candidate["original_bytes"])
        malformed=dict(request,file=dict(filename="invalid.json",bytes=encoded(b"{}")))
        p=self.w.execute("workbench_output",malformed);invalid=self.w.execute("workbench_output",dict(**malformed,token=p["token"],confirm=True))
        r=self.create(self.request(target=dict(kind="candidate",id=invalid["id"]),use_saved_context=False))
        self.assertIn("schema",{f["rule"] for f in r["payload"]["findings"]})

    def test_ambiguous_duplicate_locations_never_share_resolution_and_failed_writes_rollback(self):
        version=self.w.execute("edit",dict(episode=1,parent=self.pin,texts=["Ngắn.","Ngắn."]))["version"]
        req=self.request(target=dict(kind="editorial",id=version))
        p=self.w.execute("quality_preview",req)
        with patch.object(quality,"read_report",side_effect=RuntimeError("interrupted")),self.assertRaises(RuntimeError):
            self.w.execute("quality_create",dict(**req,token=p["token"],confirm=True))
        self.assertEqual(self.w.execute("quality_catalog",self.data)["reports"],[])
        a=self.create(req);short=[f for f in a["payload"]["findings"] if f["rule"]=="section_length"]
        self.assertEqual(len(short),2);self.assertNotEqual(short[0]["id"],short[1]["id"])
        self.assertEqual(short[0]["match_key"],short[1]["match_key"])
        self.save(a,{short[0]["id"]:dict(status="fixed",evidence="Old location only")})
        b=self.create(req)
        result=self.w.execute("quality_compare",dict(**self.data,report=a["id"],other=b["id"]))
        matches=[m for m in result["matches"] if m["current"] in {f["id"] for f in b["payload"]["findings"] if f["rule"]=="section_length"}]
        self.assertTrue(all(m["match"]=="ambiguous_or_new" and m["current_status"]=="unresolved" for m in matches))
