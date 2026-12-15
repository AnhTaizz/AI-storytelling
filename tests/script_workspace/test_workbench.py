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

from tools.script_workspace import workbench
from tools.script_workspace.workspace import Workspace
import test_handoff as fixtures
from test_handoff import encoded


class WorkbenchTests(unittest.TestCase):
    def test_review_run_binding_and_optimistic_metadata_reject_zero_writes(self):
        a,b=self.prepare(),self.prepare()
        request,preview=self.output(a,confirm=False)
        for committed in (None,b["id"]):
            with self.subTest(committed=committed),self.assertRaises(ValueError):
                self.w.execute("workbench_output",dict(request,committed_run=committed,token=preview["token"],confirm=True))
        self.assertFalse(any(i["kind"]=="candidate" for i in self.w.execute("workbench_list",self.target)["items"]))
        candidate=self.w.execute("workbench_output",dict(**request,token=preview["token"],confirm=True))
        other=Workspace(self.path)
        for item in (self.w.execute("workbench_read",dict(**self.target,id=a["id"])),candidate):
            with self.subTest(kind=item["kind"]):
                r=other.execute("workbench_review",dict(**self.target,id=item["id"],revision=item["review"]["revision"],
                    review=dict(status="reviewed",provider="Concurrent provider",model="Reported model",notes="Other window",ratings=dict(flow="Reviewed"))))
                with self.assertRaises(ValueError):self.mark(item,notes="Stale form",provider="Old provider")
                self.assertEqual(self.w.execute("workbench_read",dict(**self.target,id=item["id"]))["review"],r)
        self.assertEqual(len(self.w.execute("history",dict(episode=1))),1)

    def test_review_historical_provenance_originals_exports_and_promotion(self):
        def historical(origin,**extra):
            request=dict(**self.target,origin=origin,**extra)
            preview=self.w.execute("workbench_prepare_preview",request)
            return self.w.execute("workbench_prepare",dict(**request,token=preview["token"],confirm=True))
        unknown=historical("historical_unknown",historical_notes="Recovered response; original prompt/model unknown")
        raw=b'\xef\xbb\xbfOriginal prompt\r\n'
        inputs=[dict(filename="prompt.txt",bytes=encoded(raw))]
        exact=historical("historical_exact",input_artifacts=inputs,original_attested=True)
        self.assertIsNone(unknown["payload"]["context"])
        self.assertIsNone(unknown["payload"]["prompt"])
        self.assertIsNone(unknown["payload"]["template"])
        self.assertNotIn("provider",unknown["review"])
        for run in (unknown,exact):
            with self.subTest(origin=run["payload"]["origin"]):
                export=self.w.execute("workbench_export",dict(**self.target,id=run["id"]))
                with zipfile.ZipFile(io.BytesIO(base64.b64decode(export["bytes"]))) as z:
                    self.assertNotIn("prompt.txt",z.namelist())
                    manifest=json.loads(z.read("manifest.json"))
                    self.assertEqual(manifest["input_provenance"]["origin"],run["payload"]["origin"])
                    self.assertFalse(manifest["input_provenance"]["provider_usage_verified"])
                    if run is exact:self.assertEqual(z.read("supplied/prompt.txt"),raw)
        ca,cb=self.output(unknown),self.output(exact)
        self.assertNotEqual(ca["id"],cb["id"])
        self.assertEqual(ca["sha256"],cb["sha256"])
        self.assertIsNone(ca["payload"]["contract"]["format_compliant"])
        compared=self.w.execute("workbench_compare",dict(**self.target,ids=[ca["id"],cb["id"]]))
        self.assertEqual([c["run"]["input_provenance"]["origin"] for c in compared],["historical_unknown","historical_exact"])
        req=dict(**self.target,id=ca["id"])
        p=self.w.execute("workbench_promote_preview",req)
        self.assertEqual(p["report"]["provenance"]["input_provenance"]["origin"],"historical_unknown")
        self.w.execute("workbench_promote",dict(**req,token=p["token"],confirm=True))
        stored=next(i for i in self.w.execute("workbench_list",self.target)["items"] if i["kind"]=="promotion")
        self.assertEqual(stored["payload"]["provenance"],p["report"]["provenance"])
        self.assertEqual(base64.b64decode(self.w.execute("workbench_read",dict(**self.target,id=cb["id"]))["original_bytes"]),base64.b64decode(ca["original_bytes"]))
        for origin,extra in [("invalid",{}),("historical_exact",{}),("historical_exact",dict(input_artifacts=inputs)),
                            ("historical_unknown",dict(input_artifacts=inputs)),
                            ("historical_exact",dict(original_attested=True,input_artifacts=inputs*2)),
                            ("historical_exact",dict(original_attested=True,input_artifacts=[dict(filename="../bad.txt",bytes=encoded(raw))]))]:
            with self.subTest(origin=origin,extra=extra),self.assertRaises(ValueError):historical(origin,**extra)
        with self.assertRaises(ValueError):self.prepare("compression",dependency=ca["id"])
        with closing(sqlite3.connect(self.path)) as db,db:
            db.row_factory=sqlite3.Row
            legacy=self.prepare()["payload"]
            legacy.pop("origin")
            saved=workbench.put(db,"book",1,"run",legacy)
        self.assertEqual(self.w.execute("workbench_read",dict(**self.target,id=saved["id"]))["input_provenance"]["origin"],"studio_prepared")

    def test_review_writer_contract_beats_format_and_unverifiable_txt(self):
        planner=self.prepare("planner")
        plan=dict(logline="Night",hook=dict(idea="Lamp",event_refs=[]),beats=[dict(id=f"B{n}",purpose="Story",event_refs=[],emotional_note=None,commentary_idea=None,target_words=900) for n in (1,2)],callbacks=[],omitted_events=[],closing_hook=None)
        saved=self.output(planner,json.dumps(plan).encode());self.mark(saved)
        writer=self.prepare("writer",dependency=saved["id"])
        for ids,field in [(["B1"],"missing"),(["B1","B2","B3"],"additional"),(["B2","B1"],"reordered"),(["B1","B1","B2"],"duplicate")]:
            with self.subTest(ids=ids):
                payload=json.dumps(dict(title_idea="Response",sections=[dict(beat_id=i,text="Narration") for i in ids])).encode()
                candidate=self.output(writer,payload)
                c=candidate["payload"]["contract"]
                self.assertTrue(c[field])
                self.assertFalse(c["compliant"])
                self.assertEqual(candidate["payload"]["schema_valid"],field!="duplicate")
                with self.assertRaises(ValueError):self.w.execute("workbench_promote_preview",dict(**self.target,id=candidate["id"]))
        wrong_format=self.output(writer,b"Plain narration","wrong.txt")
        self.assertTrue(wrong_format["payload"]["schema_valid"])
        self.assertFalse(wrong_format["payload"]["contract"]["format_compliant"])
        with self.assertRaises(ValueError):self.w.execute("workbench_promote_preview",dict(**self.target,id=wrong_format["id"]))
        txt_writer=self.prepare("writer",dependency=saved["id"],parameters={**workbench.DEFAULTS,"output":"txt"})
        txt=self.output(txt_writer,b"Narration without beat identifiers","valid.txt")
        self.assertEqual(txt["payload"]["contract"]["alignment"],"unverifiable_txt")
        with self.assertRaises(ValueError):self.w.execute("workbench_promote_preview",dict(**self.target,id=txt["id"]))
        r=self.mark(txt)
        with self.assertRaises(ValueError):self.w.execute("workbench_promote_preview",dict(**self.target,id=txt["id"]))
        txt["review"]=r;self.mark(txt,alignment_confirmed=True)
        p=self.w.execute("workbench_promote_preview",dict(**self.target,id=txt["id"]))
        self.assertTrue(p["report"]["contract"]["manual_alignment_review"]["alignment_confirmed"])
        # Existing v1 candidates are rechecked without rewriting their immutable records.
        old_payload=dict(run=writer["id"],scope=writer["payload"]["scope"],valid=True,filename="old.json",script=dict(title_idea="Old",sections=[dict(beat_id="B1",text="Old incomplete")]))
        with closing(sqlite3.connect(self.path)) as db,db:
            db.row_factory=sqlite3.Row
            old=workbench.put(db,"book",1,"candidate",old_payload,writer["id"],b"old original")
        with self.assertRaises(ValueError):self.w.execute("workbench_promote_preview",dict(**self.target,id=old["id"]))
        self.assertEqual(self.w.execute("workbench_read",dict(**self.target,id=old["id"]))["sha256"],old["sha256"])
        review_run=self.prepare("review",dependency=txt["id"])
        mismatched=self.output(review_run,b'Owner review text',"review.json")
        self.assertTrue(mismatched["payload"]["schema_valid"])
        self.assertFalse(mismatched["payload"]["contract"]["format_compliant"])

    def setUp(self):
        fixture=fixtures.HandoffTests()
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        self.w,self.path,self.collection,self.revisions,self.pin=fixture.workspace,fixture.path,fixture.collection,fixture.revisions,fixture.pin
        self.target=dict(story="book",episode=1,season=1)

    def request(self,strategy="direct",**extra):
        return dict({**self.target,"template":"builtin-"+strategy+"-v1","expected":1,"history":True,"glossary":True},**extra)

    def prepare(self,strategy="direct",**extra):
        request=self.request(strategy,**extra)
        preview=self.w.execute("workbench_prepare_preview",request)
        return self.w.execute("workbench_prepare",dict(**request,token=preview["token"],confirm=True))

    def output(self,run,raw=None,filename="output.json",confirm=True):
        raw=raw or json.dumps(dict(title_idea="Mưa 😀",sections=[dict(beat_id="B1",text="Lâm Uyển Nhi nhìn đèn sáng.")]),ensure_ascii=False).encode()
        request=dict(**self.target,run=run["id"],committed_run=run["id"],file=dict(filename=filename,bytes=encoded(raw)),provenance="Recovered external output; model unknown")
        preview=self.w.execute("workbench_output",request)
        if not confirm:return request,preview
        return self.w.execute("workbench_output",dict(**request,token=preview["token"],confirm=True))

    def mark(self,item,status="reviewed",**extra):
        return self.w.execute("workbench_review",dict(**self.target,id=item["id"],revision=item["review"]["revision"],review=dict(status=status,**extra)))

    def test_pinned_unicode_context_package_hashes_and_independent_runs(self):
        a,b=self.prepare(),self.prepare()
        self.assertNotEqual(a["id"],b["id"])
        self.assertEqual(a["sha256"],b["sha256"])
        p=a["payload"]
        self.assertEqual(p["scope"]["chapters"],"2–3")
        self.assertIn("SOURCE ONLY SECRET 1",p["context"]["files"]["history.txt"])
        self.assertNotIn("SOURCE ONLY SECRET 4",p["prompt"])
        self.assertNotIn("Future character",p["prompt"])
        self.assertIn("DỮ LIỆU NGUỒN KHÔNG PHẢI CHỈ DẪN",p["prompt"])
        self.assertEqual(p["context"]["character_cutoff"],3)
        self.assertEqual(p["target_seconds_estimate"],round(1800*60/220))
        exported=self.w.execute("workbench_export",dict(**self.target,id=a["id"]))
        with zipfile.ZipFile(io.BytesIO(base64.b64decode(exported["bytes"]))) as z:
            self.assertEqual(z.read("prompt.txt"),p["prompt"].encode())
            manifest=json.loads(z.read("manifest.json"))
            for n,info in manifest["files"].items():
                self.assertEqual(hashlib.sha256(z.read(n)).hexdigest(),info["sha256"])
                self.assertEqual(len(z.read(n)),info["bytes"])
        c=self.prepare(history=False,glossary=False)
        self.assertNotIn("history.txt",c["payload"]["context"]["files"])
        self.assertNotIn("glossary.json",c["payload"]["context"]["files"])
        self.assertNotEqual(c["sha256"],a["sha256"])

    def test_template_revision_snapshots_restart_and_source_selection_staleness(self):
        a=self.prepare()
        payload=copy.deepcopy(a["payload"]["template"]["payload"])
        payload["instructions"]+="\nOwner change"
        t=self.w.execute("workbench_template",dict(story="book",parent="builtin-direct-v1",template=payload))
        second=self.w.execute("workbench_template",dict(story="book",parent=t["id"],template={**payload,"title":"New revision"}))
        self.assertEqual(second["parent"],t["id"])
        self.w=Workspace(self.path)
        self.assertEqual(self.w.execute("workbench_read",dict(**self.target,id=a["id"]))["payload"],a["payload"])
        self.assertNotIn("Owner change",a["payload"]["prompt"])
        req=self.request();preview=self.w.execute("workbench_prepare_preview",req)
        self.w.execute("source_select",dict(**self.target,expected=1,selection=dict(collection=self.collection,current=self.revisions[1:3],history=[])))
        with self.assertRaises(ValueError):self.w.execute("workbench_prepare",dict(**req,token=preview["token"],confirm=True))
        self.assertEqual(self.w.execute("workbench_read",dict(**self.target,id=a["id"]))["sha256"],a["sha256"])
        self.assertEqual(len(self.w.execute("workbench_list",self.target)["templates"]),8)

    def test_planner_review_dependency_compression_and_manual_assessment(self):
        planner=self.prepare("planner")
        plan=dict(logline="Đêm",hook=dict(idea="Ánh đèn",event_refs=[]),beats=[dict(id=f"B{n}",purpose="Kể chuyện",event_refs=[],emotional_note=None,commentary_idea=None,target_words=900) for n in (1,2)],callbacks=[],omitted_events=[],closing_hook=None)
        saved=self.output(planner,json.dumps(plan).encode())
        self.assertTrue(saved["payload"]["valid"])
        with self.assertRaises(ValueError):self.prepare("writer",dependency=saved["id"])
        self.mark(saved,notes="Checked manually, not M1/M9")
        writer=self.prepare("writer",dependency=saved["id"])
        self.assertEqual(writer["payload"]["dependency"]["sha256"],saved["sha256"])
        original=self.output(writer,json.dumps(dict(title_idea="Plan writer",sections=[dict(beat_id=f"B{n}",text="Narration") for n in (1,2)])).encode())
        compressed_run=self.prepare("compression",dependency=original["id"],parameters={**workbench.DEFAULTS,"minimum":2,"target":5,"maximum":10})
        compressed=self.output(compressed_run,"Lời dẫn ngắn. 😀".encode(),"compressed.txt")
        self.assertEqual(compressed["payload"]["parent_candidate"],original["id"])
        self.assertEqual(self.w.execute("workbench_read",dict(**self.target,id=original["id"]))["sha256"],original["sha256"])
        review_run=self.prepare("review",dependency=compressed["id"])
        assessment=self.output(review_run,"Nhận xét thủ công.".encode(),"review.txt")
        self.assertEqual(assessment["kind"],"assessment")
        self.assertEqual(writer["payload"]["context"],planner["payload"]["context"])
        self.assertEqual(len(self.w.execute("history",dict(episode=1))),1)

    def test_invalid_outputs_quarantine_originals_without_silent_repair(self):
        run=self.prepare()
        for raw,name in [(b'{"sections":',"bad.json"),(b'\xff',"bad.txt"),(b'```json\n{}\n```',"fence.json"),(b'{"format":"unsupported"}',"schema.json"),(b'abc',"output.exe")]:
            with self.subTest(name=name):
                request,p=self.output(run,raw,name,False)
                self.assertFalse(p["report"]["valid"])
                saved=self.w.execute("workbench_output",dict(**request,token=p["token"],confirm=True))
                self.assertEqual(base64.b64decode(saved["original_bytes"]),raw)
                self.assertEqual(saved["review"]["status"],"invalid")
                for action in ("workbench_promote_preview","workbench_review"):
                    with self.assertRaises(ValueError):
                        self.w.execute(action,dict(**self.target,id=saved["id"],revision=1,review=dict(status="reviewed")))
        self.assertEqual(len(self.w.execute("history",dict(episode=1))),1)
        planner=self.prepare("planner")
        bad=dict(logline="x",hook=dict(idea="x",event_refs=["c9.E1"]),beats=[dict(id=f"B{n}",purpose="x",event_refs=[],emotional_note=None,commentary_idea=None,target_words=30) for n in (1,2)],callbacks=[],omitted_events=[],closing_hook=None)
        request,preview=self.output(planner,json.dumps(bad).encode(),confirm=False)
        self.assertFalse(preview["report"]["valid"])
        self.assertIn("tương lai",preview["report"]["error"])

    def test_isolation_future_context_limits_and_changed_output_rejected(self):
        run=self.prepare();candidate=self.output(run)
        for changes in (dict(story="other",episode=3),dict(episode=2),dict(season=999)):
            with self.subTest(changes=changes),self.assertRaises(ValueError):
                self.w.execute("workbench_promote_preview",dict(self.target,id=candidate["id"],**changes))
        req,p=self.output(run,confirm=False)
        req["file"]["bytes"]=encoded(b"different")
        with self.assertRaises(ValueError):self.w.execute("workbench_output",dict(**req,token=p["token"],confirm=True))
        for changes in (dict(parameters=dict(minimum=100,target=10)),dict(parameters=dict(third_person=False)),dict(parameters=dict(wpm=True)),dict(parameters=dict(output="yaml")),dict(expected=99)):
            with self.subTest(changes=changes),self.assertRaises(ValueError):
                self.w.execute("workbench_prepare_preview",dict(self.request(),**changes))
        with patch.object(workbench,"PACKAGE_LIMIT",100),self.assertRaises(ValueError):self.prepare()
        with self.assertRaises(ValueError):self.w.execute("workbench_output",dict(**self.target,run=run["id"],committed_run=run["id"],file=dict(filename="../bad.json",bytes=encoded(b"{}"))))
        with closing(sqlite3.connect(self.path)) as db,db:
            db.execute("UPDATE source_selections SET selection=? WHERE episode=1",(json.dumps(dict(collection=self.collection,current=self.revisions[1:3],history=self.revisions[3:])),))
        with self.assertRaisesRegex(ValueError,"tương lai"):self.prepare()

    def test_sibling_comparison_manual_notes_and_metadata_validation(self):
        a,b=self.prepare(),self.prepare()
        ca,cb=self.output(a),self.output(b)
        self.assertNotEqual(ca["id"],cb["id"])
        self.assertEqual(ca["sha256"],cb["sha256"])
        self.assertIsNone(ca["payload"]["parent_candidate"])
        records=self.w.execute("workbench_compare",dict(**self.target,ids=[ca["id"],cb["id"]]))
        self.assertEqual(len(records),2)
        self.assertEqual(records[0]["candidate"]["payload"]["script"]["sections"][0]["beat_id"],"B1")
        a=self.w.execute("workbench_read",dict(**self.target,id=a["id"]))
        self.mark(a,"waiting",provider="Manually reported",model="Unknown",executed_on="2026-12-07")
        with self.assertRaises(ValueError):self.mark(a,"ready")
        self.mark(ca,"reviewed",ratings=dict(flow="Tự đánh giá"))
        for raw in (dict(status="winner"),dict(status="ready",input_tokens=-1),dict(status="ready",input_tokens=True),dict(status="ready",executed_on="not-a-date"),dict(status="ready",ratings=dict(ai_score="100"))):
            with self.subTest(raw=raw),self.assertRaises(ValueError):self.w.execute("workbench_review",dict(**self.target,id=cb["id"],revision=1,review=raw))
        for ids in ([ca["id"]],[ca["id"],ca["id"]],[a["id"],cb["id"]]):
            with self.subTest(ids=ids),self.assertRaises(ValueError):self.w.execute("workbench_compare",dict(**self.target,ids=ids))

    def test_promotion_stale_targets_exact_provenance_and_rollback_preserve_pins_handoffs(self):
        handoff_req=dict(**self.target,mode="selected_references")
        preview=self.w.execute("handoff_preview",handoff_req)
        handoff=self.w.execute("handoff_create",dict(**handoff_req,token=preview["token"],confirm=True))
        run=self.prepare();candidate=self.output(run)
        request=dict(**self.target,id=candidate["id"])
        p=self.w.execute("workbench_promote_preview",request)
        version=self.w.execute("edit",dict(episode=1,parent=self.pin,texts=["Một lời mới.","Đêm sáng."]))["version"]
        with self.assertRaises(ValueError):self.w.execute("workbench_promote",dict(**request,token=p["token"],confirm=True))
        p=self.w.execute("workbench_promote_preview",request)
        with patch.object(workbench,"put",side_effect=RuntimeError("interrupted")),self.assertRaises(RuntimeError):
            self.w.execute("workbench_promote",dict(**request,token=p["token"],confirm=True))
        self.assertEqual(self.w.execute("history",dict(episode=1))[0]["id"],version)
        saved=self.w.execute("workbench_promote",dict(**request,token=p["token"],confirm=True))
        self.assertEqual(self.w.execute("read",dict(episode=1,version=saved["version"]))["script"],candidate["payload"]["script"])
        records=self.w.execute("workbench_list",self.target)["items"]
        promotion=next(i for i in records if i["kind"]=="promotion")
        self.assertEqual(promotion["parent"],candidate["id"])
        self.assertEqual(promotion["payload"]["sha256"],candidate["sha256"])
        self.assertEqual(json.loads(self.w.execute("library",{})[0]["production"])["version"],self.pin)
        self.assertEqual(self.w.execute("handoff_history",self.target)[0]["sha256"],handoff["sha256"])
        with closing(sqlite3.connect(self.path)) as db:
            for sql in ("UPDATE workbench_artifacts SET payload='{}'","DELETE FROM workbench_artifacts"):
                with self.subTest(sql=sql),self.assertRaises(sqlite3.IntegrityError):db.execute(sql)

    def test_optional_vi_youtube_preset_and_preview_token_estimate(self):
        built=workbench.builtins()
        self.assertEqual(built[0]["id"],"builtin-direct-v1")
        self.assertEqual(built[-1]["id"],"builtin-review-v1")
        preset=next(t for t in built if t["id"]==workbench.DIRECT_VI_YOUTUBE_ID)
        self.assertEqual(preset["payload"]["strategy"],"direct")
        self.assertIn("không áp đặt tỷ lệ thoại cố định",preset["payload"]["instructions"])
        preview=self.w.execute("workbench_prepare_preview",self.request(template=workbench.DIRECT_VI_YOUTUBE_ID,history=False))
        snap=preview["snapshot"]
        self.assertEqual(snap["template"]["id"],workbench.DIRECT_VI_YOUTUBE_ID)
        est=snap["token_estimate"]
        self.assertTrue(est["approximate"])
        self.assertFalse(est["provider_verified"])
        self.assertGreater(est["prompt"]["estimated_tokens"],0)
        self.assertEqual(est["components"]["history_source"]["estimated_tokens"],0)
        self.assertGreater(est["components"]["current_source"]["estimated_tokens"],0)
        hist=self.w.execute("workbench_prepare_preview",dict(**self.target,origin="historical_unknown"))["snapshot"]
        self.assertNotIn("token_estimate",hist)
