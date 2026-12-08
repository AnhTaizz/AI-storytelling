import base64
import copy
import hashlib
import json
import sqlite3
import unittest
from contextlib import closing

import test_handoff as fixtures
from tools.script_workspace import intelligence, workbench


def brief(n, summary=None):
    quote=f"SOURCE ONLY SECRET {n}"
    return dict(chapter_order=n,chapter_summary=summary or f"Minh gặp Lan ở chương {n}.",
        characters=[dict(id="CH1",name="Minh",romanized_name="Minh",aliases=["Chung"],facts=[dict(text="Minh giữ chiếc ô.",evidence=[f"{n}.2"],quote=quote,epistemic="REPORTED")]),
                    dict(id="CH2",name="Lan",romanized_name="Lan",aliases=["Chung"],facts=[])],
        relationships=[dict(between=["CH1","CH2"],state=f"Quan hệ tại chương {n}",evidence=[f"{n}.2"],quote=quote,epistemic="APPEARANCE")],
        events=[dict(id="E1",summary=summary or f"Minh trao ô cho Lan chương {n}.",participants=["CH1","CH2"],location=None,importance="CORE",
            motivation=dict(text=None,status="UNKNOWN"),consequence=None,evidence=[f"{n}.2"],quote=quote,epistemic="EXPLICIT")],
        unknowns=["Chưa rõ động cơ."],forbidden_inferences=["Không coi lời kể là chắc chắn."],ending_state="Hai người chờ mưa ngừng.",
        closing_hook=dict(text=None,quote=None,evidence=[]))


class MemoryFixture:
    def __init__(self, case):
        f=fixtures.HandoffTests();f.setUp();case.addCleanup(f.doCleanups)
        self.w,self.path,self.collection,self.revisions,self.pin=f.workspace,f.path,f.collection,f.revisions,f.pin
        self.data=dict(story="book",collection=self.collection,episode=1)

    def request(self,n,**extra):
        original=self.w.execute("source_original",dict(story="book",collection=self.collection,revision=self.revisions[n-1]))
        payload=dict(format="story_memory/v0",chapter_order=n,source_version=original["sha256"],brief_fingerprint="setup-fingerprint-v0",producer="synthetic-only",brief=brief(n))
        payload.update(extra)
        raw=("\ufeff"+json.dumps(payload,ensure_ascii=False,indent=1)+"\r\n").encode()
        return dict(**self.data,files=[dict(filename=f"memory_{n}.json",bytes=base64.b64encode(raw).decode(),revision=self.revisions[n-1],representation="original")])

    def imported(self,n,**extra):
        req=self.request(n,**extra);p=self.w.execute("intelligence_import_preview",req)
        return self.w.execute("intelligence_import_apply",dict(**req,token=p["token"],confirm=True))["artifacts"][0]

    def selection(self,ids,cutoff=3,**extra):
        return dict(**self.data,artifacts=ids,cutoff=cutoff,**extra)


class IntelligenceTests(unittest.TestCase):
    def setUp(self):self.f=MemoryFixture(self);self.w=self.f.w

    def test_paged_exact_item_review_filters_and_catalog_boundaries(self):
        value=brief(1)
        value["events"]=[dict(value["events"][0],id=f"E{n}") for n in range(1,70)]
        identity=self.f.imported(1,brief=value)
        request=self.f.selection([identity],cutoff=1)
        page=self.w.execute("intelligence_views",dict(**request,item_ref="c1.E69"))
        self.assertEqual(page["offset"],50)
        self.assertIn("c1.E69",[i["ref"] for i in page["items"]])
        self.assertEqual(self.w.execute("intelligence_views",dict(**request,kind="relationship"))["total"],1)
        self.assertEqual(self.w.execute("intelligence_views",dict(**request,state="reviewed"))["total"],0)
        self.assertEqual(self.w.execute("intelligence_views",dict(**request,character="unmapped"))["total"],0)
        self.assertEqual(self.w.execute("intelligence_views",dict(**request,chapter=2))["total"],0)
        empty=self.w.execute("intelligence_views",dict(**request,kind="unknown"))
        self.assertEqual(empty["page_extent"],2)
        for extra in (dict(offset=-1),dict(item_ref="c1.E999")):
            with self.subTest(extra=extra),self.assertRaises(ValueError):self.w.execute("intelligence_views",{**request,**extra})
        catalog=self.w.execute("intelligence_catalog",dict(story="book",cutoff=1,collection=self.f.collection,offset=50))
        self.assertEqual(catalog["total"],1);self.assertEqual(catalog["artifacts"],[])
        self.assertTrue(catalog["templates"])
        with self.assertRaises(ValueError):self.w.execute("intelligence_catalog",dict(story="book",cutoff=1,offset=-1))
        with self.assertRaises(ValueError):self.w.execute("intelligence_invalid",dict(story="book"))

    def test_explicit_import_original_bytes_revisions_bindings_and_validation(self):
        req=self.f.request(1);preview=self.w.execute("intelligence_import_preview",req)
        identity=self.w.execute("intelligence_import_apply",dict(**req,token=preview["token"],confirm=True))["artifacts"][0]
        again=self.w.execute("intelligence_import_preview",req)
        self.assertEqual(self.w.execute("intelligence_import_apply",dict(**req,token=again["token"],confirm=True))["artifacts"],[identity])
        original=self.w.execute("intelligence_original",dict(story="book",id=identity,cutoff=1))
        raw=base64.b64decode(req["files"][0]["bytes"])
        self.assertEqual(base64.b64decode(original["bytes"]),raw)
        self.assertEqual(original["sha256"],hashlib.sha256(raw).hexdigest())
        changed=self.f.imported(1,brief=brief(1,"Một diễn giải độc lập, không ánh xạ E1 cũ."))
        self.assertNotEqual(changed,identity)
        with self.assertRaises(ValueError):self.w.execute("intelligence_views",self.f.selection([identity,changed],cutoff=1))
        value=json.loads(raw.decode("utf-8-sig"))
        bad=[]
        for updates in [dict(story_id="other"),dict(source_version="0"*64),dict(source_version=value["brief_fingerprint"]),dict(chapter_order=2)]:
            bad.append({**value,**updates})
        altered=copy.deepcopy(value);altered["brief"]["events"][0]["evidence"]=["2.2"];bad.append(altered)
        altered=copy.deepcopy(value);altered["brief"]["events"][0]["quote"]="not in source";bad.append(altered)
        for v in bad:
            with self.subTest(value=v),self.assertRaises(ValueError):
                self.w.execute("intelligence_import_preview",{**req,"files":[{**req["files"][0],"bytes":base64.b64encode(json.dumps(v).encode()).decode()}]})
        # A source SHA is not a corpus fingerprint or a canonical Brief digest.
        for invalid in (intelligence.retrieval.brief_sha256(value["brief"]),intelligence.sources.adapter.corpus_fingerprint("book","other",[])):
            with self.subTest(hash=invalid),self.assertRaises(ValueError):self.f.imported(1,source_version=invalid)
        stale=self.w.execute("intelligence_import_preview",self.f.request(2))
        c=self.w.execute("source_state",dict(story="book"))["collections"][0]
        self.w.execute("source_collection",dict(story="book",collection=c["id"],title=c["title"],language=c["language"],edition="changed"))
        with self.assertRaises(ValueError):self.w.execute("intelligence_import_apply",dict(**self.f.request(2),token=stale["token"],confirm=True))
        with self.assertRaises(ValueError):self.w.execute("intelligence_views",self.f.selection([identity],cutoff=1))
        self.assertEqual(base64.b64decode(self.w.execute("intelligence_original",dict(story="book",id=identity,cutoff=1))["bytes"]),raw)

    def test_unverified_quarantine_and_raw_versus_prepared_hash_semantics(self):
        req=self.f.request(1);bare=brief(1)
        unknown={**req,"files":[dict(filename="bare.json",bytes=base64.b64encode(json.dumps(bare).encode()).decode())]}
        p=self.w.execute("intelligence_import_preview",unknown)
        self.assertEqual(p["items"][0]["status"],"unverified")
        identity=self.w.execute("intelligence_import_apply",dict(**unknown,token=p["token"],confirm=True))["artifacts"][0]
        view=self.w.execute("intelligence_views",self.f.selection([identity],cutoff=1))
        self.assertEqual(view["items"],[]);self.assertEqual(view["excluded"][0]["id"],identity)
        with self.assertRaises(ValueError):self.w.execute("intelligence_original",dict(story="other",id=identity,cutoff=1))
        c=self.w.execute("source_collection",dict(story="book",title="Split lines",language="vi"))["collection"]
        source=dict(story="book",collection=c,layout="lines",files=[dict(path="chapter_1.txt",order=1,bytes=base64.b64encode(b"First line.\r\nSecond line.\r\n").decode())])
        p=self.w.execute("source_preview",source);revision=self.w.execute("source_apply",dict(**source,token=p["token"]))["revisions"][0]
        read=self.w.execute("source_read",dict(story="book",collection=c,revision=revision))
        self.assertNotEqual(read["original_sha256"],read["prepared_sha256"])
        v=brief(1)
        for item in [*v["events"],*v["relationships"],*v["characters"][0]["facts"]]:item.update(evidence=["1.1"],quote="First line")
        payload=dict(format="story_memory/v0",chapter_order=1,source_version=read["original_sha256"],brief_fingerprint="original-config",producer="synthetic",brief=v)
        f=dict(filename="original.json",bytes=base64.b64encode(json.dumps(payload).encode()).decode(),revision=revision,representation="original")
        req=dict(story="book",collection=c,files=[f])
        p=self.w.execute("intelligence_import_preview",req);self.assertEqual(p["items"][0]["status"],"verified")
        with self.assertRaises(ValueError):self.w.execute("intelligence_import_preview",{**req,"files":[{**f,"representation":"prepared"}]})

    def test_identity_mapping_history_annotations_and_temporal_notes(self):
        ids=[self.f.imported(n) for n in range(1,5)]
        state=self.w.execute("characters",dict(story="book"));revision=state["revision"];owners=[]
        for name in ("Minh","Lan"):
            saved=self.w.execute("character_save",dict(story="book",revision=revision,character=dict(display=name,aliases=["Chung"],first_chapter=1,known_through=1,confirmed=True)))
            state=self.w.execute("characters",dict(story="book"));revision=state["revision"];owners.append(state["characters"][-1]["id"])
        before=self.w.execute("intelligence_views",self.f.selection(ids,cutoff=2))
        self.assertTrue(all(c["identity_status"]=="unresolved" for c in before["characters"]))
        for n in (1,2):
            self.w.execute("intelligence_review",dict(story="book",id=ids[n-1],cutoff=n,revision=0,identities=dict(CH1=owners[0],CH2=owners[1]),
                items={f"c{n}.E1":dict(state="reviewed",callback="possible_foreshadowing",notes="Explicit owner observation")}))
        result=self.w.execute("intelligence_views",self.f.selection(ids,cutoff=2))
        self.assertEqual(len(result["relationships"]),1)
        self.assertEqual([s["chapter"] for s in result["relationships"][0]["states"]],[1,2])
        self.assertEqual({o["epistemic"] for o in result["relationships"][0]["observations"]},{"APPEARANCE"})
        self.assertTrue(all("/c" in i["id"] for i in result["items"]))
        early=self.w.execute("intelligence_views",self.f.selection(ids,cutoff=1))
        self.w.execute("intelligence_review",dict(story="book",id=ids[0],cutoff=3,revision=1,identities=dict(CH1=owners[0],CH2=owners[1]),items={"c1.E1":dict(state="contested",callback="unresolved_thread",notes="FUTURE_ONLY_NOTE")}))
        earlier=self.w.execute("intelligence_views",self.f.selection(ids,cutoff=1))
        self.assertEqual(early["items"],earlier["items"])
        self.assertNotIn("FUTURE_ONLY_NOTE",json.dumps(earlier))
        for rev,cut in ((1,3),(2,1)):
            with self.subTest(rev=rev,cut=cut),self.assertRaises(ValueError):self.w.execute("intelligence_review",dict(story="book",id=ids[0],cutoff=cut,revision=rev,items={},identities={}))
        with self.assertRaises(ValueError):self.w.execute("intelligence_review",dict(story="book",id=ids[1],cutoff=2,revision=1,items={},identities=dict(CH1=owners[0],CH2=owners[0])))
        owner_after=self.w.execute("characters",dict(story="book"))
        self.assertEqual(owner_after,state)
        with closing(sqlite3.connect(self.f.path)) as db:
            for table in ("memory_artifacts","memory_reviews"):
                with self.subTest(table=table),self.assertRaises(sqlite3.IntegrityError):db.execute(f"DELETE FROM {table}")
