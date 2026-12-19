"""Unit & regression tests for P1-01-F1 hardened offline pilot workflow (F01, F02, F03)."""

from __future__ import annotations

import hashlib
import json
import math
import tempfile
import unittest
from pathlib import Path

from tools.script_workspace.pilot_workflow import (
    EpisodeScope,
    PilotSession,
    RevisionConflictError,
    build_scene_plan,
    compute_target_units,
    score_owner_rubric,
)


def _sample_scope(*, duration: int = 30, wpm: int = 200) -> EpisodeScope:
    return EpisodeScope(
        story_id="roshidere_demo",
        season=1,
        episode=1,
        source_id="src_demo",
        chapter_start=1,
        chapter_end=3,
        available_chapters=(1, 2, 3, 4),
        cutoff_chapter=4,
        target_duration_min=duration,
        wpm=wpm,
    )


class TestPilotWorkflowHardened(unittest.TestCase):
    def test_f03_unified_duration_wpm_math(self) -> None:
        self.assertEqual(compute_target_units(30, 180), 5400)
        self.assertEqual(compute_target_units(45, 180), 8100)
        self.assertEqual(compute_target_units(60, 180), 10800)
        self.assertEqual(compute_target_units(30, 200), 6000)
        self.assertEqual(compute_target_units(45, 220), 9900)
        for bad in (0, -10, float("nan"), float("inf"), True, False, "30"):
            with self.assertRaises(ValueError):
                compute_target_units(bad, 200)  # type: ignore[arg-type]

    def test_f03_scene_plan_planned_and_actual_compression(self) -> None:
        plan = build_scene_plan(_sample_scope(duration=30, wpm=180), full_vi_reference_units=12000, actual_units=5706)
        self.assertEqual(plan["target_units"], 5400)
        self.assertEqual(plan["planned_compression_pct"], 45.0)
        self.assertEqual(plan["actual_compression_pct"], 47.55)
        plan_unknown = build_scene_plan(_sample_scope(duration=30, wpm=200))
        self.assertEqual(plan_unknown["planned_compression_pct"], "UNKNOWN")
        self.assertEqual(plan_unknown["actual_compression_pct"], "UNKNOWN")

    def test_rubric_exact_weights_and_blank_handling(self) -> None:
        res = score_owner_rubric([8, 9, 8.5, 9, 9, 8, 7.5])
        self.assertEqual(res["status"], "REVIEWED")
        self.assertEqual(res["weighted_total"], 8.50)
        self.assertEqual(score_owner_rubric([None] * 7)["status"], "NOT_REVIEWED")
        self.assertEqual(score_owner_rubric([8, None, 8, 8, 8, 8, 8])["status"], "IN_PROGRESS")

    def test_f01_defensive_copy_revision_conflict_and_binding(self) -> None:
        sections = [{"beat_id": "B1", "text": "Ban đầu.", "source_refs": ["[1.1]"]}]
        sess = PilotSession(
            scope=_sample_scope(),
            mode="MOCK",
            sections=sections,
            source_binding_verified=True,
            unresolved_critical_high=[{"id": "F1", "severity": "HIGH"}],
        )
        # Mutating caller list must NOT mutate session
        sections[0]["text"] = "Mutated externally"
        self.assertEqual(sess.full_text(), "Ban đầu.")

        # Resolving finding without resolution_note must fail
        with self.assertRaises(ValueError):
            sess.edit_beat(0, "Đã sửa.", resolved_finding_ids=["F1"], resolution_note="   ")

        # Outdated expected_revision must raise RevisionConflictError
        with self.assertRaises(RevisionConflictError):
            sess.edit_beat(0, "Đã sửa.", expected_revision=99)

        # Proper edit resolves finding and advances revision
        edit = sess.edit_beat(0, "Đã sửa sạch.", expected_revision=1, resolved_finding_ids=["F1"], resolution_note="Fixed F1")
        self.assertEqual(edit["revision"], 2)
        self.assertTrue(edit["content_hash"].startswith("v1:"))

        # Approve rev 2, then edit to rev 3 -> stale & approved export blocked
        sess.submit_owner_review([8, 9, 8.5, 9, 9, 8, 7.5], decision="APPROVE")
        sess.edit_beat(0, "Sửa thêm lần nữa.", expected_revision=2)
        self.assertTrue(sess.review_stale)
        with tempfile.TemporaryDirectory() as td:
            with self.assertRaises(ValueError):
                sess.export_package(Path(td), approved_export=True)

    def test_f02_collision_safe_atomic_export_and_hashes(self) -> None:
        sess = PilotSession(
            scope=_sample_scope(),
            mode="MOCK",
            sections=[{"beat_id": "B1", "text": "Nội dung thử nghiệm."}],
            source_binding_verified=True,
        )
        with tempfile.TemporaryDirectory() as td:
            e1 = sess.export_package(Path(td), approved_export=False)
            e2 = sess.export_package(Path(td), approved_export=False)
            self.assertNotEqual(e1["package_dir"], e2["package_dir"])
            self.assertNotEqual(e1["txt_path"], e2["txt_path"])
            txt_bytes = Path(e1["txt_path"]).read_bytes()
            self.assertEqual(hashlib.sha256(txt_bytes).hexdigest(), e1["txt_bytes_sha256"])
            manifest = json.loads(Path(e1["manifest_path"]).read_text(encoding="utf-8"))
            self.assertEqual(manifest["txt_bytes_sha256"], e1["txt_bytes_sha256"])
            self.assertEqual(manifest["normalized_content_sha256"], e1["normalized_content_sha256"])


if __name__ == "__main__":
    unittest.main()
