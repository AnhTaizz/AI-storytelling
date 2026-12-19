"""Unit and synthetic Vietnamese regression tests for tools.script_workspace.continuity_checks."""

from __future__ import annotations

import unittest

from tools.script_workspace import continuity_checks


class TestContinuityChecks(unittest.TestCase):
    def test_exact_and_paraphrased_repeated_biography_vs_first_intro_and_reminder(self) -> None:
        profiles = [
            {
                "name": "Minh Anh",
                "aliases": ["Anh"],
                "attributes": ["học sinh năm nhất xuất sắc", "giỏi toán nhất khối"],
            }
        ]
        # 1. First introduction -> NOT repeated
        first_intro = [
            {"beat_id": "B1", "text": "Buổi sáng ở sân trường rất đông học sinh."},
            {"beat_id": "B2", "text": "Minh Anh là học sinh năm nhất nổi tiếng ở trường."},
        ]
        f_seams = continuity_checks.inspect_segment_boundaries(first_intro, [1], character_profiles=profiles)
        self.assertFalse(f_seams[0]["has_repeated_bio_intro"])
        self.assertTrue(any(h["classification"] == "FIRST_INTRODUCTION" for h in f_seams[0]["classified_hits"]))

        # 2. Exact repeated biography -> REPEATED_INTRODUCTION
        exact_rep = [
            {"beat_id": "B1", "text": "Minh Anh là học sinh năm nhất nổi tiếng ở trường."},
            {"beat_id": "B2", "text": "Sang buổi chiều, Minh Anh là học sinh năm nhất bước vào thư viện."},
        ]
        e_seams = continuity_checks.inspect_segment_boundaries(exact_rep, [1], character_profiles=profiles)
        self.assertTrue(e_seams[0]["has_repeated_bio_intro"])
        self.assertTrue(any(h["classification"] == "REPEATED_INTRODUCTION" for h in e_seams[0]["classified_hits"]))

        # 3. Paraphrased repeated biography using alias + attribute overlap
        para_rep = [
            {"beat_id": "B1", "text": "Minh Anh vốn giỏi toán nhất khối từ đầu năm."},
            {"beat_id": "B2", "text": "Anh bước lên bục, người giỏi toán nhất khối khiến cả lớp trầm trồ."},
        ]
        p_seams = continuity_checks.inspect_segment_boundaries(para_rep, [1], character_profiles=profiles)
        self.assertTrue(p_seams[0]["has_repeated_bio_intro"])

        # 4. Valid contextual reminder -> CONTEXTUAL_REMINDER (not flagged as repeated intro)
        reminder = [
            {"beat_id": "B1", "text": "Minh Anh là học sinh năm nhất nổi tiếng ở trường."},
            {"beat_id": "B2", "text": "Như đã biết, Minh Anh là học sinh năm nhất nên chưa quen hết đường đi."},
        ]
        r_seams = continuity_checks.inspect_segment_boundaries(reminder, [1], character_profiles=profiles)
        self.assertFalse(r_seams[0]["has_repeated_bio_intro"])
        self.assertTrue(any(h["classification"] == "CONTEXTUAL_REMINDER" for h in r_seams[0]["classified_hits"]))

    def test_recurring_title_and_dialogue_reference_not_flagged_as_repeated_intro(self) -> None:
        sections = [
            {"beat_id": "B1", "text": "Hội trưởng bước vào phòng họp và đặt tập hồ sơ lên bàn."},
            {
                "beat_id": "B2",
                "text": 'Hội trưởng mỉm cười rồi nói: "Cậu ấy là học sinh năm nhất đấy."',
            },
        ]
        seams = continuity_checks.inspect_segment_boundaries(sections, [1])
        self.assertFalse(seams[0]["has_repeated_bio_intro"])
        classes = {h["classification"] for h in seams[0]["classified_hits"]}
        self.assertIn("RECURRING_TITLE", classes)
        self.assertIn("DIALOGUE_REFERENCE", classes)
        self.assertEqual(seams[0]["structured_transition_diagnostics"]["status"], "NOT_EVALUATED")

    def test_structured_transitions_repeated_event_location_time_and_knowledge(self) -> None:
        sections = [
            {
                "beat_id": "B1",
                "text": "Ở phòng hội học sinh, Nam kiểm tra danh sách.",
                "location": "phòng hội học sinh",
                "time_order": 2,
                "event_id": "ev_meeting",
                "knowledge_disclosed": ["secret_plan"],
            },
            {
                "beat_id": "B2",
                "text": "Nam mở cửa và nhìn quanh im lặng.",
                "location": "sân thượng",
                "time_order": 1,
                "event_id": "ev_meeting",
                "knowledge_used": ["unrevealed_fact"],
            },
        ]
        seams = continuity_checks.inspect_segment_boundaries(sections, [1])
        diag = seams[0]["structured_transition_diagnostics"]
        self.assertEqual(diag["status"], "EVALUATED")
        issue_types = {i["type"] for i in diag["issues"]}
        self.assertIn("inconsistent_time_sequence", issue_types)
        self.assertIn("repeated_event", issue_types)
        self.assertIn("missing_location_transition", issue_types)
        self.assertIn("knowledge_before_disclosure", issue_types)

    def test_thirds_beat_vs_length_weighted_quotes_empty_uneven_and_no_dialogue(self) -> None:
        # Highly uneven beat lengths + multiple quotation forms
        sections = [
            {"beat_id": "B1", "text": 'Kenji nói: "Hôm nay trời đẹp thật đấy." Sora đáp: «Ừ, đi thôi.»'},
            {"beat_id": "B2", "text": ""},
            {"beat_id": "B3", "text": "— Chúng ta đến thư viện nhé.\n" + " ".join(["chữ"] * 60)},
            {"beat_id": "B4", "text": "Hai người bước dọc hành lang yên ắng không nói lời nào."},
        ]
        prof = continuity_checks.thirds_continuity_profile(sections)
        self.assertIn("beat_based", prof)
        self.assertIn("length_weighted", prof)
        self.assertIn("final_third_dialogue_drop_pp", prof)
        self.assertIn("final_third_dialogue_relative_change_pct", prof)
        self.assertGreater(
            prof["quotation_sensitivity"]["with_dash_dialogue_pct"],
            prof["quotation_sensitivity"]["standard_quotes_only_pct"],
        )

        # Narrative without direct dialogue -> relative change is None, no ZeroDivisionError
        no_diag = [
            {"beat_id": "B1", "text": "Buổi sáng yên tĩnh trôi qua nhanh chóng."},
            {"beat_id": "B2", "text": "Buổi trưa nắng nhẹ phủ khắp sân trường."},
            {"beat_id": "B3", "text": "Buổi chiều mọi người lần lượt ra về."},
        ]
        nd_prof = continuity_checks.thirds_continuity_profile(no_diag)
        self.assertIsNone(nd_prof["final_third_dialogue_relative_change_pct"])
        self.assertFalse(nd_prof["dialogue_degradation_flag"])

    def test_validation_guards(self) -> None:
        with self.assertRaises(ValueError):
            continuity_checks.thirds_continuity_profile([{"beat_id": "B1", "text": "x"}])
        with self.assertRaises(ValueError):
            continuity_checks.inspect_segment_boundaries(
                [{"beat_id": "B1", "text": "a"}, {"beat_id": "B2", "text": "b"}], [0]
            )
        with self.assertRaises(ValueError):
            continuity_checks.inspect_segment_boundaries(
                [{"beat_id": "B1", "text": "a"}, {"beat_id": "B2", "text": "b"}], [2]
            )


if __name__ == "__main__":
    unittest.main()
