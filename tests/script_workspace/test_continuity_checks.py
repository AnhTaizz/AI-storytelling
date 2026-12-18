"""Unit tests for tools.script_workspace.continuity_checks."""

from __future__ import annotations

import unittest

from tools.script_workspace import continuity_checks


class TestContinuityChecks(unittest.TestCase):
    def test_thirds_profile_and_boundary_inspection(self) -> None:
        sections = [
            {"beat_id": "B1", "text": 'Kenji nói: "Hôm nay trời đẹp thật đấy." Sora đáp: "Ừ, đi thôi."'},
            {"beat_id": "B2", "text": "Hai người bước dọc hành lang trường học trong buổi chiều yên ắng."},
            {
                "beat_id": "B3",
                "text": "Sora là học sinh năm nhất nổi tiếng ở trường. Cả hai tiếp tục đi về phía thư viện.",
            },
        ]
        profile = continuity_checks.thirds_continuity_profile(sections)
        self.assertIn("first_third", profile)
        self.assertIn("final_third", profile)
        self.assertTrue(profile["dialogue_degradation_flag"])

        seams = continuity_checks.inspect_segment_boundaries(sections, [2])
        self.assertEqual(len(seams), 1)
        self.assertEqual(seams[0]["prev_beat_id"], "B2")
        self.assertEqual(seams[0]["next_beat_id"], "B3")
        self.assertTrue(seams[0]["has_repeated_bio_intro"])

    def test_validation_guards(self) -> None:
        with self.assertRaises(ValueError):
            continuity_checks.thirds_continuity_profile([{"beat_id": "B1", "text": "x"}])
        with self.assertRaises(ValueError):
            continuity_checks.inspect_segment_boundaries(
                [{"beat_id": "B1", "text": "a"}, {"beat_id": "B2", "text": "b"}], [0]
            )


if __name__ == "__main__":
    unittest.main()
