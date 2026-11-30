"""Offline production-path acceptance tests for PFS-02B Episode Evidence Pack integration."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest import mock

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(REPO / "tests" / "llm_infra"))

from fixtures import Error, settings as gemini_settings  # noqa: E402
from test_story_pipeline_v0 import FakeModel, PASSAGE_TEXT, PLAN, SCRIPT, brief_json, test_profile  # noqa: E402

from tools.llm_infra.model_capabilities_v1 import ModelCapability, check_context_admission  # noqa: E402
from tools.llm_infra.pipeline_clients import build_adapter  # noqa: E402
from tools.llm_infra.quota_state import QuotaStateStore  # noqa: E402
from tools.llm_infra.resilience import ResilienceLimits, active_dispatch_context  # noqa: E402
from tools.llm_infra.routing_policy import RoutingPolicy, Tier  # noqa: E402
from tools.llm_infra.unified_router import ObservedGeminiClient, UnifiedLLMClient  # noqa: E402
from tools.story_memory.memory_v0 import StoryMemory  # noqa: E402
from tools.story_pipeline import evidence_pack, run_pipeline, run_story, stages  # noqa: E402
from tools.story_pipeline.llm import CallLog, GeminiLLMClient, ScriptedLLMClient  # noqa: E402
from tools.story_pipeline.source import Chapter, Passage, StoryScope, load_scope  # noqa: E402
from tools.story_retrieval.retrieval_v0 import DenseE5RetrieverV0  # noqa: E402


class _KeywordDense:
    """Deterministic unit-vector encoder over simple domain stems for offline C3 tests."""

    def __call__(self, texts):
        vecs = []
        for text in texts:
            low = text.casefold()
            vec = [
                1.0 if any(k in low for k in ("amane", "雨", "傘", "ô", "xích đu", "công viên", "mưa")) else 0.05,
                1.0 if any(k in low for k in ("khóa", "cửa", "mở", "đóng", "locked", "open")) else 0.05,
                1.0 if any(k in low for k in ("bồn", "nhập viện", "vết", "máu", "thương")) else 0.05,
                1.0 if any(k in low for k in ("mahiru", "真昼", "thiên thần", "hàng xóm")) else 0.05,
            ]
            norm = sum(x * x for x in vec) ** 0.5
            vecs.append(tuple(x / norm for x in vec))
        return vecs


def _make_scope_from_texts(story_id: str, chapters_spec: dict[int, list[tuple[str, str]]], *, lang: str = "ja") -> StoryScope:
    chapters = []
    for order in sorted(chapters_spec):
        passages = tuple(Passage(pid, text) for pid, text in chapters_spec[order])
        version = hashlib.sha256(f"{story_id}:{order}".encode("utf-8")).hexdigest()
        chapters.append(Chapter(order, f"doc-{story_id}-{order}", f"Ch {order}", passages, version))
    return StoryScope(story_id, lang, tuple(chapters))


def _make_brief_for_custom(order: int, ch_spec: list[tuple[str, str]], *, core_pids=("1.1",), extra_pids=()) -> dict:
    core_pid = f"{order}.1" if core_pids == ("1.1",) else core_pids[0]
    q = dict(ch_spec)[core_pid][:10]
    supp_pid = extra_pids[0] if extra_pids else core_pid
    sq = dict(ch_spec)[supp_pid][:10]
    return {
        "chapter_order": order,
        "chapter_summary": f"Amane khóa cửa hoặc giúp đỡ ở chương {order}.",
        "characters": [
            {"id": "CH1", "name": "周", "romanized_name": "Amane", "aliases": [],
             "facts": [{"text": "Học sinh năm nhất", "evidence": [supp_pid], "quote": sq, "epistemic": "EXPLICIT"}]},
            {"id": "CH2", "name": "真昼", "romanized_name": "Mahiru", "aliases": [], "facts": []},
        ],
        "relationships": [{"between": ["CH1", "CH2"], "state": "Hàng xóm", "evidence": [core_pid],
                           "quote": q, "epistemic": "EXPLICIT"}],
        "events": [
            {"id": "E1", "summary": "Amane khóa cửa và nhường ô trong mưa", "participants": ["CH1", "CH2"],
             "location": "công viên", "importance": "CORE",
             "motivation": {"text": None, "status": "UNKNOWN"}, "consequence": None,
             "evidence": [core_pid], "quote": q, "epistemic": "EXPLICIT"},
            {"id": "E2", "summary": "Amane trò chuyện ngắn với Mahiru", "participants": ["CH1", "CH2"],
             "location": "công viên", "importance": "SUPPORTING",
             "motivation": {"text": None, "status": "UNKNOWN"}, "consequence": None,
             "evidence": [supp_pid], "quote": sq, "epistemic": "EXPLICIT"},
        ],
        "unknowns": ["Vì sao tâm trạng thay đổi"],
        "forbidden_inferences": ["Mahiru đã tỏ tình"],
        "ending_state": "Amane trở về.",
        "closing_hook": {"text": None, "quote": None, "evidence": []},
    }


class EvidencePackIntegrationTests(unittest.TestCase):
    def test_advisory_identity_survives_corrections_and_owner_review(self):
        scope = load_scope(run_pipeline.DEFAULT_MANIFEST, (1, 1))
        original = brief_json(1)
        facts = original["characters"][0]["facts"]
        facts.append({**facts[0], "text": "Mang theo ô"})
        original["relationships"].append({**original["relationships"][0], "state": "Bạn cùng trường"})
        refs = ["c1.CH1.F1", "c1.CH1.F2", "c1.R1", "c1.R2"]
        citation = {"passage_id": "1.2", "quote": PASSAGE_TEXT["1.2"][:12]}

        class IdentityModel(FakeModel):
            def __call__(self, stage, system, user):
                if stage == "brief":
                    return json.dumps(original, ensure_ascii=False)
                if stage == "brief_check":
                    return json.dumps({
                        "findings": [{"ref": ref, "verdict": "NOT_SUPPORTED", "explanation": "sai",
                                      "corrected_text": None, "corrected_label": None} for ref in removals],
                        "coverage_gaps": [{"kind": "REVIEW", "ref": ref, "claim": ref,
                                           "epistemic": "EXPLICIT", "evidence": [citation]} for ref in refs],
                    })
                return super().__call__(stage, system, user)

        for source in ("fidelity", "owner", "both", "edited_survivors"):
            with self.subTest(source=source), tempfile.TemporaryDirectory() as tmp:
                out = Path(tmp)
                removals = refs[::2] if source != "owner" else []
                run_pipeline.run(ScriptedLLMClient(IdentityModel()), scope, test_profile(), out,
                                 stop_after="brief", evidence_mode="lexical", max_repairs=0)
                if source != "fidelity":
                    # In the combined case, delete the now-first surviving items in a second stage.
                    form = out / "brief_review_form.md"
                    edits = ([f"- [x] sai [ ] bỏ `{ref}` → Đã sửa" for ref in refs[::2]]
                             if source == "edited_survivors" else
                             [f"- [ ] sai [x] bỏ `{ref}`" for ref in refs[::2]])
                    form.write_text("\n".join(edits),
                                    encoding="utf-8")
                    run_pipeline.run(ScriptedLLMClient(IdentityModel()), scope, test_profile(), out,
                                     resume=True, stop_after="plan", evidence_mode="lexical", max_repairs=0)
                pack = json.loads((out / "episode_evidence.json").read_text(encoding="utf-8"))
                gaps = pack["current_episode"]["coverage_gaps"]
                self.assertEqual(len(gaps), 4)
                for index, gap in enumerate(gaps):
                    removed = index % 2 == 0 or source == "both"
                    self.assertEqual(gap["ref"], None if removed else refs[index - 1])
                    self.assertEqual(gap["original_ref"], refs[index])
                    if removed:
                        self.assertTrue(any("removed" in note for note in gap["notes"]))
                    self.assertTrue(gap["advisory_only"])
                    self.assertEqual(gap["evidence"][0]["quote"], citation["quote"])
                self.assertFalse(evidence_pack.validate_evidence_pack(pack))
                # Replay the saved owner rounds and cached check without losing the original identity.
                run_pipeline.run(ScriptedLLMClient(IdentityModel()), scope, test_profile(), out,
                                 resume=True, stop_after="plan", evidence_mode="lexical", max_repairs=0)
                self.assertEqual(json.loads((out / "episode_evidence.json").read_text(encoding="utf-8"))[
                    "current_episode"]["coverage_gaps"], gaps)

    def test_captured_grounding_prompts_are_consistent_and_legacy_bytes_unchanged(self):
        scope = load_scope(run_pipeline.DEFAULT_MANIFEST, (1, 1))

        class CaptureModel(FakeModel):
            def __init__(self):
                super().__init__()
                self.captured = {}

            def __call__(self, stage, system, user):
                self.captured[stage] = (system, user)
                if stage == "brief_check":
                    return json.dumps({"findings": [], "coverage_gaps": []})
                return super().__call__(stage, system, user)

        with tempfile.TemporaryDirectory() as tmp:
            models = {}
            for mode in ("legacy", "lexical"):
                model = models[mode] = CaptureModel()
                run_pipeline.run(ScriptedLLMClient(model), scope, test_profile(), Path(tmp) / mode,
                                 stop_after="script", evidence_mode=mode, max_repairs=0)
                pack = (None if mode == "legacy" else json.loads(
                    (Path(tmp) / mode / "episode_evidence.json").read_text(encoding="utf-8")))
                if pack is not None:
                    self.assertIn("grounding_prompts_sha256", pack["fingerprints"]["inputs"])
                    old_inputs = dict(pack["fingerprints"]["inputs"])
                    del old_inputs["grounding_prompts_sha256"]
                    # Emulate a previously valid pack/dependency from before the grounding fix.
                    pack["fingerprints"]["inputs"] = old_inputs
                    pack["fingerprints"]["pack_sha256"] = evidence_pack._compute_pack_sha256(pack)
                    directory = Path(tmp) / mode
                    (directory / "episode_evidence.json").write_text(json.dumps(pack), encoding="utf-8")
                    manifest_path = directory / "run_manifest.json"
                    saved = json.loads(manifest_path.read_text(encoding="utf-8"))
                    saved["artifact_dependencies"]["episode_evidence"].update(
                        inputs_sha256=evidence_pack.canonical_sha256(old_inputs),
                        pack_sha256=pack["fingerprints"]["pack_sha256"])
                    manifest_path.write_text(json.dumps(saved), encoding="utf-8")
                    resumed = run_pipeline.run(
                        ScriptedLLMClient(model), scope, test_profile(), directory,
                        resume=True, stop_after="script", evidence_mode=mode, max_repairs=0)
                    self.assertFalse(resumed["evidence_pack"]["reused"])
                    pack = json.loads((directory / "episode_evidence.json").read_text(encoding="utf-8"))
                stages.run_revision(ScriptedLLMClient(model), scope, [brief_json(1)], PLAN, SCRIPT,
                                    [], [], test_profile(), CallLog(), 0, 2, evidence_pack=pack)
            for stage in ("plan", "script", "revise"):
                system, user = models["lexical"].captured[stage]
                self.assertNotIn("only truth boundary", system)
                self.assertNotIn("must come from the briefs", system)
                self.assertNotIn("anything the briefs do not contain", system)
                self.assertNotIn("Story Briefs (truth boundary)", user)
                self.assertIn("even when absent from the Briefs", system)
                self.assertIn("hypotheses", system)
                self.assertIn("BACKGROUND ONLY", system)
                self.assertIn("Story Memory", system)
                self.assertIn(PASSAGE_TEXT["1.2"], user)
            invalid_plan = json.loads(json.dumps(PLAN))
            invalid_plan["beats"][0]["event_refs"] = ["c1.E999"]
            self.assertTrue(any("c1.E999" in error for error in stages.plan_semantic_errors(
                invalid_plan, [brief_json(1)], test_profile())))
            # Complete captured requests from the reviewed baseline, including rendered schemas.
            expected_hashes = {
                "plan": "97186dd41b6415e4c925fc2c355e2f92a7a7f92d5af99a0574f7cb5b08f8c5d4",
                "script": "3990b88f66507390667574b201c52e0cb2ebd4fcc0668310b2b4a458186cf5d1",
                "revise": "40114c074b7a3dcc6405d645235a71c7a198162c0b318d600754f354429ad7ed",
            }
            for stage, expected in expected_hashes.items():
                request = models["legacy"].captured[stage]
                self.assertEqual(evidence_pack.canonical_sha256(request), expected)

    def test_advisory_identity_missing_or_ambiguous_keeps_sources_without_resolving_ref(self):
        scope = load_scope(run_pipeline.DEFAULT_MANIFEST, (1, 1))
        original = brief_json(1)
        original["characters"][0]["facts"] *= 2

        class DuplicateModel(FakeModel):
            def __call__(self, stage, system, user):
                if stage == "brief":
                    return json.dumps(original)
                if stage == "brief_check":
                    findings = [{
                        "ref": "c1.CH1.F2", "verdict": "NOT_SUPPORTED", "explanation": "sai",
                        "corrected_text": None, "corrected_label": None}]
                    if converge:
                        findings.insert(0, {"ref": "c1.CH1.F1", "verdict": "NOT_SUPPORTED",
                                            "explanation": "sai", "corrected_label": None,
                                            "corrected_text": original["characters"][0]["facts"][1]["text"]})
                    return json.dumps({"findings": findings, "coverage_gaps": [{
                            "kind": "REVIEW", "ref": "c1.CH1.F1", "claim": "Kiểm tra",
                            "epistemic": "EXPLICIT", "evidence": [{
                                "passage_id": "1.2", "quote": PASSAGE_TEXT["1.2"][:12]}]}]})
                return super().__call__(stage, system, user)

        for converge in (False, True):
            with self.subTest(converge=converge), tempfile.TemporaryDirectory() as tmp:
                if converge:
                    original["characters"][0]["facts"][1] = {
                        **original["characters"][0]["facts"][0], "text": "Mang theo ô"}
                out = Path(tmp)
                run_pipeline.run(ScriptedLLMClient(DuplicateModel()), scope, test_profile(), out,
                                 stop_after="plan", evidence_mode="lexical", max_repairs=0)
                pack = json.loads((out / "episode_evidence.json").read_text(encoding="utf-8"))
                gap = pack["current_episode"]["coverage_gaps"][0]
                self.assertIsNone(gap["ref"])
                self.assertEqual(gap["original_ref"], "c1.CH1.F1")
                self.assertIn("original_ref_identity_ambiguous_or_untracked", gap["notes"])
                # A standalone caller with no original-snapshot lineage must also fail closed.
                checked = json.loads((out / "brief_check/chapter_001.json").read_text(encoding="utf-8"))
                pack = evidence_pack.build_episode_evidence_pack(
                    scope=scope, briefs=[original], background=(), all_briefs=[original], profile=test_profile(),
                    coverage_results={1: checked}, requested_mode="lexical")
                gap = pack["current_episode"]["coverage_gaps"][0]
                self.assertIsNone(gap["ref"])
                self.assertEqual(gap["original_ref"], "c1.CH1.F1")
                self.assertIn("original_ref_identity_unavailable", gap["notes"])
                self.assertTrue(gap["advisory_only"])
                self.assertEqual(gap["evidence"][0]["passage_id"], "1.2")
                self.assertIn(PASSAGE_TEXT["1.2"], [p["text"] for p in pack["current_episode"]["passages"]])

    def test_current_episode_core_coverage_errors_memory_isolation_and_fidelity_preservation(self):
        ch1 = load_scope(run_pipeline.DEFAULT_MANIFEST, (1, 1))
        chapter = ch1.chapters[0]
        p_core = chapter.passages[1].passage_id  # "1.2"
        p_gap = chapter.passages[2].passage_id   # "1.3"
        gap_quote = chapter.passages[2].text[:12]

        class CoverageModel(FakeModel):
            def __init__(self, *, malformed: bool = False):
                super().__init__()
                self.malformed = malformed
                self.captured: list[tuple[str, str, str]] = []

            def __call__(self, stage, system, user):
                self.captured.append((stage, system, user))
                if stage == "brief_check":
                    # Include a valid fidelity finding (removes c1.E3) AND coverage advisories.
                    findings = [{"ref": "c1.E3", "verdict": "NOT_SUPPORTED", "explanation": "sai",
                                 "corrected_text": None, "corrected_label": None}]
                    if self.malformed:
                        return json.dumps({"findings": findings, "coverage_gaps": "not_a_list"}, ensure_ascii=False)
                    gaps = [
                        {"kind": "MISSING_CORE", "ref": None, "claim": "Sự kiện cốt lõi còn thiếu",
                         "epistemic": "EXPLICIT", "evidence": [{"passage_id": p_gap, "quote": gap_quote}]},
                        {"kind": "MISSING_CLAIM", "ref": "c1.E3", "claim": "Claim gắn ref đã bị fidelity xóa",
                         "epistemic": "REPORTED", "evidence": [{"passage_id": p_gap, "quote": gap_quote}]},
                        {"kind": "MISSING_EVIDENCE", "ref": "c1.E1", "claim": "Thiếu dẫn chứng chi tiết",
                         "epistemic": "EXPLICIT", "evidence": [{"passage_id": p_core, "quote": PASSAGE_TEXT[p_core][:10]}]},
                        {"kind": "CORE_PRIORITY", "ref": "c1.E2", "claim": "E2 đáng lẽ là CORE",
                         "epistemic": "EXPLICIT", "evidence": [{"passage_id": p_core, "quote": PASSAGE_TEXT[p_core][:10]}]},
                        {"kind": "REVIEW", "ref": "c1.E2", "claim": "Cần người kiểm chứng thêm",
                         "epistemic": "SPECULATION", "evidence": [{"passage_id": p_gap, "quote": gap_quote}]},
                    ]
                    return json.dumps({"findings": findings, "coverage_gaps": gaps}, ensure_ascii=False)
                return super().__call__(stage, system, user)

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            memory = StoryMemory(root / "mem", ch1.story_id)
            model = CoverageModel(malformed=False)
            out_ok = root / "run_ok"
            manifest = run_pipeline.run(
                ScriptedLLMClient(model), ch1, test_profile(), out_ok,
                memory=memory, stop_after="script", evidence_mode="lexical", max_repairs=0,
            )
            self.assertEqual(manifest["status"], "STOPPED_AFTER_SCRIPT")
            self.assertEqual(manifest["settings"]["evidence_mode"], "lexical")
            pack = json.loads((out_ok / "episode_evidence.json").read_text(encoding="utf-8"))
            self.assertEqual(pack["version"], evidence_pack.EPISODE_EVIDENCE_VERSION)
            self.assertEqual(pack["current_episode"]["coverage_status"], "checked")
            # All 5 M7 gap kinds distinguishable & dangling ref c1.E3 cleared after fidelity removal!
            gaps = pack["current_episode"]["coverage_gaps"]
            self.assertEqual([g["kind"] for g in gaps],
                             ["MISSING_CORE", "MISSING_CLAIM", "MISSING_EVIDENCE", "CORE_PRIORITY", "REVIEW"])
            self.assertIsNone(gaps[1]["ref"])
            self.assertIn("original_ref_removed_by_fidelity", gaps[1]["notes"])
            # Story Memory brief must NOT be mutated by advisory gaps or fidelity corrections.
            stored_mem = memory.get_brief(1, chapter.version, manifest["brief_fingerprint"])
            self.assertEqual(len(stored_mem["events"]), len(brief_json(1)["events"]))

            # Chapter 1 works with explicit empty historical context (0 future/earlier passages).
            self.assertEqual(pack["historical_context"]["cutoff_chapter"], 0)
            self.assertEqual(pack["historical_context"]["empty_reason"], "first_chapter_no_history")
            self.assertEqual(pack["historical_context"]["passages"], [])
            self.assertEqual(pack["retrieval"]["actual_mode"], "none")

            # Verify CORE source passage + grounding instructions reached BOTH Planner and Writer!
            for stg in ("plan", "script"):
                sys_txt, usr_txt = next((s, u) for name, s, u in model.captured if name == stg)
                self.assertIn("Evidence-aware grounding rules", sys_txt)
                self.assertIn("CURRENT-EPISODE SOURCE EVIDENCE", usr_txt)
                self.assertIn(PASSAGE_TEXT[p_core], usr_txt)
                self.assertIn(PASSAGE_TEXT[p_gap], usr_txt)
                self.assertIn("MISSING_CORE", usr_txt)
                self.assertIn("HISTORICAL CONTEXT", usr_txt)

            # Malformed M7 advisory MUST preserve valid fidelity findings and record coverage_errors.
            bad_model = CoverageModel(malformed=True)
            out_bad = root / "run_malformed"
            m_bad = run_pipeline.run(
                ScriptedLLMClient(bad_model), ch1, test_profile(), out_bad,
                stop_after="plan", evidence_mode="lexical", max_repairs=0,
            )
            self.assertEqual(m_bad["brief_check"]["1"]["findings"], 1)
            self.assertEqual([a["ref"] for a in m_bad["brief_check"]["1"]["applied"]], ["c1.E3"])
            bad_pack = json.loads((out_bad / "episode_evidence.json").read_text(encoding="utf-8"))
            self.assertEqual(bad_pack["current_episode"]["coverage_status"], "invalid_advisory")
            self.assertIn("1", bad_pack["current_episode"]["coverage_errors"])
            self.assertEqual(bad_pack["current_episode"]["coverage_gaps"], [])
            # Corrupt optional metadata in a saved check, then keep the same valid fidelity correction.
            checkpoint = out_bad / "brief_check" / "chapter_001.json"
            cached_check = json.loads(checkpoint.read_text(encoding="utf-8"))
            cached_check["coverage_errors"] = 7
            checkpoint.write_text(json.dumps(cached_check), encoding="utf-8")
            repaired_bad = run_pipeline.run(
                ScriptedLLMClient(FakeModel()), ch1, test_profile(), out_bad, resume=True,
                stop_after="plan", evidence_mode="lexical", max_repairs=0)
            self.assertEqual([a["ref"] for a in repaired_bad["brief_check"]["1"]["applied"]], ["c1.E3"])

    def test_historical_c3_causality_story_isolation_contradictions_and_lexical_fallback(self):
        # Two distinct stories sharing identical passage IDs ("1.1", "1.2").
        story_a = _make_scope_from_texts("story_alpha", {
            1: [("1.1", "Amane khóa chặt cửa nhà trước khi ra công viên."),
                ("1.2", "Amane mở toang cửa phòng khách trước khi ra công viên."),
                ("1.3", "Chiều hôm đó mưa rất to.")],
            2: [("2.1", "Chương 2 Amane gặp lại Mahiru dưới mưa.")],
            3: [("3.1", "Bí mật chương 3 chưa xảy ra: spoiler tương lai.")],
        })
        story_b = _make_scope_from_texts("story_beta", {
            1: [("1.1", "Nội dung hoàn toàn khác của truyện Beta."),
                ("1.2", "Tình tiết khác của truyện Beta.")],
            2: [("2.1", "Amane khóa cửa trong truyện Beta.")],
        }, lang="vi")

        class InspectingModel(FakeModel):
            def __init__(self, spec_map):
                super().__init__()
                self.spec_map = spec_map
                self.prompts: list[tuple[str, str]] = []

            def __call__(self, stage, system, user):
                if stage == "plan":
                    self.prompts.append((stage, user))
                    refs = list(dict.fromkeys(re.findall(r'"ref": "(c\d+\.E\d+)"', user)))
                    p = json.loads(json.dumps(PLAN))
                    p["hook"]["event_refs"] = refs[:1]
                    p["beats"][0]["event_refs"] = refs[:1]
                    p["beats"][1]["event_refs"] = refs[1:]
                    return json.dumps(p, ensure_ascii=False)
                if stage == "script":
                    self.prompts.append((stage, user))
                if stage == "brief":
                    order = int(re.search(r"Chapter order: (\d+)", user).group(1))
                    return json.dumps(_make_brief_for_custom(order, self.spec_map[order]), ensure_ascii=False)
                return super().__call__(stage, system, user)

        import re
        spec_a = {c.order: [(p.passage_id, p.text) for p in c.passages] for c in story_a.chapters}
        spec_b = {c.order: [(p.passage_id, p.text) for p in c.passages] for c in story_b.chapters}

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            cache_dir = root / "emb_cache"
            dense_a = DenseE5RetrieverV0(encoder=_KeywordDense(), cache_dir=cache_dir)
            dense_b = DenseE5RetrieverV0(encoder=_KeywordDense(), cache_dir=cache_dir)

            # Run Story A episode 2 -> strict causal cutoff <= 1, and verify direct _assemble_historical_context
            # drops any injected future chapter 3 cleanly without leaking spoilers.
            scope_a_ep2 = StoryScope(story_a.story_id, story_a.source_language, (story_a.chapters[1],))
            model_a = InspectingModel(spec_a)
            m_a = run_pipeline.run(
                ScriptedLLMClient(model_a), scope_a_ep2, test_profile(), root / "run_a",
                background=(story_a.chapters[0],),
                stop_after="script", evidence_mode="adaptive", dense_retriever=dense_a, max_repairs=0,
            )
            pack_direct = evidence_pack.build_episode_evidence_pack(
                scope=scope_a_ep2, briefs=[_make_brief_for_custom(2, spec_a[2])],
                background=(story_a.chapters[0], story_a.chapters[2]),
                all_briefs=[_make_brief_for_custom(1, spec_a[1]), _make_brief_for_custom(3, spec_a[3])],
                profile=test_profile(), coverage_results={2: {"findings": [], "coverage_gaps": []}},
                requested_mode="lexical",
            )
            self.assertNotIn("spoiler tương lai", json.dumps(pack_direct, ensure_ascii=False))
            self.assertTrue(all(p["chapter_order"] <= 1 for p in pack_direct["historical_context"]["passages"]))
            pack_a = json.loads((root / "run_a" / "episode_evidence.json").read_text(encoding="utf-8"))
            self.assertEqual(pack_a["retrieval"]["requested_mode"], "adaptive")
            self.assertEqual(pack_a["retrieval"]["actual_mode"], "adaptive")
            self.assertIsNone(pack_a["retrieval"]["fallback_reason"])
            hist_pids_a = {p["passage_id"] for p in pack_a["historical_context"]["passages"]}
            self.assertTrue(hist_pids_a)
            self.assertTrue(all(p["chapter_order"] <= 1 for p in pack_a["historical_context"]["passages"]))
            # Spoiler from ch3 must never leak!
            plan_user = next(u for s, u in model_a.prompts if s == "plan")
            script_user = next(u for s, u in model_a.prompts if s == "script")
            self.assertNotIn("spoiler tương lai", plan_user)
            self.assertNotIn("spoiler tương lai", script_user)
            # Contradiction pair ("1.1" locked vs "1.2" unlocked) linked atomically via required_groups.
            hist_by_pid = {p["passage_id"]: p for p in pack_a["historical_context"]["passages"]}
            self.assertTrue({"1.1", "1.2"} <= hist_by_pid.keys())
            self.assertTrue(set(hist_by_pid["1.1"]["required_groups"]) & set(hist_by_pid["1.2"]["required_groups"]))
            # Advisory completeness preserves advisory_only=True.
            self.assertTrue(all(r["advisory_only"] is True for r in pack_a["historical_context"]["advisory_completeness"]))

            # Story B overlapping passage ID "1.1" keeps distinct source_key and isolated cache folder!
            scope_b_ep2 = StoryScope(story_b.story_id, story_b.source_language, (story_b.chapters[1],))
            model_b = InspectingModel(spec_b)
            run_pipeline.run(
                ScriptedLLMClient(model_b), scope_b_ep2, test_profile(), root / "run_b",
                background=(story_b.chapters[0],),
                stop_after="script", evidence_mode="adaptive", dense_retriever=dense_b, max_repairs=0,
            )
            pack_b = json.loads((root / "run_b" / "episode_evidence.json").read_text(encoding="utf-8"))
            self.assertTrue((cache_dir / "story_alpha").is_dir())
            self.assertTrue((cache_dir / "story_beta").is_dir())
            keys_a = {p["source_key"] for p in pack_a["historical_context"]["passages"]}
            keys_b = {p["source_key"] for p in pack_b["historical_context"]["passages"]}
            self.assertTrue(keys_a.isdisjoint(keys_b))
            self.assertNotIn("Nội dung hoàn toàn khác", json.dumps(pack_a, ensure_ascii=False))

            # Missing dense encoder triggers explicit lexical fallback without downloading weights!
            with mock.patch("tools.story_pipeline.evidence_pack._load_offline_dense_retriever",
                            return_value=(None, "lexical", "local_dense_weights_unavailable")):
                run_pipeline.run(
                    ScriptedLLMClient(InspectingModel(spec_a)), scope_a_ep2, test_profile(), root / "run_fallback",
                    background=(story_a.chapters[0],),
                    stop_after="brief", evidence_mode="adaptive", max_repairs=0,
                )
            fb_pack = json.loads((root / "run_fallback" / "episode_evidence.json").read_text(encoding="utf-8"))
            self.assertEqual(fb_pack["retrieval"]["requested_mode"], "adaptive")
            self.assertEqual(fb_pack["retrieval"]["actual_mode"], "lexical")
            self.assertEqual(fb_pack["retrieval"]["fallback_reason"], "local_dense_weights_unavailable")

    def test_budget_overflow_atomic_pruning_resume_invalidation_and_resilience_compat(self):
        scope = load_scope(run_pipeline.DEFAULT_MANIFEST, (1, 1))
        ch1 = scope.chapters[0]

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)

            # 1. Essential P1 overflow stops BEFORE Planner/Writer provider dispatch!
            dispatched = []

            class SpyModel(FakeModel):
                def __call__(self, stage, system, user):
                    if stage in ("plan", "script"):
                        dispatched.append(stage)
                    return super().__call__(stage, system, user)

            tiny_client = ScriptedLLMClient(SpyModel())
            tiny_client.evidence_context_tokens = 4700  # 4096 output + 512 repair = 4608 -> P1 won't fit!
            # Cache prerequisites so the overflow invocation must send zero requests at all.
            run_pipeline.run(ScriptedLLMClient(FakeModel()), scope, test_profile(), root / "run_overflow",
                             stop_after="brief", evidence_mode="lexical", max_repairs=0)
            m_overflow = run_pipeline.run(
                tiny_client, scope, test_profile(), root / "run_overflow",
                stop_after="script", evidence_mode="lexical", max_repairs=0, resume=True,
            )
            self.assertEqual(m_overflow["status"], "FAILED")
            self.assertIn("EVIDENCE_BUDGET_OVERFLOW", m_overflow["error"])
            self.assertEqual(dispatched, [])
            self.assertEqual(tiny_client.calls, [])
            self.assertEqual(m_overflow["evidence_overflow"]["code"], "EVIDENCE_BUDGET_OVERFLOW")

            # 2. Deterministic pruning of optional P2/P4 passages while keeping P1 & atomic multi-passage sets intact.
            long_ch = Chapter(
                1, ch1.document_id, ch1.title,
                (
                    Passage("1.1", "P1 CORE passage A " + ("a " * 60)),
                    Passage("1.2", "P1 CORE passage B " + ("b " * 60)),
                    Passage("1.3", "P2 paired C " + ("c " * 140)),
                    Passage("1.4", "P2 paired D " + ("d " * 140)),
                    Passage("1.5", "P4 minor filler E " + ("e " * 320)),
                ),
                ch1.version,
            )
            long_scope = StoryScope("story_prune", "ja", (long_ch,))
            custom_brief = {
                "chapter_order": 1,
                "chapter_summary": "Amane gặp Mahiru.",
                "characters": [
                    {"id": "CH1", "name": "周", "romanized_name": "Amane", "aliases": [],
                     "facts": [{"text": "Học sinh", "evidence": ["1.5"], "quote": "P4 minor", "epistemic": "EXPLICIT"}]},
                    {"id": "CH2", "name": "真昼", "romanized_name": "Mahiru", "aliases": [], "facts": []},
                ],
                "relationships": [],
                "events": [
                    {"id": "E1", "summary": "Sự kiện cốt lõi", "participants": ["CH1"], "location": None,
                     "importance": "CORE", "motivation": {"text": None, "status": "UNKNOWN"}, "consequence": None,
                     "evidence": ["1.1", "1.2"], "quote": "P1 CORE", "epistemic": "EXPLICIT"},
                    {"id": "E2", "summary": "Sự kiện phụ cần đủ bộ", "participants": [], "location": None,
                     "importance": "SUPPORTING", "motivation": {"text": None, "status": "UNKNOWN"}, "consequence": None,
                     "evidence": ["1.3", "1.4"], "quote": "P2 paired", "epistemic": "EXPLICIT"},
                ],
                "unknowns": ["x"], "forbidden_inferences": ["y"],
                "ending_state": "z.", "closing_hook": {"text": None, "quote": None, "evidence": []},
            }
            pack_prune = evidence_pack.build_episode_evidence_pack(
                scope=long_scope, briefs=[custom_brief], background=(), all_briefs=[custom_brief],
                profile=test_profile(), coverage_results={1: {"findings": [], "coverage_gaps": []}},
                requested_mode="lexical",
            )
            fake_c = SimpleNamespace(provider="scripted", name="scripted", evidence_context_tokens=5250,
                                     evidence_max_output_tokens=4096)
            section, budget_rep = evidence_pack.select_and_budget_evidence(
                pack_prune, client=fake_c, stage="plan", base_system="sys", base_user="usr",
            )
            repeated_section, repeated_budget = evidence_pack.select_and_budget_evidence(
                pack_prune, client=fake_c, stage="plan", base_system="sys", base_user="usr")
            self.assertEqual((section, budget_rep), (repeated_section, repeated_budget))
            # P1 (1.1 & 1.2) retained atomically; oversized P2 paired set & P4 omitted without splitting P2!
            self.assertIn("story_prune::1::1.1", budget_rep["included_current_keys"])
            self.assertIn("story_prune::1::1.2", budget_rep["included_current_keys"])
            omitted_pids = {o["passage_id"] for o in budget_rep["omitted_optional"]}
            self.assertEqual(omitted_pids & {"1.3", "1.4"} in (set(), {"1.3", "1.4"}), True)
            self.assertIn("1.5", omitted_pids)
            self.assertIn("story_prune::1::1.1", section)

            # 3. Unchanged resume reuses valid episode_evidence.json without calling retrieval again!
            run_dir = root / "run_resume"
            run_pipeline.run(
                ScriptedLLMClient(FakeModel()), scope, test_profile(), run_dir,
                stop_after="script", evidence_mode="lexical", max_repairs=0,
            )
            with mock.patch("tools.story_pipeline.evidence_pack.build_episode_evidence_pack",
                            side_effect=AssertionError("should reuse episode_evidence.json")):
                resumed = run_pipeline.run(
                    ScriptedLLMClient(FakeModel()), scope, test_profile(), run_dir,
                    resume=True, stop_after="script", evidence_mode="lexical", max_repairs=0,
                )
            self.assertTrue(resumed["evidence_pack"]["reused"])

            # Fake existing gate approval -> verify evidence pack change invalidates Plan, Script & approval!
            (run_dir / "gate_review_result.json").write_text(json.dumps({
                "status": "SCORED", "reviewer_kind": "human", "official_verdict": "PASS",
                "script_sha256": resumed["artifact_dependencies"]["final"]["script_sha256"],
                "deps_sha256": run_pipeline._deps_sha256(
                    resumed["artifact_dependencies"]["final"]["briefs_sha256"],
                    resumed["artifact_dependencies"]["final"]["plan_sha256"],
                    resumed["artifact_dependencies"]["final"]["evidence_sha256"],
                ),
                "form_sha256": "form-1",
            }), encoding="utf-8")
            with mock.patch("tools.story_pipeline.evidence_pack._load_offline_dense_retriever",
                            return_value=(None, "lexical", "local_dense_weights_unavailable")):
                changed = run_pipeline.run(
                    ScriptedLLMClient(FakeModel()), scope, test_profile(), run_dir,
                    resume=True, stop_after="script", evidence_mode="adaptive", max_repairs=0,
                )
            self.assertFalse(changed["evidence_pack"]["reused"])
            self.assertTrue(any(item["stage"] == "plan" and item["reason"] == "evidence_changed"
                                for item in changed.get("invalidated_artifacts", [])))
            self.assertEqual(changed["approval_state"]["status"], "INVALIDATED")

            # 4. Legacy default & locked execution retain exact existing behavior; locked rejects evidence_mode != legacy.
            with self.assertRaisesRegex(ValueError, "locked run"):
                run_pipeline.run(
                    ScriptedLLMClient(FakeModel()), scope, test_profile(), root / "run_locked_bad",
                    locked=True, evidence_mode="lexical",
                )
            legacy_m = run_pipeline.run(
                ScriptedLLMClient(FakeModel()), scope, test_profile(), root / "run_legacy",
                stop_after="script", max_repairs=0,
            )
            self.assertNotIn("evidence_pack", legacy_m)
            self.assertFalse((root / "run_legacy" / "episode_evidence.json").exists())

            # 5. Compatibility with PFS-01B2 ResilienceBudget & SQLite dispatch_journal + run_story option wiring.
            gem_db = root / "quota.sqlite3"
            fm = FakeModel()

            def gem_ok(_key):
                def generate(**kw):
                    stg = str((active_dispatch_context() or {}).get("stage") or "")
                    text = fm(stg, kw.get("system_instruction", ""), kw.get("user_content", ""))
                    return SimpleNamespace(text=text, usage_metadata=None,
                                           candidates=[SimpleNamespace(finish_reason="STOP")])
                return SimpleNamespace(generate=generate)

            gem_client = ObservedGeminiClient(
                GeminiLLMClient(
                    "gemini-3.8-flash", environ=gemini_settings("p1"), quota_state_path=gem_db,
                    max_transport_retries=0, client_factory=gem_ok, sleep=lambda _s: None,
                    enable_resilience=True, resilience_limits=ResilienceLimits(max_physical_dispatches=6),
                ),
                telemetry=None,
            )
            m_res = run_pipeline.run(
                gem_client, scope, test_profile(), root / "run_gem_ev",
                stop_after="plan", evidence_mode="lexical", max_repairs=0,
            )
            self.assertEqual(m_res["status"], "STOPPED_AFTER_PLAN")
            self.assertTrue(m_res["execution_id"].startswith("exec-"))
            self.assertGreaterEqual(m_res["dispatch_journal"]["total"], 3)

            # run_story rejects locked experimental mode cleanly and executes multi-episode adaptive/lexical season cleanly.
            with mock.patch.dict("os.environ", {"LLM_ROUTING_LOCKED": "1"}):
                self.assertEqual(run_story.main(["--chapters", "1", "--season-dir", str(root / "locked_s"),
                                                 "--evidence-mode", "lexical"]), 2)
            season = run_story.run_season(
                ScriptedLLMClient(FakeModel()), run_pipeline.DEFAULT_MANIFEST, [(1, 1), (2, 2)],
                test_profile(), root / "season_ev", memory=StoryMemory(root / "s_mem", scope.story_id),
                options={"stop_after": "plan", "max_repairs": 0, "evidence_mode": "lexical"},
            )
            self.assertEqual(season["status"], "COMPLETED")
            ep2_pack = json.loads((root / "season_ev" / "ep02_ch2" / "episode_evidence.json").read_text(encoding="utf-8"))
            self.assertEqual(ep2_pack["historical_context"]["cutoff_chapter"], 1)
            self.assertTrue(all(p["chapter_order"] == 1 for p in ep2_pack["historical_context"]["passages"]))

    def test_unified_router_candidate_admission_cli_restore_and_crash_invalidation(self):
        scope = load_scope(run_pipeline.DEFAULT_MANIFEST, (1, 1))
        ch1 = scope.chapters[0]
        from fixtures import groq_settings

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            store = QuotaStateStore(root / "quota.sqlite3")
            m_small = "openai/gpt-oss-20b"
            m_large = "openai/gpt-oss-120b"
            caps = {
                ("groq", m_small): ModelCapability(
                    context_tokens=5000, max_request_tokens=5000, max_input_tokens=800,
                    json_mode="native", reasoning=True, source="test", verified_on="2026-01-01",
                    verification_status="owner_configured", provenance="owner_override",
                ),
                ("groq", m_large): ModelCapability(
                    context_tokens=131072, max_request_tokens=8000, max_input_tokens=60000,
                    json_mode="native", reasoning=True, source="test", verified_on="2026-01-01",
                    verification_status="owner_configured", provenance="owner_override",
                ),
            }
            adapter = build_adapter("groq", groq_settings("org1"), store, model=f"{m_small},{m_large}",
                                    capabilities=caps)
            tier = Tier((f"groq:{m_small}", f"groq:{m_large}"),
                        same_provider_fallback=True, cross_provider_fallback=False, max_output_tokens=2048)
            unified = UnifiedLLMClient(
                RoutingPolicy({"default": "t"}, {"t": tier}, "e" * 64), {"groq": adapter}, capabilities=caps,
            )
            pack = evidence_pack.build_episode_evidence_pack(
                scope=scope, briefs=[brief_json(1)], background=(), all_briefs=[brief_json(1)],
                profile=test_profile(), coverage_results={1: {"findings": [], "coverage_gaps": []}},
                requested_mode="lexical",
            )
            # Small-context candidate fails max_input_tokens (800), while authorized larger-context candidate admits!
            section, rep = evidence_pack.select_and_budget_evidence(
                pack, client=unified, stage="plan", base_system="s" * 3000, base_user="u" * 1000,
            )
            self.assertIn("groq:openai/gpt-oss-120b", rep["admitted_models"])
            self.assertNotIn("groq:openai/gpt-oss-20b", rep["admitted_models"])
            self.assertIn("CURRENT-EPISODE SOURCE EVIDENCE", section)

            # CLI restore_invocation restores saved evidence_mode on resume, while explicit flag overrides cleanly.
            run_dir = root / "cli_run"
            run_pipeline.run(
                ScriptedLLMClient(FakeModel()), scope, test_profile(), run_dir,
                stop_after="plan", evidence_mode="lexical", max_repairs=0,
                invocation={"evidence_mode": "lexical", "chapters": "1", "recap": False},
            )
            parser = run_pipeline.build_parser()
            args_default = parser.parse_args(["--resume", str(run_dir)])
            restored = run_pipeline.restore_invocation(
                args_default, run_pipeline.given_options(run_pipeline.build_parser(), ["--resume", str(run_dir)]),
                run_dir,
            )
            self.assertIn("evidence_mode", restored)
            self.assertEqual(args_default.evidence_mode, "lexical")

            # Legacy resume remains readable in legacy mode, and switching legacy -> lexical invalidates plan.json.
            leg_dir = root / "leg_run"
            run_pipeline.run(
                ScriptedLLMClient(FakeModel()), scope, test_profile(), leg_dir,
                stop_after="script", max_repairs=0,
            )
            leg_resume = run_pipeline.run(
                ScriptedLLMClient(FakeModel()), scope, test_profile(), leg_dir,
                resume=True, stop_after="script", max_repairs=0,
            )
            self.assertNotIn("evidence_pack", leg_resume)
            switched = run_pipeline.run(
                ScriptedLLMClient(FakeModel()), scope, test_profile(), leg_dir,
                resume=True, stop_after="script", evidence_mode="lexical", max_repairs=0,
            )
            self.assertTrue((leg_dir / "episode_evidence.json").is_file())
            self.assertTrue(any(item["stage"] == "plan" and item["reason"] == "evidence_changed"
                                for item in switched.get("invalidated_artifacts", [])))

            # Corrupted episode_evidence.json on resume triggers safe rebuild + downstream invalidation.
            (leg_dir / "episode_evidence.json").write_text("{corrupt", encoding="utf-8")
            repaired = run_pipeline.run(
                ScriptedLLMClient(FakeModel()), scope, test_profile(), leg_dir,
                resume=True, stop_after="script", evidence_mode="lexical", max_repairs=0,
            )
            self.assertFalse(repaired["evidence_pack"]["reused"])
            self.assertTrue(any(item["stage"] == "plan" for item in repaired.get("invalidated_artifacts", [])))

    def test_structurally_corrupt_or_wrong_scope_evidence_rebuilds_on_resume(self):
        scope = load_scope(run_pipeline.DEFAULT_MANIFEST, (1, 1))
        example = json.loads((REPO / "docs/engineering/examples/episode_evidence_pack_v1.json").read_text(encoding="utf-8"))
        self.assertEqual(evidence_pack.validate_evidence_pack(example), [])
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            run_pipeline.run(ScriptedLLMClient(FakeModel()), scope, test_profile(), out,
                             stop_after="plan", evidence_mode="lexical", max_repairs=0)
            path = out / evidence_pack.EVIDENCE_PACK_FILE
            original = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(evidence_pack.validate_evidence_pack(original), [])
            self.assertTrue(original["fingerprints"]["inputs"]["sources"])
            for value in (None, [], {**original, "current_episode": []},
                          {**original, "retrieval": "wrong"}, {**original, "budget": None}):
                with self.subTest(value=value):
                    self.assertTrue(evidence_pack.validate_evidence_pack(value))
                    path.write_text(json.dumps(value), encoding="utf-8")
                    repaired = run_pipeline.run(
                        ScriptedLLMClient(FakeModel()), scope, test_profile(), out, resume=True,
                        stop_after="plan", evidence_mode="lexical", max_repairs=0)
                    self.assertEqual(repaired["status"], "STOPPED_AFTER_PLAN")
                    self.assertFalse(repaired["evidence_pack"]["reused"])
            for change in ("story", "cutoff", "current_chapter", "duplicate"):
                pack = json.loads(json.dumps(original))
                if change == "story":
                    pack["current_episode"]["passages"][0]["story_id"] = "another-story"
                elif change == "cutoff":
                    pack["historical_context"]["cutoff_chapter"] = 3
                elif change == "current_chapter":
                    pack["current_episode"]["passages"][0]["chapter_order"] = 2
                else:
                    pack["current_episode"]["passages"].append(pack["current_episode"]["passages"][0])
                pack["fingerprints"]["pack_sha256"] = evidence_pack._compute_pack_sha256(pack)
                with self.subTest(change=change):
                    self.assertTrue(evidence_pack.validate_evidence_pack(pack))

    def test_repair_growth_overflows_before_a_second_provider_dispatch(self):
        scope = load_scope(run_pipeline.DEFAULT_MANIFEST, (1, 1))
        base = FakeModel()
        def respond(stage, system, user):
            return "x" * 60000 if stage == "plan" else base(stage, system, user)
        client = ScriptedLLMClient(respond)
        client.evidence_context_tokens = 12000
        with tempfile.TemporaryDirectory() as tmp:
            result = run_pipeline.run(client, scope, test_profile(), Path(tmp),
                                      evidence_mode="lexical", stop_after="plan", max_repairs=1)
            self.assertEqual(result["status"], "FAILED")
            self.assertEqual(result["evidence_overflow"]["code"], "EVIDENCE_BUDGET_OVERFLOW")
            self.assertEqual(sum(c["stage"] == "plan" for c in client.calls), 1)
            self.assertIn("attempt2", result["evidence_overflow"]["request_id"])
            self.assertEqual(result["failed_dispatches"][-1]["physical_attempts"], 0)
            pack = json.loads((Path(tmp) / evidence_pack.EVIDENCE_PACK_FILE).read_text(encoding="utf-8"))
            self.assertEqual(len(pack["budget"]["stages"]["plan"]["requests"]), 2)
            self.assertIn("reduce episode scope", result["error"])

    def test_only_admitted_router_candidates_dispatch_and_prompt_json_overhead_counts(self):
        scope = load_scope(run_pipeline.DEFAULT_MANIFEST, (1, 1))
        pack = evidence_pack.build_episode_evidence_pack(
            scope=scope, briefs=[brief_json(1)], background=(), all_briefs=[brief_json(1)],
            profile=test_profile(), coverage_results={}, requested_mode="lexical")
        dispatched = []
        adapter = SimpleNamespace(
            allows=lambda m: True, availability=lambda *a: (None, None),
            complete=lambda **kw: dispatched.append(kw["model"]) or {"raw_content": "{}"})
        caps = {("groq", name): ModelCapability(ctx, None, "native", True, "test", "2026-11-30")
                for name, ctx in (("small", 300), ("large", 30000))}
        policy = RoutingPolicy({"default": "t"}, {"t": Tier(("groq:small", "groq:large"), False, 128)})
        router = UnifiedLLMClient(policy, {"groq": adapter}, capabilities=caps)
        evidence_pack.select_and_budget_evidence(pack, client=router, stage="plan", base_system="s", base_user="u")
        evidence_pack.EvidenceAdmittedClient(router, pack, "plan").complete(system="s", user="u", request_id="plan:x")
        self.assertEqual(dispatched, ["large"])
        self.assertEqual(len(list(router.candidates(policy.tier_for("plan")))), 2)
        from tools.llm_infra.pipeline_clients import JSON_PROMPT
        cap = ModelCapability(30000, None, "prompt", None, "test", "2026-11-30")
        _, rows = evidence_pack._admitted_by_any([("cloudflare", "test", cap, 128)], system="s", user="u")
        actual = check_context_admission("cloudflare", "test", cap, system="s", user="u", extra=JSON_PROMPT,
                                         reserved_output_tokens=128, reasoning_budget_tokens=512)
        self.assertEqual(rows[0]["estimated_total_tokens"], actual.estimated_total_tokens)

    def test_long_historical_co_citations_survive_retrieval_and_prune_as_a_set(self):
        source = _make_scope_from_texts("long-history", {
            1: [("1.1", "Amane khóa cửa trong mưa. " * 800), ("1.2", "Mahiru mở cửa trong mưa.")],
            2: [("2.1", "Amane khóa cửa trong mưa.")],
        }, lang="vi")
        historical = _make_brief_for_custom(1, [(p.passage_id, p.text) for p in source.chapters[0].passages])
        historical["events"][0]["evidence"] = ["1.1", "1.2"]
        current = _make_brief_for_custom(2, [(p.passage_id, p.text) for p in source.chapters[1].passages])
        pack = evidence_pack.build_episode_evidence_pack(
            scope=StoryScope(source.story_id, "vi", (source.chapters[1],)), briefs=[current],
            background=(source.chapters[0],), all_briefs=[historical, current], profile=test_profile(),
            coverage_results={}, requested_mode="lexical")
        passages = pack["historical_context"]["passages"]
        self.assertEqual({p["passage_id"] for p in passages}, {"1.1", "1.2"})
        client = SimpleNamespace(name="fake", evidence_context_tokens=6000, evidence_max_output_tokens=4096)
        _, budget = evidence_pack.select_and_budget_evidence(pack, client=client, stage="plan", base_system="s", base_user="u")
        self.assertEqual(budget["included_historical_keys"], [])
        self.assertEqual({p["passage_id"] for p in budget["omitted_optional"]}, {"1.1", "1.2"})

    def test_changed_evidence_invalidation_recovers_after_interrupted_removal(self):
        scope = load_scope(run_pipeline.DEFAULT_MANIFEST, (1, 1))
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            run_pipeline.run(ScriptedLLMClient(FakeModel()), scope, test_profile(), out,
                             evidence_mode="lexical", stop_after="script", max_repairs=0)
            with mock.patch.object(run_pipeline, "_remove_stale_artifacts", side_effect=KeyboardInterrupt):
                with self.assertRaises(KeyboardInterrupt):
                    run_pipeline.run(ScriptedLLMClient(FakeModel()), scope, test_profile(), out, resume=True,
                                     evidence_mode="adaptive", stop_after="script", max_repairs=0)
            pending = run_pipeline.read_run_manifest(out)
            self.assertEqual(pending["pending_invalidation"]["reason"], "evidence_changed")
            client = ScriptedLLMClient(FakeModel())
            recovered = run_pipeline.run(client, scope, test_profile(), out, resume=True,
                                         evidence_mode="adaptive", stop_after="script", max_repairs=0)
            self.assertEqual(recovered["status"], "STOPPED_AFTER_SCRIPT")
            self.assertNotIn("pending_invalidation", recovered)
            self.assertEqual([c["stage"] for c in client.calls], ["plan", "script"])
            self.assertEqual(recovered["artifact_dependencies"]["plan"]["evidence_sha256"],
                             recovered["evidence_pack"]["pack_sha256"])

    def test_cli_entrypoints_capture_evidence_and_resume_without_dispatch(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for entry, destination_flag in ((run_pipeline, "--out"), (run_story, "--season-dir")):
                with self.subTest(entry=entry.__name__):
                    out = root / entry.__name__.split(".")[-1]
                    captured = []
                    model = FakeModel()
                    def respond(stage, system, user):
                        if stage in ("plan", "script"):
                            captured.append((stage, user))
                        return model(stage, system, user)
                    client = ScriptedLLMClient(respond)
                    argv = ["--chapters", "1", destination_flag, str(out), "--no-memory", "--min-words", "20",
                            "--max-words", "200", "--max-repairs", "0", "--stop-after", "script",
                            "--evidence-mode", "lexical", "--evidence-cache-dir", str(root / "cache")]
                    with mock.patch.object(run_pipeline, "make_client", return_value=client):
                        self.assertEqual(entry.main(argv), 0)
                    self.assertEqual([s for s, _ in captured], ["plan", "script"])
                    self.assertTrue(all("CURRENT-EPISODE SOURCE EVIDENCE" in u for _, u in captured))
                    resumed_client = ScriptedLLMClient(FakeModel())
                    resume_argv = ["--resume", str(out)] if entry is run_pipeline else [
                        "--chapters", "1", "--season-dir", str(out), "--no-memory", "--min-words", "20",
                        "--max-words", "200", "--stop-after", "script", "--max-repairs", "0"]
                    with mock.patch.object(run_pipeline, "make_client", return_value=resumed_client):
                        self.assertEqual(entry.main(resume_argv), 0)
                    self.assertEqual(resumed_client.calls, [])
                    if entry is run_story:
                        episode_dir = out / "ep01_ch1"
                        manifest = run_pipeline.read_run_manifest(episode_dir)
                        # A finished evidence-aware episode must still inspect changed inputs.
                        manifest["status"] = "COMPLETED"
                        run_pipeline.write_json(episode_dir / "manifest.json", manifest)
                        check_path = episode_dir / "brief_check" / "chapter_001.json"
                        check = json.loads(check_path.read_text(encoding="utf-8"))
                        check["coverage_errors"] = ["changed advisory input"]
                        run_pipeline.write_json(check_path, check)
                        changed_client = ScriptedLLMClient(FakeModel())
                        with mock.patch.object(run_pipeline, "make_client", return_value=changed_client):
                            self.assertEqual(entry.main(resume_argv), 0)
                        self.assertEqual([c["stage"] for c in changed_client.calls], ["plan", "script"])


if __name__ == "__main__":
    unittest.main()
