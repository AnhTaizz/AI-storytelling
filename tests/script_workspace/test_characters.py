import base64
import copy
import io
import json
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from PIL import Image
from tools.story_memory.memory_v0 import build_roster
from tools.script_workspace import characters
from tools.script_workspace.workspace import Workspace


def character(display="Lâm Uyển Nhi", **updates):
    return dict(display=display, original_names=["林婉儿"], romanized_names=["Lin Waner"],
                aliases=["Uyển Nhi"], nicknames=[], pronoun="cô", first_chapter=1, known_through=1,
                notes="ghi chú", references=["c1.CH1"], confirmed=False, **updates)


def roster(name="林婉儿", romanized="Lin Waner", aliases=None, first=1, **updates):
    return {"characters": [dict(name=name, romanized_name=romanized, aliases=aliases or [],
                                first_chapter=first, refs=["c1.CH1"], key="P1", **updates)], "warnings":[]}


class CharacterTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "library.db"
        self.store = Workspace(self.path,create=True)
        for story in ("book","other"):
            self.store.execute("story", dict(id=story,title=story))
        self.story = "book"

    def call(self, action, **data):
        return self.store.execute(action, dict(story=self.story, **data))

    def state(self):
        return self.call("characters")

    def save(self, raw):
        return self.call("character_save", revision=self.state()["revision"], character=raw)

    def preview(self, payload, reference="roster-a", through=1):
        request = dict(content=json.dumps(payload,ensure_ascii=False),reference=reference,known_through=through)
        return request,self.call("character_preview",**request)

    def apply(self, request, preview, choices):
        return self.call("character_apply",**request,revision=preview["revision"],token=preview["token"],choices=choices)

    def episode(self):
        self.store.execute("catalog",dict(story_id="book",episodes=[dict(episode=1,chapters=[1,3])]))
        ep = self.store.execute("library",{})[0]["id"]
        script = {"title_idea":"Test", "sections":[{"beat_id":"B1","text":"Lin Waner đi về."},
                                                  {"beat_id":"B2","text":"Lâm Uyển Nhi nhìn hắn."}]}
        version = self.store.execute("import",dict(episode=ep,parent=None,kind="external",filename="script.json",
                bytes=base64.b64encode(json.dumps(script,ensure_ascii=False).encode()).decode()))["version"]
        return ep,version,script

    def test_manual_isolation_revision_archive_and_portrait(self):
        raw = character()
        image = io.BytesIO()
        Image.new("RGB",(4,4)).save(image,format="PNG")
        raw["portrait_bytes"] = base64.b64encode(image.getvalue()).decode()
        self.save(raw)
        first = self.state()["characters"][0]
        self.assertEqual(first["origin"],"manual")
        self.assertEqual(base64.b64decode(first["portrait"]["bytes"]),image.getvalue())
        self.assertEqual(self.store.execute("characters",dict(story="other"))["characters"],[])
        with self.assertRaises(ValueError):
            self.store.execute("character_save",dict(story="other",revision=0,character=first))
        with self.assertRaises(ValueError):
            self.call("character_save",revision=0,character=character())
        self.call("character_archive",revision=1,id=first["id"],archived=True)
        self.assertTrue(self.state()["characters"][0]["archived"])
        self.assertEqual(self.call("characters",cutoff=1)["characters"],[])
        self.store.execute("story",dict(id="book",title="New title",description="New description"))
        self.assertEqual(self.state()["characters"][0]["id"],first["id"])
        listed = self.store.execute("stories",{})
        self.assertNotIn("character_workspace",json.loads(listed[0]["metadata"]))
        self.store = Workspace(self.path)
        self.assertEqual(self.state()["revision"],2)

    def test_import_preview_idempotence_key_reuse_and_ambiguous_aliases(self):
        request, proposed = self.preview(roster(aliases=["Shared"]))
        self.assertEqual(proposed["proposals"][0]["status"],"add")
        self.assertEqual(self.state()["characters"],[])
        self.apply(request,proposed,["new"])
        first = self.state()["characters"][0]
        request, proposed = self.preview(roster(aliases=["Shared"]))
        self.assertEqual(proposed["proposals"][0]["target"],first["id"])
        revision = self.state()["revision"]
        self.apply(request,proposed,[first["id"]])
        self.assertEqual(self.state()["revision"],revision)
        incoming = roster("別人","Someone",["Shared"])
        request, proposed = self.preview(incoming)
        self.assertEqual(proposed["proposals"][0]["status"],"conflict")
        self.assertIsNone(proposed["proposals"][0]["target"])
        self.apply(request,proposed,["new"])
        records = self.state()["characters"]
        self.assertEqual(len(records),2)
        self.assertEqual(len({c["id"] for c in records}),2)
        self.assertEqual([c["imports"][0]["key"] for c in records],["P1","P1"])
        request, proposed = self.preview(incoming,reference="different-artifact")
        self.assertEqual(proposed["proposals"][0]["status"],"conflict")
        self.apply(request,proposed,["skip"])
        self.assertEqual(len(self.state()["characters"]),2)

    def test_import_preserves_confirmed_decisions_and_rejects_stale_preview(self):
        request, proposed = self.preview(roster())
        self.apply(request,proposed,["new"])
        c = self.state()["characters"][0]
        c.update(display="Lâm Uyển Nhi",pronoun="cô",confirmed=True,aliases=["Uyển Nhi"])
        c["pronunciation"] = dict(hint="Lâm Uyển Nhi",aliases=[],variants={"demo":"Lâm"},confirmed=True)
        self.save(c)
        request, proposed = self.preview(roster(romanized="Lin Changed",aliases=["new alias"]),through=3)
        self.assertTrue(proposed["proposals"][0]["protected"])
        old = copy.deepcopy(self.state())
        self.call("character_archive",revision=old["revision"],id=c["id"],archived=True)
        with self.assertRaises(ValueError):
            self.apply(request,proposed,[c["id"]])
        request, proposed = self.preview(roster(romanized="Lin Changed",aliases=["new alias"]),through=3)
        self.apply(request,proposed,[c["id"]])
        updated = self.state()["characters"][0]
        for field in characters.NAMING:
            self.assertEqual(updated[field],c[field])
        self.assertEqual(updated["pronunciation"],c["pronunciation"])
        self.assertEqual(updated["known_through"],3)

    def test_glossary_import_confirmation_provenance_and_scoped_exports(self):
        payload = {"format":"STORY_GLOSSARY/v0","characters":[{
            "display":"Lâm Uyển Nhi","source_names":["林婉儿"],"also_allowed":["Uyển Nhi"],
            "first_chapter":1,"pronoun":"cô","confirmed":True,"source_refs":["c1.CH1"]}]}
        request, proposed = self.preview(payload,reference="glossary.yaml")
        self.apply(request,proposed,["new"])
        c = self.state()["characters"][0]
        self.assertFalse(c["confirmed"])
        self.assertTrue(c["imports"][0]["imported_confirmation"])
        changed = copy.deepcopy(payload)
        changed["characters"][0].update(display="Wrong",pronoun="hắn",confirmed=False)
        request, proposed = self.preview(changed,reference="glossary.yaml",through=3)
        self.assertTrue(proposed["proposals"][0]["protected"])
        self.apply(request,proposed,[c["id"]])
        self.assertEqual(self.state()["characters"][0]["display"],"Lâm Uyển Nhi")
        self.assertEqual(self.state()["characters"][0]["pronoun"],"cô")
        future = character("Future")
        future.update(original_names=["future"],first_chapter=8,known_through=8)
        self.save(future)
        unknown = character("Unknown")
        unknown.update(first_chapter=None,known_through=None,references=[])
        self.save(unknown)
        exported = self.call("glossary_export",cutoff=3)
        self.assertEqual([e["display"] for e in exported["characters"]],["Lâm Uyển Nhi"])
        self.assertIn("glossary.yaml",exported["characters"][0]["import_sources"])
        exported_path = self.path.with_name("exported-glossary.json")
        exported_path.write_text(json.dumps(exported,ensure_ascii=False),encoding="utf8")
        self.assertEqual(characters.glossary_v0.load(exported_path),exported)
        with self.assertRaises(ValueError):
            self.call("glossary_export")
        c["known_through"]=5
        self.save(c)
        self.assertEqual(self.call("glossary_export",cutoff=3)["characters"],[])

    def test_advisory_checks_and_pronunciation_never_change_saved_scripts(self):
        raw = character()
        raw["confirmed"]=True
        raw["pronunciation"] = dict(hint="Lâm Uyển Ny",aliases=["Lin Waner"],variants={"demo":"Lam"},confirmed=True)
        self.save(raw)
        ep,version,script = self.episode()
        self.store.execute("production",dict(episode=ep,version=version,review="done"))
        request = dict(episode=ep,version=version,cutoff=3)
        findings = self.call("character_scan",**request)["findings"]
        self.assertEqual({f["kind"] for f in findings},{"confirmed_name","pronoun_warning"})
        self.assertEqual({f["section"] for f in findings},{"B1","B2"})
        pronunciation = self.call("pronunciation_preview",**request)
        self.assertIn("Lâm Uyển Ny",pronunciation["sections"][0]["text"])
        exported = self.call("pronunciation_export",cutoff=3)
        self.assertEqual(exported["format"],"PRONUNCIATION_DICTIONARY/v1")
        self.assertTrue(exported["characters"][0]["pronunciation"]["confirmed"])
        old_version = exported["version"]
        c = self.state()["characters"][0]
        c["pronunciation"]["hint"]="Cách đọc mới"
        c["pronunciation"]["confirmed"]=False
        self.save(c)
        self.assertNotEqual(self.call("pronunciation_export",cutoff=3)["version"],old_version)
        self.assertEqual(self.call("pronunciation_export",cutoff=3)["characters"],[])
        self.assertEqual(self.store.execute("read",dict(episode=ep,version=version))["script"],script)
        self.assertEqual(json.loads(self.store.execute("library",{})[0]["production"])["version"],version)
        with self.assertRaises(ValueError):
            self.call("character_scan",**{**request,"cutoff":4})
        for action in ("glossary_export","pronunciation_export"):
            with self.subTest(action=action), self.assertRaises(ValueError):
                self.call(action,episode=ep,cutoff=4)
        self.story="other"
        with self.assertRaises(ValueError):
            self.call("character_scan",**request)

    def test_validation_and_duplicate_import_refusal(self):
        for raw in [dict(display=""),dict(display="x",first_chapter=3,known_through=1),
                    dict(display="x",aliases="wrong"),dict(display="x",pronunciation={"variants":[]})]:
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                self.save(raw)
        for payload in [dict(format="unsupported",characters=[]),dict(characters=[{}]),
                        dict(characters=roster()["characters"]*2),dict(story_id="other",**roster())]:
            with self.subTest(payload=payload), self.assertRaises((ValueError,KeyError)):
                self.preview(payload)
        self.assertEqual(self.state()["revision"],0)
        actual_roster = build_roster([{"chapter_order":1,"characters":[{
            "id":"CH1","name":"林婉儿","romanized_name":"Lin Waner","aliases":[],"facts":[]}]}])
        request,proposed = self.preview(actual_roster)
        self.apply(request,proposed,["new"])
        self.assertEqual(self.state()["characters"][0]["references"],["c1.CH1"])
        recap = dict(format="story_memory_recap/v0",covers_chapters=[1,8],**roster())
        with self.assertRaises(ValueError):
            self.preview(recap,through=1)
        request,proposed = self.preview(recap,reference="recap",through=8)
        self.assertEqual(proposed["proposals"][0]["status"],"conflict")

    def test_shared_names_and_pronunciation_conflicts_are_advisory(self):
        first = character()
        first["confirmed"] = True
        first["pronunciation"] = dict(hint="First",aliases=["Shared"],variants={},confirmed=True)
        self.save(first)
        second = character("Lin Waner")
        second.update(original_names=["other-original"],romanized_names=["Other Latin"])
        second["pronunciation"] = dict(hint="Second",aliases=["Shared"],variants={},confirmed=True)
        self.save(second)
        ep,version,_ = self.episode()
        findings = self.call("character_scan",episode=ep,version=version,cutoff=3)["findings"]
        self.assertIn("ambiguous_name",{f["kind"] for f in findings})
        script = {"sections":[{"beat_id":"B1","text":"Shared đi về."}]}
        result = characters.pronunciation_preview(script,self.state()["characters"])
        self.assertEqual(result["sections"],script["sections"])
        self.assertIn("Shared",result["ambiguous"])
        records = self.state()["characters"]
        records[1]["pronunciation"]["aliases"] = ["shared"]
        result = characters.pronunciation_preview(script,records)
        self.assertEqual(result["sections"],script["sections"])
        self.assertTrue({"Shared","shared"}.issubset(result["ambiguous"]))

    def test_existing_cutoff_cannot_be_lowered_by_manual_edit(self):
        payload = roster(first=1)
        payload["characters"][0]["refs"] = [{"chapter_order":8,"ref":"c8.CH1","passage_id":"p1"}]
        request, proposed = self.preview(payload,through=8)
        self.apply(request,proposed,["new"])
        saved = self.state()["characters"][0]
        before = copy.deepcopy(self.state())
        for through in (1,7,None):
            edited = copy.deepcopy(saved)
            edited.update(known_through=through,notes="ordinary edit",first_chapter=1,references=[])
            with self.subTest(through=through),self.assertRaises(ValueError):
                self.save(edited)
            self.assertEqual(self.state(),before)
        saved["notes"] = "Đã sửa ghi chú"
        self.save(saved)
        self.assertEqual(self.call("glossary_export",cutoff=7)["characters"],[])
        self.assertEqual(len(self.call("glossary_export",cutoff=8)["characters"]),1)
        self.assertEqual(json.loads(self.state()["characters"][0]["references"][0])["chapter_order"],8)

    def test_artifact_reference_evidence_and_unknown_provenance_are_conservative(self):
        for reference in ("c9.CH1","book::9::p1",{"chapter_order":9,"ref":"p1"},
                          {"chapter":9},{"chapter_range":[1,9]},{"source_key":"book::9::p1"}):
            payload = roster()
            payload["characters"][0]["source_refs"] = [reference]
            with self.subTest(reference=reference),self.assertRaises(ValueError):
                self.preview(payload,through=3)
        payload = roster()
        payload["characters"][0]["refs"] = [{"ref":"unverifiable"}]
        request,proposed = self.preview(payload,through=8)
        self.apply(request,proposed,["new"])
        saved = self.state()["characters"][0]
        self.assertFalse(saved["scope_verified"])
        self.assertEqual(self.call("glossary_export",cutoff=8)["characters"],[])
        saved["confirmed"] = True
        saved["notes"] = "Still unverifiable"
        self.save(saved)
        self.assertEqual(self.call("glossary_export",cutoff=8)["characters"],[])
        # Existing pre-fix imported records lack per-source cutoff evidence.
        with closing(sqlite3.connect(self.path)) as db,db:
            metadata = json.loads(db.execute("SELECT metadata FROM stories WHERE id='book'").fetchone()[0])
            c = metadata["character_workspace"]["characters"][0]
            c["references"] = ["c1.CH1"]
            c["imports"][0].pop("known_through")
            c["imports"][0].pop("cutoff_verified")
            db.execute("UPDATE stories SET metadata=? WHERE id='book'",(json.dumps(metadata),))
        saved = self.state()["characters"][0]
        saved["notes"] = "ordinary manual edit"
        self.save(saved)
        self.assertEqual(self.call("pronunciation_export",cutoff=8)["characters"],[])
        self.assertEqual(self.call("glossary_export",cutoff=8)["characters"],[])

    def test_pronunciation_ambiguity_includes_unconfirmed_identities_and_exports(self):
        first = character()
        first["pronunciation"] = dict(hint="Cách đọc đã duyệt",aliases=["Shared"],variants={"demo":"Read"},confirmed=True)
        self.save(first)
        second = character("Other identity")
        second.update(original_names=["other"],romanized_names=["Other Latin"],aliases=["shared"],references=["c1.CH2"])
        self.save(second)
        records = self.state()["characters"]
        script = {"sections":[{"beat_id":"B1","text":"Shared và shared. Lâm Uyển Nhi về."}]}
        preview = characters.pronunciation_preview(script,records)
        self.assertIn("Shared và shared.",preview["sections"][0]["text"])
        self.assertIn("Cách đọc đã duyệt",preview["sections"][0]["text"])
        exported = self.call("pronunciation_export",cutoff=1)
        self.assertEqual(exported["conflicts"],preview["conflicts"])
        self.assertEqual(exported["rules"],preview["rules"])
        self.assertFalse(any(rule["normalized_name"] == "shared" for rule in exported["rules"]))
        self.assertNotIn("Shared",exported["characters"][0]["pronunciation"]["aliases"])
        # Two identities sharing a display are ambiguous even with identical hints.
        second = self.state()["characters"][1]
        second["display"] = first["display"]
        second["pronunciation"] = first["pronunciation"]
        self.save(second)
        exported = self.call("pronunciation_export",cutoff=1)
        self.assertEqual(exported["characters"],[])
        self.assertEqual(exported["rules"],[])
        self.assertEqual(characters.pronunciation_preview(script,self.state()["characters"])["sections"],script["sections"])
