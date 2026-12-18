"""Unit tests for tools.script_workspace.budget_guard."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from tools.script_workspace import budget_guard


class TestBudgetGuard(unittest.TestCase):
    def test_worst_case_reservation_reconciliation_and_persistence(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ledger_file = Path(tmp) / "budget.jsonl"
            ledger = budget_guard.PersistentBudgetLedger(ledger_file, budget_cap_usd=2.0)

            c1 = budget_guard.RequestCeiling(
                request_id="req-1",
                input_tokens=50_000,
                max_output_tokens=10_000,
                input_usd_per_1m=2.0,
                output_usd_per_1m=10.0,
                max_retries=1,
            )
            # Per attempt = 0.10 + 0.10 = 0.20; 2 attempts = 0.40 USD worst case
            self.assertAlmostEqual(c1.worst_case_usd(), 0.40, places=5)
            ledger.reserve(c1)
            self.assertAlmostEqual(ledger.remaining_usd(), 1.60, places=5)

            # Reconcile actual spend lower than worst case -> releases headroom
            ledger.reconcile("req-1", actual_usd=0.15, status="reconciled")
            self.assertAlmostEqual(ledger.remaining_usd(), 1.85, places=5)

            # Interrupted / unknown_cost holds full worst-case reservation across restart
            c2 = budget_guard.RequestCeiling(
                request_id="req-2",
                input_tokens=100_000,
                max_output_tokens=20_000,
                input_usd_per_1m=2.0,
                output_usd_per_1m=10.0,
                max_retries=0,
            )
            ledger.reserve(c2)
            ledger.reconcile("req-2", actual_usd=None, status="unknown_cost")

            reloaded = budget_guard.PersistentBudgetLedger(ledger_file, budget_cap_usd=2.0)
            self.assertAlmostEqual(reloaded.committed_usd(), 0.55, places=5)
            self.assertAlmostEqual(reloaded.remaining_usd(), 1.45, places=5)

            # Over-cap reservation must be rejected
            too_big = budget_guard.RequestCeiling(
                request_id="req-3",
                input_tokens=1_000_000,
                max_output_tokens=100_000,
                input_usd_per_1m=2.0,
                output_usd_per_1m=10.0,
            )
            with self.assertRaises(ValueError):
                reloaded.reserve(too_big)

    def test_validation_guards(self) -> None:
        with self.assertRaises(ValueError):
            budget_guard.RequestCeiling("", 10, 10, 1.0, 1.0)
        with self.assertRaises(ValueError):
            budget_guard.RequestCeiling("r", -1, 10, 1.0, 1.0)
        with self.assertRaises(ValueError):
            budget_guard.RequestCeiling("r", 10, 10, -1.0, 1.0)
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "b.jsonl"
            with self.assertRaises(ValueError):
                budget_guard.PersistentBudgetLedger(p, -1.0)
            ledger = budget_guard.PersistentBudgetLedger(p, 1.0)
            with self.assertRaises(KeyError):
                ledger.reconcile("missing", actual_usd=0.1)


if __name__ == "__main__":
    unittest.main()
