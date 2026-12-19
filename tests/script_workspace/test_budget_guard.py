"""Unit and cross-process regression tests for tools.script_workspace.budget_guard."""

from __future__ import annotations

import math
import multiprocessing
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path
from typing import Tuple

from tools.script_workspace import budget_guard


def _mp_worker_reserve(args: Tuple[str, float, str, int, float]) -> int:
    """Top-level multiprocessing worker for Windows spawn compatibility."""
    db_path, cap_usd, prefix, attempts, cost_usd = args
    ledger = budget_guard.PersistentBudgetLedger(Path(db_path), budget_cap_usd=cap_usd)
    succeeded = 0
    for i in range(attempts):
        ceiling = budget_guard.RequestCeiling(
            request_id=f"{prefix}-{i}",
            input_tokens=1_000_000,
            max_output_tokens=0,
            input_usd_per_1m=cost_usd,
            output_usd_per_1m=0.0,
        )
        try:
            ledger.reserve(ceiling)
            succeeded += 1
        except ValueError:
            pass
    return succeeded


def _mp_worker_duplicate_id(args: Tuple[str, float, str]) -> int:
    db_path, cap_usd, req_id = args
    ledger = budget_guard.PersistentBudgetLedger(Path(db_path), budget_cap_usd=cap_usd)
    ceiling = budget_guard.RequestCeiling(
        request_id=req_id,
        input_tokens=1_000_000,
        max_output_tokens=0,
        input_usd_per_1m=0.50,
        output_usd_per_1m=0.0,
    )
    try:
        ledger.reserve(ceiling)
        return 1
    except ValueError:
        return 0


class TestBudgetGuard(unittest.TestCase):
    def test_defect_a_two_stale_instances_cannot_over_reserve(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "budget.sqlite3"
            inst_a = budget_guard.PersistentBudgetLedger(db, budget_cap_usd=2.0)
            inst_b = budget_guard.PersistentBudgetLedger(db, budget_cap_usd=2.0)
            inst_a.reserve(budget_guard.RequestCeiling("req-a", 1_000_000, 0, 1.50, 0.0))
            with self.assertRaises(ValueError):
                inst_b.reserve(budget_guard.RequestCeiling("req-b", 1_000_000, 0, 1.50, 0.0))
            reloaded = budget_guard.PersistentBudgetLedger(db, budget_cap_usd=2.0)
            self.assertEqual(reloaded.committed_micros(), 1_500_000)
            self.assertEqual(reloaded.remaining_micros(), 500_000)

    def test_defect_b_conflicting_terminal_reconciliation_rejected_and_identical_idempotent(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "budget.sqlite3"
            ledger = budget_guard.PersistentBudgetLedger(db, budget_cap_usd=2.0)
            ledger.reserve(budget_guard.RequestCeiling("req-1", 1_000_000, 0, 1.50, 0.0))
            r1 = ledger.reconcile("req-1", actual_usd=1.50, status="reconciled")
            # Repeated identical reconciliation is idempotent
            r2 = ledger.reconcile("req-1", actual_usd=1.50, status="reconciled")
            self.assertEqual(r1, r2)
            # Conflicting terminal reconciliation must be rejected
            with self.assertRaises(ValueError):
                ledger.reconcile("req-1", actual_usd=0.0, status="reconciled")
            with self.assertRaises(ValueError):
                ledger.reconcile("req-1", actual_usd=None, status="unknown_cost")
            self.assertEqual(ledger.committed_micros(), 1_500_000)

    def test_exact_budget_exhaustion_and_exceeded_by_one_micro_usd(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "budget.sqlite3"
            ledger = budget_guard.PersistentBudgetLedger(db, budget_cap_usd=Decimal("1.000000"))
            ledger.reserve(budget_guard.RequestCeiling("r1", 1_000_000, 0, Decimal("0.999999"), 0))
            # Very small positive reservation ($0.000001) fits exactly
            ledger.reserve(budget_guard.RequestCeiling("r2", 1, 0, Decimal("1.0"), 0))
            self.assertEqual(ledger.remaining_micros(), 0)
            # Exceeding by smallest unit ($0.000001) fails
            with self.assertRaises(ValueError):
                ledger.reserve(budget_guard.RequestCeiling("r3", 1, 0, Decimal("1.0"), 0))

    def test_actual_cost_above_reservation_unclamped_and_blocks_subsequent(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "budget.sqlite3"
            ledger = budget_guard.PersistentBudgetLedger(db, budget_cap_usd=1.00)
            ledger.reserve(budget_guard.RequestCeiling("r1", 1_000_000, 0, 0.80, 0.0))
            rec = ledger.reconcile("r1", actual_usd=1.25, status="reconciled")
            self.assertEqual(rec["actual_micros"], 1_250_000)
            self.assertTrue(rec["exceeded_reservation"])
            self.assertEqual(ledger.committed_micros(), 1_250_000)
            self.assertTrue(ledger.ceiling_violated())
            with self.assertRaises(budget_guard.BudgetCeilingViolatedError):
                ledger.reserve(budget_guard.RequestCeiling("r2", 1, 0, 0.01, 0.0))

    def test_unknown_cost_interrupted_and_restart_persistence(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "budget.sqlite3"
            ledger = budget_guard.PersistentBudgetLedger(db, budget_cap_usd=2.0)
            ledger.reserve(budget_guard.RequestCeiling("r1", 1_000_000, 0, 0.40, 0.0))
            ledger.reconcile("r1", actual_usd=None, status="interrupted")
            # Interrupted -> unknown_cost is valid; unknown_cost -> interrupted is illegal
            ledger.reconcile("r1", actual_usd=None, status="unknown_cost")
            with self.assertRaises(ValueError):
                ledger.reconcile("r1", actual_usd=None, status="interrupted")

            reloaded = budget_guard.PersistentBudgetLedger(db, budget_cap_usd=2.0)
            self.assertEqual(reloaded.committed_micros(), 400_000)
            # Eventually reconciling unknown_cost releases headroom
            reloaded.reconcile("r1", actual_usd=0.10, status="reconciled")
            self.assertEqual(reloaded.committed_micros(), 100_000)

    def test_config_mismatch_and_corrupted_storage_fail_closed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "budget.sqlite3"
            budget_guard.PersistentBudgetLedger(db, budget_cap_usd=2.0)
            with self.assertRaises(budget_guard.LedgerStateError):
                budget_guard.PersistentBudgetLedger(db, budget_cap_usd=5.0)

            corrupt = Path(tmp) / "corrupt.sqlite3"
            corrupt.write_bytes(b"NOT A VALID SQLITE DATABASE HEADER!!!")
            with self.assertRaises(budget_guard.LedgerStateError):
                budget_guard.PersistentBudgetLedger(corrupt, budget_cap_usd=2.0)

    def test_strict_input_validation_nan_inf_bool_negatives(self) -> None:
        for bad in (float("nan"), float("inf"), float("-inf"), -0.01, True, "not-a-num"):
            with self.assertRaises(ValueError):
                budget_guard.RequestCeiling("r", 10, 10, bad, 1.0)  # type: ignore[arg-type]
        with self.assertRaises(ValueError):
            budget_guard.RequestCeiling("   ", 10, 10, 1.0, 1.0)
        with self.assertRaises(ValueError):
            budget_guard.RequestCeiling("r", True, 10, 1.0, 1.0)  # type: ignore[arg-type]
        with self.assertRaises(ValueError):
            budget_guard.RequestCeiling("r", 10, 10, 1.0, 1.0, max_retries=-1)
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "b.sqlite3"
            with self.assertRaises(ValueError):
                budget_guard.PersistentBudgetLedger(p, float("nan"))
            ledger = budget_guard.PersistentBudgetLedger(p, 1.0)
            with self.assertRaises(KeyError):
                ledger.reconcile("missing", actual_usd=0.1)

    def test_retry_reasoning_and_cached_input_semantics(self) -> None:
        # Default conservative: cached billed at input rate, reasoning billed on top of max_output
        c_cons = budget_guard.RequestCeiling(
            request_id="c1",
            input_tokens=100_000,
            max_output_tokens=10_000,
            input_usd_per_1m=2.0,
            output_usd_per_1m=10.0,
            max_retries=1,
            reasoning_output_tokens=5_000,
            cached_input_tokens=50_000,
            cached_input_usd_per_1m=0.5,
        )
        # Per attempt: (100k+50k)*2 + (10k+5k)*10 = 300k + 150k = 450k micros; x2 attempts = 900k micros ($0.90)
        self.assertEqual(c_cons.worst_case_micros(), 900_000)

        c_opt = budget_guard.RequestCeiling(
            request_id="c2",
            input_tokens=100_000,
            max_output_tokens=10_000,
            input_usd_per_1m=2.0,
            output_usd_per_1m=10.0,
            max_retries=1,
            reasoning_output_tokens=5_000,
            cached_input_tokens=50_000,
            cached_input_usd_per_1m=0.5,
            reasoning_tokens_included_in_max_output=True,
            assume_cached_input_discount=True,
        )
        # Per attempt: 100k*2 + 50k*0.5 + 10k*10 = 200k + 25k + 100k = 325k; x2 = 650k ($0.65)
        self.assertEqual(c_opt.worst_case_micros(), 650_000)

    def test_guarded_dispatch_adapter_timeout_and_crash_lifecycles(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "adapter.sqlite3"
            ledger = budget_guard.PersistentBudgetLedger(db, budget_cap_usd=2.0)
            adapter = budget_guard.GuardedDispatchAdapter(ledger)

            # Timeout -> unknown_cost hold
            c1 = budget_guard.RequestCeiling("t1", 1_000_000, 0, 0.50, 0.0)
            with self.assertRaises(TimeoutError):
                adapter.execute(c1, lambda _: (_ for _ in ()).throw(TimeoutError("timeout")))
            self.assertEqual(ledger.get_record("t1")["status"], "unknown_cost")  # type: ignore[index]

            # Crash during dispatch -> interrupted hold
            c2 = budget_guard.RequestCeiling("t2", 1_000_000, 0, 0.50, 0.0)
            with self.assertRaises(RuntimeError):
                adapter.execute(c2, lambda _: (_ for _ in ()).throw(RuntimeError("crash")))
            self.assertEqual(ledger.get_record("t2")["status"], "interrupted")  # type: ignore[index]

            # Crash after reserve before dispatch (manual reserve left in reserved state across restart)
            c3 = budget_guard.RequestCeiling("t3", 1_000_000, 0, 0.50, 0.0)
            ledger.reserve(c3)
            reloaded = budget_guard.PersistentBudgetLedger(db, budget_cap_usd=2.0)
            self.assertEqual(reloaded.committed_micros(), 1_500_000)

    def test_concurrent_independent_processes_and_duplicate_ids(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "mp_budget.sqlite3"
            budget_guard.PersistentBudgetLedger(db, budget_cap_usd=1.00)
            ctx = multiprocessing.get_context("spawn")
            # 4 processes each attempt 10 reservations of $0.10 against $1.00 cap -> exactly 10 succeed
            worker_args = [(str(db), 1.00, f"w{w}", 10, 0.10) for w in range(4)]
            with ctx.Pool(processes=4) as pool:
                counts = pool.map(_mp_worker_reserve, worker_args)
            self.assertEqual(sum(counts), 10)
            reloaded = budget_guard.PersistentBudgetLedger(db, budget_cap_usd=1.00)
            self.assertEqual(reloaded.committed_micros(), 1_000_000)
            self.assertEqual(reloaded.remaining_micros(), 0)

            # Concurrent identical request_id across 4 processes -> at most 1 succeeds
            db2 = Path(tmp) / "mp_dup.sqlite3"
            budget_guard.PersistentBudgetLedger(db2, budget_cap_usd=5.00)
            dup_args = [(str(db2), 5.00, "same-id") for _ in range(4)]
            with ctx.Pool(processes=4) as pool:
                dup_counts = pool.map(_mp_worker_duplicate_id, dup_args)
            self.assertEqual(sum(dup_counts), 1)

    def test_defect_c_unexplained_overrun_below_global_cap_locks_across_restart_and_processes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "defect_c.sqlite3"
            ledger = budget_guard.PersistentBudgetLedger(db, budget_cap_usd=2.0)
            ledger.reserve(budget_guard.RequestCeiling("req-1", 1_000_000, 0, 0.50, 0.0))
            rec = ledger.reconcile("req-1", actual_usd=0.75, status="reconciled")
            self.assertEqual(rec["reserved_micros"], 500_000)
            self.assertEqual(rec["actual_micros"], 750_000)
            self.assertTrue(rec["exceeded_reservation"])
            self.assertFalse(ledger.ceiling_violated())
            self.assertTrue(ledger.reservation_overrun_locked())

            # Same instance, reopened instance, and separate OS process are ALL blocked
            with self.assertRaises(budget_guard.ReservationOverrunLockError):
                ledger.reserve(budget_guard.RequestCeiling("req-2", 1_000_000, 0, 0.10, 0.0))
            reloaded = budget_guard.PersistentBudgetLedger(db, budget_cap_usd=2.0)
            self.assertTrue(reloaded.reservation_overrun_locked())
            with self.assertRaises(budget_guard.ReservationOverrunLockError):
                reloaded.reserve(budget_guard.RequestCeiling("req-3", 1_000_000, 0, 0.10, 0.0))
            ctx = multiprocessing.get_context("spawn")
            with ctx.Pool(processes=2) as pool:
                counts = pool.map(_mp_worker_reserve, [(str(db), 2.0, "p0", 2, 0.05), (str(db), 2.0, "p1", 2, 0.05)])
            self.assertEqual(sum(counts), 0)

    def test_defect_d_sub_micro_cap_rejected_never_rounded_up(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "defect_d.sqlite3"
            with self.assertRaises(ValueError):
                budget_guard.PersistentBudgetLedger(db, budget_cap_usd=Decimal("0.0000001"))
            # Zero, 1 micro, $2, and $40 exact caps are accepted
            for idx, cap in enumerate((Decimal("0"), Decimal("0.000001"), Decimal("2"), Decimal("40"))):
                led = budget_guard.PersistentBudgetLedger(Path(tmp) / f"ok_{idx}.sqlite3", budget_cap_usd=cap)
                self.assertEqual(led.budget_cap_micros, int(cap * 1_000_000))

    def test_defect_e_legacy_and_badly_migrated_db_backfill_overrun_lock_atomically(self) -> None:
        import sqlite3
        from contextlib import closing

        with tempfile.TemporaryDirectory() as tmp:
            # 1. Legacy e803a78d-style DB (no reservation_overrun_locked column) with overrun below $2 cap + unknown_cost hold
            legacy_db = Path(tmp) / "legacy_overrun.sqlite3"
            with closing(sqlite3.connect(str(legacy_db))) as conn:
                conn.execute(
                    "CREATE TABLE ledger_meta (id INTEGER PRIMARY KEY CHECK (id = 1), schema_version INTEGER NOT NULL, "
                    "ledger_id TEXT NOT NULL, budget_cap_micros INTEGER NOT NULL, ceiling_violated INTEGER NOT NULL DEFAULT 0)"
                )
                conn.execute(
                    "CREATE TABLE reservations (request_id TEXT PRIMARY KEY, status TEXT NOT NULL, "
                    "reserved_micros INTEGER NOT NULL, actual_micros INTEGER, exceeded_reservation INTEGER NOT NULL DEFAULT 0)"
                )
                conn.execute("INSERT INTO ledger_meta VALUES (1, 1, 'legacy-id-1', 2000000, 0)")
                conn.execute("INSERT INTO reservations VALUES ('req-a', 'reconciled', 500000, 750000, 1)")
                conn.execute("INSERT INTO reservations VALUES ('req-hold', 'unknown_cost', 200000, NULL, 0)")
                conn.commit()

            led = budget_guard.PersistentBudgetLedger(legacy_db, budget_cap_usd=2.0)
            self.assertTrue(led.reservation_overrun_locked())
            self.assertFalse(led.ceiling_violated())
            self.assertEqual(led.committed_micros(), 950_000)
            with self.assertRaises(budget_guard.ReservationOverrunLockError):
                led.reserve(budget_guard.RequestCeiling("req-b", 1_000_000, 0, 1.00, 0.0))

            # 2. Already badly-migrated DB (column exists with value 0 despite overrun row) -> backfilled to 1
            bad_mig_db = Path(tmp) / "bad_mig.sqlite3"
            led2 = budget_guard.PersistentBudgetLedger(bad_mig_db, budget_cap_usd=2.0)
            led2.reserve(budget_guard.RequestCeiling("req-1", 1_000_000, 0, 0.50, 0.0))
            led2.reconcile("req-1", actual_usd=0.75, status="reconciled")
            with closing(sqlite3.connect(str(bad_mig_db))) as conn:
                conn.execute("UPDATE ledger_meta SET reservation_overrun_locked = 0 WHERE id = 1")
                conn.commit()
            reopened = budget_guard.PersistentBudgetLedger(bad_mig_db, budget_cap_usd=2.0)
            self.assertTrue(reopened.reservation_overrun_locked())
            with self.assertRaises(budget_guard.ReservationOverrunLockError):
                reopened.reserve(budget_guard.RequestCeiling("req-2", 1_000_000, 0, 0.10, 0.0))

            # 3. Clean legacy DB migrates with lock=0 and allows reservations
            clean_db = Path(tmp) / "clean_legacy.sqlite3"
            with closing(sqlite3.connect(str(clean_db))) as conn:
                conn.execute(
                    "CREATE TABLE ledger_meta (id INTEGER PRIMARY KEY CHECK (id = 1), schema_version INTEGER NOT NULL, "
                    "ledger_id TEXT NOT NULL, budget_cap_micros INTEGER NOT NULL, ceiling_violated INTEGER NOT NULL DEFAULT 0)"
                )
                conn.execute(
                    "CREATE TABLE reservations (request_id TEXT PRIMARY KEY, status TEXT NOT NULL, "
                    "reserved_micros INTEGER NOT NULL, actual_micros INTEGER, exceeded_reservation INTEGER NOT NULL DEFAULT 0)"
                )
                conn.execute("INSERT INTO ledger_meta VALUES (1, 1, 'clean-id', 2000000, 0)")
                conn.execute("INSERT INTO reservations VALUES ('req-ok', 'reconciled', 500000, 400000, 0)")
                conn.commit()
            clean_led = budget_guard.PersistentBudgetLedger(clean_db, budget_cap_usd=2.0)
            self.assertFalse(clean_led.reservation_overrun_locked())
            clean_led.reserve(budget_guard.RequestCeiling("req-next", 1_000_000, 0, 0.50, 0.0))

            # 4. Contradictory row (exceeded_reservation=1 on hold status) fails closed with LedgerStateError
            bad_row_db = Path(tmp) / "bad_row.sqlite3"
            budget_guard.PersistentBudgetLedger(bad_row_db, budget_cap_usd=2.0)
            with closing(sqlite3.connect(str(bad_row_db))) as conn:
                conn.execute("INSERT INTO reservations VALUES ('bad', 'interrupted', 100000, NULL, 1)")
                conn.commit()
            with self.assertRaises(budget_guard.LedgerStateError):
                budget_guard.PersistentBudgetLedger(bad_row_db, budget_cap_usd=2.0)


if __name__ == "__main__":
    unittest.main()
