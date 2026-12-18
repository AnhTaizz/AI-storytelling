"""Unit tests for tools.script_workspace.cost_simulation."""

from __future__ import annotations

import unittest

from tools.script_workspace import cost_simulation


class TestCostSimulation(unittest.TestCase):
    def test_simulate_episode_cost_and_budget_cap(self) -> None:
        profile = cost_simulation.PriceProfile(
            name="example_tier",
            input_usd_per_1m=2.0,
            output_usd_per_1m=8.0,
            verified=False,
        )
        plan = cost_simulation.EpisodeTokenPlan(
            label="30_min",
            writer_input_tokens=30_000,
            writer_output_tokens=10_000,
            review_output_tokens=1_500,
            edit_probability=0.5,
            retry_overhead_ratio=0.1,
            reservation_multiplier=1.5,
        )
        sim = cost_simulation.simulate_episode_cost(plan, profile)
        self.assertEqual(sim["profile"], "example_tier")
        self.assertFalse(sim["price_verified"])
        self.assertFalse(sim["tts_and_video_included"])
        self.assertGreater(sim["total_per_episode_usd"], sim["writer_usd"])
        self.assertAlmostEqual(
            sim["worst_case_reservation_usd"],
            round(sim["total_per_episode_usd"] * 1.5, 6),
            places=5,
        )
        self.assertAlmostEqual(
            sim["monthly_12_episodes_usd"],
            round(sim["total_per_episode_usd"] * 12.0, 6),
            places=5,
        )

        budget_ok = cost_simulation.check_budget_cap([sim, sim], budget_cap_usd=2.0)
        self.assertTrue(budget_ok["within_budget"])
        self.assertEqual(budget_ok["run_count"], 2)

        budget_tight = cost_simulation.check_budget_cap([sim], budget_cap_usd=0.01)
        self.assertFalse(budget_tight["within_budget"])

    def test_validation_rejects_invalid_inputs(self) -> None:
        with self.assertRaises(ValueError):
            cost_simulation.PriceProfile(name="", input_usd_per_1m=1.0, output_usd_per_1m=2.0)
        with self.assertRaises(ValueError):
            cost_simulation.PriceProfile(name="bad", input_usd_per_1m=-1.0, output_usd_per_1m=2.0)
        with self.assertRaises(ValueError):
            cost_simulation.EpisodeTokenPlan(
                label="bad",
                writer_input_tokens=-10,
                writer_output_tokens=100,
            )
        with self.assertRaises(ValueError):
            cost_simulation.EpisodeTokenPlan(
                label="bad_prob",
                writer_input_tokens=100,
                writer_output_tokens=100,
                edit_probability=1.5,
            )
        with self.assertRaises(ValueError):
            cost_simulation.EpisodeTokenPlan(
                label="bad_mult",
                writer_input_tokens=100,
                writer_output_tokens=100,
                reservation_multiplier=0.5,
            )
        with self.assertRaises(ValueError):
            cost_simulation.check_budget_cap([], budget_cap_usd=-5.0)


if __name__ == "__main__":
    unittest.main()
