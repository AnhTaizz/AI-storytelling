"""Persistent worst-case API budget reservation and reconciliation ledger.

Uses a Windows-safe SQLite transactional ledger (``BEGIN IMMEDIATE``) with exact
integer micro-USD arithmetic (1 USD = 1,000,000 micro-USD, conservative
``ROUND_CEILING``) to guarantee atomic cross-instance and cross-process budget
enforcement.

Provider accounting semantics:
- ``reasoning_tokens_included_in_max_output`` defaults to ``False`` (conservative:
  bills ``reasoning_output_tokens`` in addition to ``max_output_tokens``). Set to
  ``True`` only when a provider's verified contract includes reasoning tokens
  inside ``max_output_tokens`` so they are not double-counted.
- ``assume_cached_input_discount`` defaults to ``False`` (conservative: bills
  ``cached_input_tokens`` at ``input_usd_per_1m`` rather than assuming an
  unconfirmed discount). Set to ``True`` only when a provider's cached-input rate
  is explicitly verified.

Pure standard library; performs zero network calls and loads zero credentials.
"""

from __future__ import annotations

import math
import sqlite3
import uuid
from contextlib import closing
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation, ROUND_CEILING
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple, Union

MICRO_UNIT = 1_000_000
MICRO_DECIMAL = Decimal(MICRO_UNIT)
SCHEMA_VERSION = 1

VALID_STATUSES = frozenset({"reserved", "interrupted", "unknown_cost", "reconciled"})
HOLD_STATUSES = frozenset({"reserved", "interrupted", "unknown_cost"})
NumberLike = Union[int, float, Decimal, str]


class LedgerStateError(ValueError):
    """Raised when the ledger file is corrupted, malformed, or misconfigured."""


class BudgetCeilingViolatedError(ValueError):
    """Raised when a prior reconciliation exceeded the global budget ceiling."""


class ReservationOverrunLockError(ValueError):
    """Raised when an unexplained request reservation overrun locked new reservations."""


def _validate_non_negative_int(value: Any, name: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be a non-negative integer.")
    if value < 0:
        raise ValueError(f"{name} must be non-negative.")
    return value


def _to_decimal_non_negative(value: Any, name: str) -> Decimal:
    if isinstance(value, bool):
        raise ValueError(f"{name} must be a finite non-negative number, not bool.")
    if isinstance(value, float):
        if not math.isfinite(value):
            raise ValueError(f"{name} must be finite (got {value!r}).")
        dec = Decimal(str(value))
    elif isinstance(value, int):
        dec = Decimal(value)
    elif isinstance(value, Decimal):
        if not value.is_finite():
            raise ValueError(f"{name} must be finite (got {value!r}).")
        dec = value
    elif isinstance(value, str):
        try:
            dec = Decimal(value.strip())
        except InvalidOperation as exc:
            raise ValueError(f"{name} is not a valid decimal: {value!r}") from exc
        if not dec.is_finite():
            raise ValueError(f"{name} must be finite (got {value!r}).")
    else:
        raise ValueError(f"{name} must be a finite non-negative number.")
    if dec < 0:
        raise ValueError(f"{name} must be non-negative.")
    return dec


def _usd_to_micros_ceil(value: Any, name: str) -> int:
    """Convert USD amount to integer micro-USD rounding UP (conservative)."""
    dec = _to_decimal_non_negative(value, name)
    return int((dec * MICRO_DECIMAL).to_integral_value(rounding=ROUND_CEILING))


def _usd_to_micros_exact_cap(value: Any, name: str) -> int:
    """Convert budget cap USD to integer micro-USD without ever rounding UP.

    Rejects unsupported sub-micro-USD precision (> 6 decimal places) so a cap
    is never inflated above granted funds.
    """
    dec = _to_decimal_non_negative(value, name)
    scaled = dec * MICRO_DECIMAL
    if scaled != int(scaled):
        raise ValueError(
            f"{name} exceeds supported micro-USD precision (6 decimal places): {value!r}."
        )
    return int(scaled)


def _micros_to_usd(micros: int) -> float:
    return float(Decimal(micros) / MICRO_DECIMAL)


@dataclass(frozen=True)
class RequestCeiling:
    """Explicit worst-case billable token ceiling for one request (with retries)."""

    request_id: str
    input_tokens: int
    max_output_tokens: int
    input_usd_per_1m: NumberLike
    output_usd_per_1m: NumberLike
    max_retries: int = 0
    reasoning_output_tokens: int = 0
    cached_input_tokens: int = 0
    cached_input_usd_per_1m: NumberLike = 0.0
    reasoning_tokens_included_in_max_output: bool = False
    assume_cached_input_discount: bool = False

    def __post_init__(self) -> None:
        if not isinstance(self.request_id, str) or not self.request_id.strip():
            raise ValueError("request_id must be a non-empty string.")
        _validate_non_negative_int(self.input_tokens, "input_tokens")
        _validate_non_negative_int(self.max_output_tokens, "max_output_tokens")
        _validate_non_negative_int(self.max_retries, "max_retries")
        _validate_non_negative_int(self.reasoning_output_tokens, "reasoning_output_tokens")
        _validate_non_negative_int(self.cached_input_tokens, "cached_input_tokens")
        _to_decimal_non_negative(self.input_usd_per_1m, "input_usd_per_1m")
        _to_decimal_non_negative(self.output_usd_per_1m, "output_usd_per_1m")
        _to_decimal_non_negative(self.cached_input_usd_per_1m, "cached_input_usd_per_1m")
        if not isinstance(self.reasoning_tokens_included_in_max_output, bool):
            raise ValueError("reasoning_tokens_included_in_max_output must be bool.")
        if not isinstance(self.assume_cached_input_discount, bool):
            raise ValueError("assume_cached_input_discount must be bool.")

    def worst_case_micros(self) -> int:
        """Maximum possible spend in integer micro-USD (rounded UP conservatively)."""
        attempts = Decimal(1 + self.max_retries)
        in_rate = _to_decimal_non_negative(self.input_usd_per_1m, "input_usd_per_1m")
        out_rate = _to_decimal_non_negative(self.output_usd_per_1m, "output_usd_per_1m")
        cached_rate = (
            _to_decimal_non_negative(self.cached_input_usd_per_1m, "cached_input_usd_per_1m")
            if self.assume_cached_input_discount
            else in_rate
        )
        billable_output = (
            self.max_output_tokens
            if self.reasoning_tokens_included_in_max_output
            else self.max_output_tokens + self.reasoning_output_tokens
        )
        # Cost in micro-USD = attempts * (tokens * rate_per_1m)
        # Because (tokens / 1_000_000) * rate * 1_000_000 == tokens * rate
        total_micros_dec = attempts * (
            Decimal(self.input_tokens) * in_rate
            + Decimal(self.cached_input_tokens) * cached_rate
            + Decimal(billable_output) * out_rate
        )
        return int(total_micros_dec.to_integral_value(rounding=ROUND_CEILING))

    def worst_case_usd(self) -> float:
        """Maximum possible spend across initial attempt plus all allowed retries."""
        return _micros_to_usd(self.worst_case_micros())


class PersistentBudgetLedger:
    """SQLite transactional budget guard supporting cross-process reservations and restarts.

    All reads and writes execute against SQLite with ``BEGIN IMMEDIATE`` locking
    and zero stale in-memory caching.
    """

    def __init__(
        self,
        ledger_path: Path,
        budget_cap_usd: NumberLike,
        *,
        timeout_seconds: float = 30.0,
    ) -> None:
        self.budget_cap_micros = _usd_to_micros_exact_cap(budget_cap_usd, "budget_cap_usd")
        self.budget_cap_usd = _micros_to_usd(self.budget_cap_micros)
        if isinstance(timeout_seconds, bool) or not isinstance(timeout_seconds, (int, float)):
            raise ValueError("timeout_seconds must be a positive finite number.")
        if not math.isfinite(timeout_seconds) or timeout_seconds <= 0:
            raise ValueError("timeout_seconds must be a positive finite number.")
        self.timeout_seconds = float(timeout_seconds)
        self.ledger_path = Path(ledger_path)
        self.ledger_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_or_verify_db()

    def _connect(self) -> sqlite3.Connection:
        conn: Optional[sqlite3.Connection] = None
        try:
            conn = sqlite3.connect(
                str(self.ledger_path),
                timeout=self.timeout_seconds,
                isolation_level=None,
            )
            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA busy_timeout = 30000")
            conn.execute("PRAGMA synchronous = FULL")
            return conn
        except sqlite3.Error as exc:
            if conn is not None:
                try:
                    conn.close()
                except sqlite3.Error:
                    pass
            raise LedgerStateError(f"Failed to open budget ledger: {exc}") from exc

    def _init_or_verify_db(self) -> None:
        try:
            with closing(self._connect()) as conn:
                conn.execute("PRAGMA journal_mode = WAL")
                conn.execute("BEGIN IMMEDIATE")
                try:
                    conn.execute(
                        """
                        CREATE TABLE IF NOT EXISTS ledger_meta (
                            id INTEGER PRIMARY KEY CHECK (id = 1),
                            schema_version INTEGER NOT NULL,
                            ledger_id TEXT NOT NULL,
                            budget_cap_micros INTEGER NOT NULL CHECK (budget_cap_micros >= 0),
                            ceiling_violated INTEGER NOT NULL DEFAULT 0 CHECK (ceiling_violated IN (0, 1)),
                            reservation_overrun_locked INTEGER NOT NULL DEFAULT 0 CHECK (reservation_overrun_locked IN (0, 1))
                        )
                        """
                    )
                    # Safe migration for schema v1 ledgers created before reservation_overrun_locked
                    cols = {r["name"] for r in conn.execute("PRAGMA table_info(ledger_meta)").fetchall()}
                    if "reservation_overrun_locked" not in cols:
                        conn.execute(
                            "ALTER TABLE ledger_meta ADD COLUMN reservation_overrun_locked INTEGER NOT NULL DEFAULT 0"
                        )
                    conn.execute(
                        """
                        CREATE TABLE IF NOT EXISTS reservations (
                            request_id TEXT PRIMARY KEY,
                            status TEXT NOT NULL CHECK (status IN ('reserved', 'interrupted', 'unknown_cost', 'reconciled')),
                            reserved_micros INTEGER NOT NULL CHECK (reserved_micros >= 0),
                            actual_micros INTEGER CHECK (actual_micros IS NULL OR actual_micros >= 0),
                            exceeded_reservation INTEGER NOT NULL DEFAULT 0 CHECK (exceeded_reservation IN (0, 1))
                        )
                        """
                    )
                    row = conn.execute(
                        "SELECT schema_version, ledger_id, budget_cap_micros, ceiling_violated FROM ledger_meta WHERE id = 1"
                    ).fetchone()
                    if row is None:
                        conn.execute(
                            "INSERT INTO ledger_meta (id, schema_version, ledger_id, budget_cap_micros, ceiling_violated, reservation_overrun_locked) "
                            "VALUES (1, ?, ?, ?, 0, 0)",
                            (SCHEMA_VERSION, str(uuid.uuid4()), self.budget_cap_micros),
                        )
                    else:
                        if int(row["schema_version"]) != SCHEMA_VERSION:
                            raise LedgerStateError(
                                f"Unsupported ledger schema_version: {row['schema_version']}"
                            )
                        if int(row["budget_cap_micros"]) != self.budget_cap_micros:
                            raise LedgerStateError(
                                f"Budget cap mismatch: ledger configured for {_micros_to_usd(int(row['budget_cap_micros'])):.6f} USD, "
                                f"requested {self.budget_cap_usd:.6f} USD."
                            )
                    self._validate_rows_integrity(conn)
                    # Defect E fix: atomically backfill overrun & ceiling locks from persisted rows
                    # Covers BOTH legacy DBs missing the column AND badly-migrated DBs with lock=0.
                    overrun_exists = conn.execute(
                        "SELECT 1 FROM reservations WHERE exceeded_reservation = 1 OR "
                        "(status = 'reconciled' AND actual_micros > reserved_micros) LIMIT 1"
                    ).fetchone()
                    if overrun_exists is not None:
                        conn.execute(
                            "UPDATE reservations SET exceeded_reservation = 1 "
                            "WHERE status = 'reconciled' AND actual_micros > reserved_micros"
                        )
                        conn.execute("UPDATE ledger_meta SET reservation_overrun_locked = 1 WHERE id = 1")
                    if self._compute_committed_micros(conn) > self.budget_cap_micros:
                        conn.execute("UPDATE ledger_meta SET ceiling_violated = 1 WHERE id = 1")
                    conn.execute("COMMIT")
                except Exception:
                    conn.execute("ROLLBACK")
                    raise
        except LedgerStateError:
            raise
        except sqlite3.Error as exc:
            raise LedgerStateError(f"Corrupted or unreadable budget ledger: {exc}") from exc

    @staticmethod
    def _validate_rows_integrity(conn: sqlite3.Connection) -> None:
        rows = conn.execute(
            "SELECT request_id, status, reserved_micros, actual_micros, exceeded_reservation FROM reservations"
        ).fetchall()
        for r in rows:
            status = r["status"]
            if status not in VALID_STATUSES:
                raise LedgerStateError(f"Invalid status in ledger: {status!r}")
            if int(r["reserved_micros"]) < 0:
                raise LedgerStateError(f"Negative reserved_micros for {r['request_id']!r}")
            if status == "reconciled" and (r["actual_micros"] is None or int(r["actual_micros"]) < 0):
                raise LedgerStateError(f"Invalid reconciled actual_micros for {r['request_id']!r}")
            if status in HOLD_STATUSES and r["actual_micros"] is not None:
                raise LedgerStateError(f"Non-null actual_micros for hold status {status!r}")
            if status in HOLD_STATUSES and int(r["exceeded_reservation"]) == 1:
                raise LedgerStateError(f"Contradictory exceeded_reservation=1 on hold status {status!r}")

    @staticmethod
    def _compute_committed_micros(conn: sqlite3.Connection) -> int:
        row = conn.execute(
            """
            SELECT COALESCE(SUM(
                CASE
                    WHEN status IN ('reserved', 'interrupted', 'unknown_cost') THEN reserved_micros
                    WHEN status = 'reconciled' THEN actual_micros
                    ELSE 0
                END
            ), 0) AS total
            FROM reservations
            """
        ).fetchone()
        return int(row["total"])

    @staticmethod
    def _row_to_dict(row: sqlite3.Row) -> Dict[str, Any]:
        actual = row["actual_micros"]
        return {
            "request_id": row["request_id"],
            "status": row["status"],
            "reserved_micros": int(row["reserved_micros"]),
            "reserved_usd": _micros_to_usd(int(row["reserved_micros"])),
            "actual_micros": int(actual) if actual is not None else None,
            "actual_usd": _micros_to_usd(int(actual)) if actual is not None else None,
            "exceeded_reservation": bool(row["exceeded_reservation"]),
        }

    def committed_micros(self) -> int:
        """Sum of active reservations, unknown-cost/interrupted holds, and reconciled actual spend."""
        try:
            with closing(self._connect()) as conn:
                self._validate_rows_integrity(conn)
                return self._compute_committed_micros(conn)
        except LedgerStateError:
            raise
        except sqlite3.Error as exc:
            raise LedgerStateError(f"Failed to read committed spend: {exc}") from exc

    def committed_usd(self) -> float:
        return _micros_to_usd(self.committed_micros())

    def remaining_micros(self) -> int:
        return self.budget_cap_micros - self.committed_micros()

    def remaining_usd(self) -> float:
        return _micros_to_usd(self.remaining_micros())

    def ceiling_violated(self) -> bool:
        try:
            with closing(self._connect()) as conn:
                row = conn.execute("SELECT ceiling_violated FROM ledger_meta WHERE id = 1").fetchone()
                if row is None:
                    raise LedgerStateError("Missing ledger_meta row.")
                return bool(row["ceiling_violated"])
        except LedgerStateError:
            raise
        except sqlite3.Error as exc:
            raise LedgerStateError(f"Failed to read ceiling state: {exc}") from exc

    def reservation_overrun_locked(self) -> bool:
        try:
            with closing(self._connect()) as conn:
                row = conn.execute(
                    "SELECT reservation_overrun_locked FROM ledger_meta WHERE id = 1"
                ).fetchone()
                if row is None:
                    raise LedgerStateError("Missing ledger_meta row.")
                return bool(row["reservation_overrun_locked"])
        except LedgerStateError:
            raise
        except sqlite3.Error as exc:
            raise LedgerStateError(f"Failed to read overrun lock state: {exc}") from exc

    def get_record(self, request_id: str) -> Optional[Dict[str, Any]]:
        try:
            with closing(self._connect()) as conn:
                row = conn.execute(
                    "SELECT request_id, status, reserved_micros, actual_micros, exceeded_reservation "
                    "FROM reservations WHERE request_id = ?",
                    (request_id,),
                ).fetchone()
                return self._row_to_dict(row) if row is not None else None
        except sqlite3.Error as exc:
            raise LedgerStateError(f"Failed to read record {request_id!r}: {exc}") from exc

    def list_records(self) -> List[Dict[str, Any]]:
        try:
            with closing(self._connect()) as conn:
                rows = conn.execute(
                    "SELECT request_id, status, reserved_micros, actual_micros, exceeded_reservation "
                    "FROM reservations ORDER BY request_id ASC"
                ).fetchall()
                return [self._row_to_dict(r) for r in rows]
        except sqlite3.Error as exc:
            raise LedgerStateError(f"Failed to list records: {exc}") from exc

    def reserve(self, ceiling: RequestCeiling) -> Dict[str, Any]:
        """Atomically reserve worst-case ceiling before dispatch; raises ValueError if over cap."""
        if not isinstance(ceiling, RequestCeiling):
            raise ValueError("ceiling must be a RequestCeiling instance.")
        need_micros = ceiling.worst_case_micros()
        try:
            with closing(self._connect()) as conn:
                conn.execute("BEGIN IMMEDIATE")
                try:
                    meta = conn.execute(
                        "SELECT budget_cap_micros, ceiling_violated, reservation_overrun_locked FROM ledger_meta WHERE id = 1"
                    ).fetchone()
                    if meta is None:
                        raise LedgerStateError("Corrupted ledger: missing ledger_meta.")
                    if int(meta["budget_cap_micros"]) != self.budget_cap_micros:
                        raise LedgerStateError("Ledger budget cap changed unexpectedly.")
                    if int(meta["ceiling_violated"]) == 1:
                        raise BudgetCeilingViolatedError(
                            "Budget ceiling was previously violated; new reservations are blocked."
                        )
                    if int(meta["reservation_overrun_locked"]) == 1:
                        raise ReservationOverrunLockError(
                            "Unexplained request reservation overrun locked new reservations until operator review."
                        )
                    self._validate_rows_integrity(conn)
                    existing = conn.execute(
                        "SELECT 1 FROM reservations WHERE request_id = ?",
                        (ceiling.request_id,),
                    ).fetchone()
                    if existing is not None:
                        raise ValueError(f"Duplicate request_id: {ceiling.request_id}")
                    committed = self._compute_committed_micros(conn)
                    remaining = self.budget_cap_micros - committed
                    if need_micros > remaining:
                        raise ValueError(
                            f"Budget exceeded: need {_micros_to_usd(need_micros):.6f} USD, "
                            f"remaining {_micros_to_usd(remaining):.6f} USD."
                        )
                    conn.execute(
                        "INSERT INTO reservations (request_id, status, reserved_micros, actual_micros, exceeded_reservation) "
                        "VALUES (?, 'reserved', ?, NULL, 0)",
                        (ceiling.request_id, need_micros),
                    )
                    row = conn.execute(
                        "SELECT request_id, status, reserved_micros, actual_micros, exceeded_reservation "
                        "FROM reservations WHERE request_id = ?",
                        (ceiling.request_id,),
                    ).fetchone()
                    conn.execute("COMMIT")
                    return self._row_to_dict(row)
                except Exception:
                    conn.execute("ROLLBACK")
                    raise
        except (ValueError, LedgerStateError, BudgetCeilingViolatedError):
            raise
        except sqlite3.Error as exc:
            raise LedgerStateError(f"Atomic reservation failed: {exc}") from exc

    def reconcile(
        self,
        request_id: str,
        *,
        actual_usd: Optional[NumberLike],
        status: str = "reconciled",
    ) -> Dict[str, Any]:
        """Reconcile actual provider spend, or hold worst-case reservation if unknown/interrupted.

        State machine:
        - ``reserved`` -> ``interrupted`` | ``unknown_cost`` | ``reconciled``
        - ``interrupted`` -> ``interrupted`` (idempotent) | ``unknown_cost`` | ``reconciled``
        - ``unknown_cost`` -> ``unknown_cost`` (idempotent) | ``reconciled``
        - ``reconciled`` -> ``reconciled`` ONLY when ``actual_usd`` matches existing
          reconciled micro-USD (idempotent); conflicting terminal updates raise ``ValueError``.
        """
        if not isinstance(request_id, str) or not request_id.strip():
            raise ValueError("request_id must be a non-empty string.")
        if status not in {"reconciled", "interrupted", "unknown_cost"}:
            raise ValueError(f"Unsupported reconciliation status: {status!r}")

        actual_micros: Optional[int] = None
        if status == "reconciled":
            if actual_usd is None:
                raise ValueError("reconciled status requires non-negative actual_usd.")
            actual_micros = _usd_to_micros_ceil(actual_usd, "actual_usd")
        else:
            if actual_usd is not None:
                raise ValueError(f"{status} status requires actual_usd=None.")

        try:
            with closing(self._connect()) as conn:
                conn.execute("BEGIN IMMEDIATE")
                try:
                    self._validate_rows_integrity(conn)
                    prev = conn.execute(
                        "SELECT request_id, status, reserved_micros, actual_micros, exceeded_reservation "
                        "FROM reservations WHERE request_id = ?",
                        (request_id,),
                    ).fetchone()
                    if prev is None:
                        raise KeyError(f"Unknown request_id: {request_id}")

                    prev_status = prev["status"]
                    prev_reserved = int(prev["reserved_micros"])
                    prev_actual = int(prev["actual_micros"]) if prev["actual_micros"] is not None else None

                    if prev_status == "reconciled":
                        if status == "reconciled" and actual_micros == prev_actual:
                            conn.execute("COMMIT")
                            return self._row_to_dict(prev)
                        raise ValueError(
                            f"Conflicting terminal reconciliation for {request_id!r}: "
                            f"already reconciled at {_micros_to_usd(prev_actual or 0):.6f} USD."
                        )

                    if prev_status == "unknown_cost" and status == "interrupted":
                        raise ValueError(
                            f"Illegal state transition for {request_id!r}: unknown_cost -> interrupted."
                        )

                    if status == "reconciled":
                        assert actual_micros is not None
                        exceeded = 1 if actual_micros > prev_reserved else 0
                        conn.execute(
                            "UPDATE reservations SET status = 'reconciled', actual_micros = ?, exceeded_reservation = ? "
                            "WHERE request_id = ?",
                            (actual_micros, exceeded, request_id),
                        )
                        if exceeded == 1:
                            conn.execute("UPDATE ledger_meta SET reservation_overrun_locked = 1 WHERE id = 1")
                        committed = self._compute_committed_micros(conn)
                        if committed > self.budget_cap_micros:
                            conn.execute("UPDATE ledger_meta SET ceiling_violated = 1 WHERE id = 1")
                    else:
                        conn.execute(
                            "UPDATE reservations SET status = ?, actual_micros = NULL WHERE request_id = ?",
                            (status, request_id),
                        )

                    updated = conn.execute(
                        "SELECT request_id, status, reserved_micros, actual_micros, exceeded_reservation "
                        "FROM reservations WHERE request_id = ?",
                        (request_id,),
                    ).fetchone()
                    conn.execute("COMMIT")
                    return self._row_to_dict(updated)
                except Exception:
                    conn.execute("ROLLBACK")
                    raise
        except (KeyError, ValueError, LedgerStateError):
            raise
        except sqlite3.Error as exc:
            raise LedgerStateError(f"Reconciliation failed: {exc}") from exc


class GuardedDispatchAdapter:
    """Mock-only local adapter illustrating reserve -> dispatch -> reconcile lifecycle.

    Accepts an in-process callable transport; performs zero network calls.
    """

    def __init__(self, ledger: PersistentBudgetLedger) -> None:
        self.ledger = ledger

    def execute(
        self,
        ceiling: RequestCeiling,
        transport: Callable[[RequestCeiling], Tuple[Any, Optional[NumberLike]]],
    ) -> Tuple[Any, Dict[str, Any]]:
        self.ledger.reserve(ceiling)
        try:
            payload, actual_usd = transport(ceiling)
        except TimeoutError:
            self.ledger.reconcile(ceiling.request_id, actual_usd=None, status="unknown_cost")
            raise
        except Exception:
            self.ledger.reconcile(ceiling.request_id, actual_usd=None, status="interrupted")
            raise
        if actual_usd is None:
            rec = self.ledger.reconcile(ceiling.request_id, actual_usd=None, status="unknown_cost")
        else:
            rec = self.ledger.reconcile(ceiling.request_id, actual_usd=actual_usd, status="reconciled")
        return payload, rec
