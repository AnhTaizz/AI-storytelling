"""Unit tests for tools.script_workspace.narration_metrics."""

from __future__ import annotations

import unittest

from tools.script_workspace import narration_metrics


def _sample_script() -> dict:
    return {
        "title_idea": "Buổi chiều ở thư viện trường Aoba",
        "pronouns": {"Kenji": "cậu", "Sora": "cô"},
        "sections": [
            {
                "beat_id": "B1",
                "text": (
                    "Chiều nào cũng vậy, Kenji ngồi ở góc cuối thư viện. "
                    "Sora bước tới đặt cuốn sổ lên bàn và hỏi: “Cậu lại trốn nắng nữa à?” "
                    "Kenji cười trừ, không đáp."
                ),
            },
            {
                "beat_id": "B2",
                "text": (
                    "Lập tức cả phòng im phăng phắc. Thế nhưng không ai nói thêm lời nào "
                    "về chuyện chiếc máy ảnh cũ bị rơi ống kính hồi sáng hôm qua."
                ),
            },
        ],
    }


class TestNarrationMetrics(unittest.TestCase):
    def test_analyze_script_metrics_counts_dialogue_beats_and_durations(self) -> None:
        report = narration_metrics.analyze_script_metrics(
            _sample_script(),
            min_units=40,
            max_units=100,
            character_names=("Kenji", "Sora"),
        )
        self.assertEqual(report["beat_count"], 2)
        self.assertTrue(report["length_compliant"])
        self.assertGreater(report["total_narration_units"], 40)
        self.assertGreater(report["direct_dialogue_units"], 0)
        self.assertGreater(report["direct_dialogue_pct"], 0.0)
        self.assertEqual(report["zero_dialogue_beats"], ["B2"])
        self.assertEqual(report["character_name_counts"]["Kenji"], 2)
        self.assertEqual(report["character_name_counts"]["Sora"], 1)
        self.assertEqual(report["transition_counts"]["lập tức"], 1)
        self.assertEqual(report["transition_counts"]["thế nhưng"], 1)
        self.assertTrue(report["tts_duration_minutes_estimated"]["approximate"])
        self.assertGreaterEqual(
            report["tts_duration_minutes_estimated"]["at_180_wpm"],
            report["tts_duration_minutes_estimated"]["at_220_wpm"],
        )

    def test_sentence_length_stats_handles_empty_and_long_sentences(self) -> None:
        empty = narration_metrics.sentence_length_stats("   ")
        self.assertEqual(empty["count"], 0)
        self.assertEqual(empty["max"], 0)

        long_sentence = " ".join(["từ"] * 40) + "."
        stats = narration_metrics.sentence_length_stats(long_sentence, long_threshold=35)
        self.assertEqual(stats["count"], 1)
        self.assertEqual(stats["over_threshold"], 1)
        self.assertEqual(stats["max"], 40)

    def test_analyze_script_metrics_rejects_empty_sections(self) -> None:
        with self.assertRaises(ValueError):
            narration_metrics.analyze_script_metrics({"title_idea": "T", "sections": []})

    def test_compare_candidates_summarizes_multiple_scripts(self) -> None:
        s1 = _sample_script()
        s2 = {
            "title_idea": "Bản hai",
            "sections": [
                {
                    "beat_id": "B1",
                    "text": 'Kenji nói nhỏ: "Đi thôi." Sora gật đầu đáp: "Ừ, đi ngay."',
                }
            ],
        }
        rows = narration_metrics.compare_candidates(
            {"cand_a": s1, "cand_b": s2},
            min_units=10,
            max_units=100,
            character_names=("Kenji",),
        )
        self.assertEqual([r["candidate_id"] for r in rows], ["cand_a", "cand_b"])
        self.assertEqual(rows[0]["zero_dialogue_beats"], 1)
        self.assertEqual(rows[1]["zero_dialogue_beats"], 0)


if __name__ == "__main__":
    unittest.main()
