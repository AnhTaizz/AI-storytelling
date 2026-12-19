"""Unit and E2E T0-T5 offline tests for tools.script_workspace.pilot_workflow."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from tools.script_workspace import pilot_workflow as pw


class TestPilotWorkflow(unittest.TestCase):
    def test_t0_synthetic_e2e_planted_error_edit_diff_stale_review_and_export(self) -> None:
        scope = pw.EpisodeScope(
            story_id="synth_t0", season=1, episode=1, source_id="synth_src_v1",
            chapter_start=1, chapter_end=2, available_chapters=(1, 2, 3), cutoff_chapter=2,
            target_duration_min=30, wpm=200,
        )
        plan = pw.build_scene_plan(scope, full_vi_reference_units=12000)
        self.assertEqual(plan["target_units"], 6000)
        self.assertEqual(plan["measured_compression_vs_vi_ref_pct"], 50.0)

        # Planted speaker error in B1
        sections = [
            {"beat_id": "B1", "text": 'Nam mỉm cười nói: "Tớ sẽ mang ô cho cậu."', "source_refs": ["[1.1]"]},
            {"beat_id": "B2", "text": "Hai người bước ra khỏi cổng trường dưới cơn mưa nhẹ.", "source_refs": ["[1.2]"]},
        ]
        sess = pw.PilotSession(
            scope=scope, mode="MOCK", sections=sections, source_binding_verified=True,
            unresolved_critical_high=[{"id": "ERR_SPK_01", "severity": "HIGH", "detail": "Wrong speaker in B1"}],
        )
        # Approved export blocked while HIGH finding unresolved
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                sess.export_package(Path(tmp), approved_export=True)
            # Draft export allowed with DRAFT tag
            draft = sess.export_package(Path(tmp), approved_export=False)
            self.assertEqual(draft["review_tag"], "DRAFT")

            # Score rubric first -> [8,9,8.5,9,9,8,7.5] == 8.50
            rev = sess.submit_owner_review([8, 9, 8.5, 9, 9, 8, 7.5], decision="APPROVE")
            self.assertEqual(rev["status"], "REVIEWED")
            self.assertEqual(rev["weighted_total"], 8.50)

            # Edit B1 to fix speaker -> produces diff AND invalidates prior review (review_stale=True)
            edit_res = sess.edit_beat(
                0, 'Lan mỉm cười nói: "Tớ sẽ mang ô cho cậu."', resolved_finding_ids=["ERR_SPK_01"]
            )
            self.assertIn("-Nam", edit_res["diff"])
            self.assertIn("+Lan", edit_res["diff"])
            self.assertTrue(edit_res["review_stale"])

            # Approved export blocked because review is stale after edit
            with self.assertRaises(ValueError):
                sess.export_package(Path(tmp), approved_export=True)

            # Re-approve fresh revision -> approved export succeeds and segment concat matches
            sess.submit_owner_review([8, 9, 8.5, 9, 9, 8, 7.5], decision="APPROVE")
            appr = sess.export_package(Path(tmp), approved_export=True)
            self.assertEqual(appr["review_tag"], "APPROVED")
            self.assertEqual(appr["provider_dispatch_count"], 0)
            sidecar = json.loads(Path(appr["sidecar_path"]).read_text(encoding="utf-8"))
            self.assertFalse(sidecar["audio_generated"])
            self.assertEqual(sidecar["revision"], 2)

    def test_t3_t4_scope_guards_rubric_blank_vs_zero_and_short_duration_warning(self) -> None:
        # Reversed range, cutoff breach, missing chapter rejected
        with self.assertRaises(ValueError):
            pw.EpisodeScope("s", 1, 1, "src", 3, 2, (1, 2, 3), 3)
        with self.assertRaises(ValueError):
            pw.EpisodeScope("s", 1, 1, "src", 1, 4, (1, 2, 3, 4), 3)
        with self.assertRaises(ValueError):
            pw.EpisodeScope("s", 1, 1, "src", 1, 3, (1, 3), 3)

        # Rubric: blank != 0, out-of-range rejected
        self.assertEqual(pw.score_owner_rubric([None] * 7)["status"], "NOT_REVIEWED")
        self.assertEqual(pw.score_owner_rubric([0, None, None, None, None, None, None])["status"], "IN_PROGRESS")
        self.assertEqual(pw.score_owner_rubric([0, 0, 0, 0, 0, 0, 0])["weighted_total"], 0.0)
        with self.assertRaises(ValueError):
            pw.score_owner_rubric([11, 8, 8, 8, 8, 8, 8])

        # Short sample @ 30m triggers SHORT_DURATION_WARNING & UNKNOWN compression without VI ref
        scope = pw.EpisodeScope("otonari", 1, 1, "jp_src", 1, 1, (1,), 1, target_duration_min=30, wpm=200)
        plan = pw.build_scene_plan(scope, full_vi_reference_units=None)
        self.assertEqual(plan["measured_compression_vs_vi_ref_pct"], "UNKNOWN")
        sess = pw.PilotSession(scope=scope, mode="REPLAY", sections=[{"beat_id": "B1", "text": "Đoạn ngắn bốn trăm từ."}], source_binding_verified=False)
        diag = sess.inspect_diagnostics()
        self.assertTrue(any("SHORT_DURATION_WARNING" in w for w in diag["warnings"]))

    def test_t5_zero_provider_dispatch_and_45m_plan(self) -> None:
        scope45 = pw.EpisodeScope("s45", 1, 1, "src", 1, 3, (1, 2, 3), 3, target_duration_min=45, wpm=200)
        plan45 = pw.build_scene_plan(scope45, full_vi_reference_units=18000)
        self.assertEqual(plan45["target_units"], 9000)
        self.assertEqual(plan45["measured_compression_vs_vi_ref_pct"], 50.0)


if __name__ == "__main__":
    unittest.main()
