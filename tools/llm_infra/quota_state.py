"""Transactional operational state ledger (SQLite rollback journal, schema v2).

All timestamps are Unix seconds. Uses DELETE rollback journal (never WAL) for
Windows compatibility and safe read-only access by Ops Dashboard.
"""
from contextlib import closing, contextmanager
from pathlib import Path
import sqlite3
import threading
import time
from typing import Any, Optional
from urllib.parse import quote

from tools.llm_infra.quota_policy import REASONS
from tools.story_extraction.gemini_key_pool_v1 import GeminiConfigError


SCHEMA_VERSION = 2
_BUSY_TIMEOUT_MS = 5000
_CIRCUIT_STATES = frozenset({"CLOSED", "OPEN", "HALF_OPEN"})
_ATTEMPT_STATUSES = frozenset({"RESERVED", "SUCCESS", "FAILED", "UNCERTAIN"})


class QuotaStateError(GeminiConfigError):
    """An unusable state file; a config error so the CLI reports it without a traceback."""


def validate_scope(*fields):
    if any(not isinstance(v, str) or not v.strip() or len(v) > 128 or not v.isprintable()
           for v in fields):
        raise ValueError("Invalid quota scope")


def _escape_like(value: str) -> str:
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def _ensure_v2_tables(db: sqlite3.Connection) -> None:
    db.execute("""CREATE TABLE IF NOT EXISTS quota (
        provider TEXT, model TEXT, project_alias TEXT, blocked_until REAL,
        reason TEXT, unknown_streak INTEGER, recorded_at REAL, updated_at REAL,
        PRIMARY KEY(provider, model, project_alias))""")
    db.execute("""CREATE TABLE IF NOT EXISTS circuit_breakers (
        provider TEXT, model TEXT, scope TEXT, state TEXT,
        consecutive_failures INTEGER, opened_at REAL, cooldown_until REAL,
        half_open_probe_id TEXT, probe_expires_at REAL, last_error_code TEXT,
        updated_at REAL,
        PRIMARY KEY(provider, model, scope))""")
    db.execute("""CREATE TABLE IF NOT EXISTS retry_budgets (
        budget_key TEXT PRIMARY KEY,
        logical_requests INTEGER, repair_attempts INTEGER,
        candidate_attempts INTEGER, physical_attempts INTEGER,
        wait_seconds REAL, started_at REAL, exhausted_reason TEXT,
        updated_at REAL)""")
    db.execute("""CREATE TABLE IF NOT EXISTS rate_reservations (
        reservation_id TEXT PRIMARY KEY,
        provider TEXT, model TEXT, scope TEXT,
        window_kind TEXT, window_key TEXT,
        requests INTEGER, tokens_reserved INTEGER, tokens_actual INTEGER,
        is_estimated INTEGER, created_at REAL, expires_at REAL)""")
    db.execute("""CREATE INDEX IF NOT EXISTS rate_reservations_scope_window
        ON rate_reservations(provider, model, scope, window_kind, window_key)""")
    db.execute("""CREATE TABLE IF NOT EXISTS dispatch_attempts (
        attempt_id TEXT PRIMARY KEY,
        run_id TEXT, stage TEXT, request_id TEXT,
        provider TEXT, model TEXT, scope TEXT,
        logical_attempt INTEGER, candidate_index INTEGER,
        status TEXT, error_code TEXT,
        reserved_at REAL, completed_at REAL)""")
    db.execute("""CREATE INDEX IF NOT EXISTS dispatch_attempts_run_stage
        ON dispatch_attempts(run_id, stage, request_id)""")


class QuotaStateStore:
    def __init__(self, path: str | Path | None, *, clock=time.time):
        self.path = None if path is None or str(path) == ":memory:" else Path(path)
        self._lock = threading.RLock()
        self._memory = (
            sqlite3.connect(":memory:", check_same_thread=False, isolation_level=None)
            if self.path is None else None
        )
        if self._memory or self.path.exists():
            self.purge_expired(clock())

    @contextmanager
    def _connection(self, *, create=False, write=False):
        with self._lock:
            db = self._memory
            began = False
            try:
                if db is None:
                    if not create and not self.path.exists():
                        yield None
                        return
                    if create:
                        self.path.parent.mkdir(parents=True, exist_ok=True)
                    db = sqlite3.connect(self.path, timeout=_BUSY_TIMEOUT_MS / 1000.0, isolation_level=None)
                db.row_factory = sqlite3.Row
                db.execute(f"PRAGMA busy_timeout = {_BUSY_TIMEOUT_MS}")
                db.execute("BEGIN IMMEDIATE" if (write or create) else "BEGIN")
                began = True
                version = db.execute("PRAGMA user_version").fetchone()[0]
                if version in (0, 1):
                    if write or create or self._memory is not None:
                        _ensure_v2_tables(db)
                        db.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")
                elif version != SCHEMA_VERSION:
                    raise sqlite3.DatabaseError(f"Unsupported quota schema version {version}")
                yield db
                if began:
                    db.execute("COMMIT")
                    began = False
            except (OSError, sqlite3.Error):
                if began and db is not None:
                    try:
                        db.execute("ROLLBACK")
                    except sqlite3.Error:
                        pass
                raise QuotaStateError(f"Cannot use quota state at {self.path}. "
                                      "The file can be deleted to clear quota history.") from None
            except BaseException:
                if began and db is not None:
                    try:
                        db.execute("ROLLBACK")
                    except sqlite3.Error:
                        pass
                raise
            finally:
                if db is not None and self._memory is None:
                    db.close()

    def _has_table(self, db: sqlite3.Connection, name: str) -> bool:
        row = db.execute("SELECT 1 FROM sqlite_schema WHERE type='table' AND name=?", (name,)).fetchone()
        return row is not None

    # ------------------------------------------------------------------ quota cooldowns

    def block(self, provider, model, project_alias, until, reason, now):
        validate_scope(provider, model, project_alias)
        if reason not in REASONS:
            raise ValueError("Invalid quota reason")
        with self._connection(create=True, write=True) as db:
            db.execute("""INSERT INTO quota VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(provider,model,project_alias) DO UPDATE SET
                blocked_until=max(blocked_until,excluded.blocked_until),
                reason=CASE WHEN excluded.blocked_until >= blocked_until
                            THEN excluded.reason ELSE reason END,
                unknown_streak=CASE WHEN excluded.unknown_streak=1 THEN unknown_streak+1 ELSE 0 END,
                updated_at=excluded.updated_at""",
                       (provider, model, project_alias, until, reason, int(reason == "UNKNOWN_429"), now, now))

    def _row(self, provider, model, alias):
        validate_scope(provider, model, alias)
        with self._connection() as db:
            if db and self._has_table(db, "quota"):
                return db.execute("""SELECT blocked_until, unknown_streak FROM quota
                    WHERE provider=? AND model=? AND project_alias=?""", (provider, model, alias)).fetchone()

    def blocked_until(self, provider, model, alias, now):
        row = self._row(provider, model, alias)
        return row[0] if row and row[0] > now else None

    def unknown_streak(self, provider, model, alias):
        row = self._row(provider, model, alias)
        return row[1] if row else 0

    def record_success(self, provider, model, alias, now):
        validate_scope(provider, model, alias)
        with self._connection(write=True) as db:
            if db and self._has_table(db, "quota"):
                scope = (provider, model, alias)
                db.execute("""DELETE FROM quota WHERE provider=? AND model=? AND project_alias=?
                    AND blocked_until<=?""", (*scope, now))
                db.execute("""UPDATE quota SET unknown_streak=0, updated_at=?
                    WHERE provider=? AND model=? AND project_alias=?""", (now, *scope))

    def active_blocks(self, now):
        with self._connection() as db:
            if db and self._has_table(db, "quota"):
                return [dict(r) for r in db.execute("""SELECT * FROM quota WHERE blocked_until>?
                    ORDER BY provider,model,project_alias""", (now,))]
            return []

    def purge_expired(self, now):
        with self._connection(write=True) as db:
            if db:
                if self._has_table(db, "quota"):
                    db.execute("DELETE FROM quota WHERE blocked_until<=?", (now,))
                if self._has_table(db, "rate_reservations"):
                    db.execute("DELETE FROM rate_reservations WHERE expires_at<=?", (now,))

    # ------------------------------------------------------------------ circuit breakers

    def get_circuit(self, provider: str, model: str, scope: str) -> Optional[dict[str, Any]]:
        validate_scope(provider, model, scope)
        with self._connection() as db:
            if db and self._has_table(db, "circuit_breakers"):
                row = db.execute(
                    "SELECT * FROM circuit_breakers WHERE provider=? AND model=? AND scope=?",
                    (provider, model, scope),
                ).fetchone()
                return dict(row) if row is not None else None
            return None

    def try_acquire_circuit_dispatch(
        self, provider: str, model: str, scope: str, now: float,
        *, probe_id: str, probe_lease_seconds: float,
    ) -> tuple[bool, str, Optional[float], bool]:
        """Atomically check circuit state and, if OPEN cooldown expired, grant one HALF_OPEN probe lease.
        Returns (allowed, state, cooldown_until, is_probe)."""
        validate_scope(provider, model, scope)
        with self._connection(create=True, write=True) as db:
            row = db.execute(
                "SELECT * FROM circuit_breakers WHERE provider=? AND model=? AND scope=?",
                (provider, model, scope),
            ).fetchone()
            if row is None or row["state"] == "CLOSED":
                return True, "CLOSED", None, False
            state = row["state"]
            cooldown = row["cooldown_until"]
            if state == "OPEN":
                if cooldown is not None and now < cooldown:
                    return False, "OPEN", cooldown, False
                db.execute(
                    """UPDATE circuit_breakers
                       SET state='HALF_OPEN', half_open_probe_id=?, probe_expires_at=?, updated_at=?
                       WHERE provider=? AND model=? AND scope=?""",
                    (probe_id, now + probe_lease_seconds, now, provider, model, scope),
                )
                return True, "HALF_OPEN", None, True
            # state == HALF_OPEN
            probe_exp = row["probe_expires_at"]
            if probe_exp is not None and now < probe_exp:
                return False, "HALF_OPEN", probe_exp, False
            db.execute(
                """UPDATE circuit_breakers
                   SET half_open_probe_id=?, probe_expires_at=?, updated_at=?
                   WHERE provider=? AND model=? AND scope=?""",
                (probe_id, now + probe_lease_seconds, now, provider, model, scope),
            )
            return True, "HALF_OPEN", None, True

    def record_circuit_success(
        self, provider: str, model: str, scope: str, now: float,
        *, probe_id: Optional[str] = None,
    ) -> bool:
        """Close the circuit unless a stale probe completion tries to overwrite a newer state."""
        validate_scope(provider, model, scope)
        with self._connection(create=True, write=True) as db:
            row = db.execute(
                "SELECT state, half_open_probe_id FROM circuit_breakers WHERE provider=? AND model=? AND scope=?",
                (provider, model, scope),
            ).fetchone()
            if probe_id is not None:
                if row is None or row["state"] != "HALF_OPEN" or row["half_open_probe_id"] != probe_id:
                    return False
            db.execute(
                """INSERT INTO circuit_breakers
                   (provider, model, scope, state, consecutive_failures, opened_at, cooldown_until,
                    half_open_probe_id, probe_expires_at, last_error_code, updated_at)
                   VALUES (?, ?, ?, 'CLOSED', 0, NULL, NULL, NULL, NULL, NULL, ?)
                   ON CONFLICT(provider, model, scope) DO UPDATE SET
                   state='CLOSED', consecutive_failures=0, opened_at=NULL, cooldown_until=NULL,
                   half_open_probe_id=NULL, probe_expires_at=NULL, last_error_code=NULL, updated_at=excluded.updated_at""",
                (provider, model, scope, now),
            )
            return True

    def release_circuit_probe(self, provider: str, model: str, scope: str, probe_id: str, now: float) -> None:
        """Release an acquired HALF_OPEN probe lease if preflight rejected the dispatch before HTTP."""
        validate_scope(provider, model, scope)
        with self._connection(write=True) as db:
            if db and self._has_table(db, "circuit_breakers"):
                db.execute(
                    """UPDATE circuit_breakers
                       SET state='OPEN', cooldown_until=?, half_open_probe_id=NULL,
                           probe_expires_at=NULL, updated_at=?
                       WHERE provider=? AND model=? AND scope=?
                         AND state='HALF_OPEN' AND half_open_probe_id=?""",
                    (now, now, provider, model, scope, probe_id),
                )

    def record_circuit_failure(
        self, provider: str, model: str, scope: str, error_code: str, now: float,
        *, failure_threshold: int, cooldown_seconds: float, probe_id: Optional[str] = None,
    ) -> Optional[dict[str, Any]]:
        validate_scope(provider, model, scope)
        with self._connection(create=True, write=True) as db:
            row = db.execute(
                "SELECT * FROM circuit_breakers WHERE provider=? AND model=? AND scope=?",
                (provider, model, scope),
            ).fetchone()
            if probe_id is not None:
                if row is None or row["state"] != "HALF_OPEN" or row["half_open_probe_id"] != probe_id:
                    return None
            prev_state = row["state"] if row is not None else "CLOSED"
            failures = (int(row["consecutive_failures"]) if row is not None else 0) + 1
            if prev_state == "HALF_OPEN" or failures >= failure_threshold:
                state = "OPEN"
                opened_at = now
                cooldown_until = now + cooldown_seconds
            else:
                state = "CLOSED"
                opened_at = None
                cooldown_until = None
            db.execute(
                """INSERT INTO circuit_breakers
                   (provider, model, scope, state, consecutive_failures, opened_at, cooldown_until,
                    half_open_probe_id, probe_expires_at, last_error_code, updated_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, NULL, NULL, ?, ?)
                   ON CONFLICT(provider, model, scope) DO UPDATE SET
                   state=excluded.state, consecutive_failures=excluded.consecutive_failures,
                   opened_at=excluded.opened_at, cooldown_until=excluded.cooldown_until,
                   half_open_probe_id=NULL, probe_expires_at=NULL,
                   last_error_code=excluded.last_error_code, updated_at=excluded.updated_at""",
                (provider, model, scope, state, failures, opened_at, cooldown_until, error_code[:64], now),
            )
            return {
                "provider": provider, "model": model, "scope": scope, "state": state,
                "consecutive_failures": failures, "cooldown_until": cooldown_until, "last_error_code": error_code[:64],
            }

    def active_circuits(self, now: float) -> list[dict[str, Any]]:
        with self._connection() as db:
            if db and self._has_table(db, "circuit_breakers"):
                return [dict(r) for r in db.execute(
                    "SELECT * FROM circuit_breakers WHERE state != 'CLOSED' ORDER BY provider, model, scope"
                )]
            return []

    # ------------------------------------------------------------------ retry budgets

    def load_budget(self, budget_key: str) -> Optional[dict[str, Any]]:
        validate_scope(budget_key)
        with self._connection() as db:
            if db and self._has_table(db, "retry_budgets"):
                row = db.execute("SELECT * FROM retry_budgets WHERE budget_key=?", (budget_key,)).fetchone()
                return dict(row) if row is not None else None
            return None

    def consume_budget_atomic(
        self, budget_key: str, *, column: str, delta: float, limit: float,
        exhausted_reason: str, now: float,
    ) -> tuple[bool, dict[str, Any]]:
        """Atomically check and increment one retry_budgets column inside BEGIN IMMEDIATE."""
        allowed_cols = ("logical_requests", "repair_attempts", "candidate_attempts",
                        "physical_attempts", "wait_seconds")
        if column not in allowed_cols:
            raise ValueError(f"Invalid budget column: {column!r}")
        validate_scope(budget_key)
        with self._connection(create=True, write=True) as db:
            row = db.execute("SELECT * FROM retry_budgets WHERE budget_key=?", (budget_key,)).fetchone()
            if row is None:
                data = {
                    "budget_key": budget_key, "logical_requests": 0, "repair_attempts": 0,
                    "candidate_attempts": 0, "physical_attempts": 0, "wait_seconds": 0.0,
                    "started_at": now, "exhausted_reason": None, "updated_at": now,
                }
            else:
                data = dict(row)
            if data["exhausted_reason"] is not None:
                return False, data
            if data[column] + delta > limit:
                data["exhausted_reason"] = exhausted_reason
                data["updated_at"] = now
                db.execute(
                    """INSERT INTO retry_budgets
                       (budget_key, logical_requests, repair_attempts, candidate_attempts,
                        physical_attempts, wait_seconds, started_at, exhausted_reason, updated_at)
                       VALUES (:budget_key, :logical_requests, :repair_attempts, :candidate_attempts,
                               :physical_attempts, :wait_seconds, :started_at, :exhausted_reason, :updated_at)
                       ON CONFLICT(budget_key) DO UPDATE SET
                       exhausted_reason=COALESCE(retry_budgets.exhausted_reason, excluded.exhausted_reason),
                       updated_at=excluded.updated_at""",
                    data,
                )
                return False, data
            data[column] = data[column] + delta
            data["updated_at"] = now
            db.execute(
                """INSERT INTO retry_budgets
                   (budget_key, logical_requests, repair_attempts, candidate_attempts,
                    physical_attempts, wait_seconds, started_at, exhausted_reason, updated_at)
                   VALUES (:budget_key, :logical_requests, :repair_attempts, :candidate_attempts,
                           :physical_attempts, :wait_seconds, :started_at, :exhausted_reason, :updated_at)
                   ON CONFLICT(budget_key) DO UPDATE SET
                   logical_requests=excluded.logical_requests,
                   repair_attempts=excluded.repair_attempts,
                   candidate_attempts=excluded.candidate_attempts,
                   physical_attempts=excluded.physical_attempts,
                   wait_seconds=excluded.wait_seconds,
                   exhausted_reason=COALESCE(retry_budgets.exhausted_reason, excluded.exhausted_reason),
                   updated_at=excluded.updated_at""",
                data,
            )
            return True, data

    def reset_run_budgets(self, run_prefix: str) -> int:
        """Explicit owner-authorized recovery: clear persisted retry budgets for one exact run identity."""
        validate_scope(run_prefix)
        escaped = _escape_like(run_prefix)
        with self._connection(write=True) as db:
            if db and self._has_table(db, "retry_budgets"):
                cur = db.execute(
                    "DELETE FROM retry_budgets WHERE budget_key = ? OR budget_key LIKE ? ESCAPE '\\'",
                    (run_prefix, f"{escaped}:%"),
                )
                return cur.rowcount
            return 0

    def release_rate_reservation(self, reservation_id: str) -> None:
        if not reservation_id:
            return
        escaped = _escape_like(reservation_id)
        with self._connection(write=True) as db:
            if db and self._has_table(db, "rate_reservations"):
                db.execute(
                    "DELETE FROM rate_reservations WHERE reservation_id = ? OR reservation_id LIKE ? ESCAPE '\\'",
                    (reservation_id, f"{escaped}:%"),
                )

    # ------------------------------------------------------------------ rate limit reservations

    def try_reserve_rate(
        self, *, reservation_id: str, provider: str, model: str, scope: str,
        windows: list[tuple[str, str, float, Optional[int], Optional[int]]],
        tokens_reserved: int, now: float,
    ) -> tuple[bool, Optional[str], Optional[float]]:
        """Atomically check all configured (window_kind, window_key, expires_at, req_limit, tok_limit)
        and insert reservations if all fit. Returns (admitted, reason, retry_after_unix)."""
        validate_scope(provider, model, scope, reservation_id)
        with self._connection(create=True, write=True) as db:
            db.execute("DELETE FROM rate_reservations WHERE expires_at <= ?", (now,))
            for kind, wkey, expires_at, req_limit, tok_limit in windows:
                row = db.execute(
                    """SELECT COALESCE(SUM(requests), 0),
                              COALESCE(SUM(COALESCE(tokens_actual, tokens_reserved)), 0)
                       FROM rate_reservations
                       WHERE provider=? AND model=? AND scope=? AND window_kind=? AND window_key=? AND expires_at>?""",
                    (provider, model, scope, kind, wkey, now),
                ).fetchone()
                used_req, used_tok = int(row[0]), int(row[1])
                if req_limit is not None and used_req + 1 > req_limit:
                    return False, f"LOCAL_{kind.upper()}_LIMIT", expires_at
                if tok_limit is not None and used_tok + tokens_reserved > tok_limit:
                    return False, f"LOCAL_{kind.upper()}_LIMIT", expires_at
            for idx, (kind, wkey, expires_at, _req_limit, _tok_limit) in enumerate(windows):
                db.execute(
                    """INSERT INTO rate_reservations
                       (reservation_id, provider, model, scope, window_kind, window_key,
                        requests, tokens_reserved, tokens_actual, is_estimated, created_at, expires_at)
                       VALUES (?, ?, ?, ?, ?, ?, 1, ?, NULL, 1, ?, ?)""",
                    (f"{reservation_id}:{kind}:{idx}", provider, model, scope, kind, wkey,
                     tokens_reserved, now, expires_at),
                )
            return True, None, None

    def reconcile_rate_reservation(self, reservation_id: str, actual_tokens: int) -> None:
        if type(actual_tokens) is not int or actual_tokens < 0:
            return
        escaped = _escape_like(reservation_id)
        with self._connection(write=True) as db:
            if db and self._has_table(db, "rate_reservations"):
                db.execute(
                    "UPDATE rate_reservations SET tokens_actual=?, is_estimated=0 WHERE reservation_id = ? OR reservation_id LIKE ? ESCAPE '\\'",
                    (actual_tokens, reservation_id, f"{escaped}:%"),
                )

    # ------------------------------------------------------------------ physical dispatch attempts

    def reserve_dispatch_attempt(
        self, *, attempt_id: str, run_id: Optional[str], stage: str, request_id: str,
        provider: str, model: str, scope: str, logical_attempt: int = 1,
        candidate_index: int = 0, now: float,
    ) -> None:
        validate_scope(attempt_id, provider, model, scope)
        with self._connection(create=True, write=True) as db:
            db.execute(
                """INSERT INTO dispatch_attempts
                   (attempt_id, run_id, stage, request_id, provider, model, scope,
                    logical_attempt, candidate_index, status, error_code, reserved_at, completed_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'RESERVED', NULL, ?, NULL)""",
                (attempt_id, run_id, stage, request_id, provider, model, scope,
                 logical_attempt, candidate_index, now),
            )

    def complete_dispatch_attempt(
        self, attempt_id: str, *, status: str, error_code: Optional[str] = None, now: float,
    ) -> None:
        if status not in _ATTEMPT_STATUSES:
            raise ValueError(f"Invalid attempt status: {status!r}")
        with self._connection(write=True) as db:
            if db and self._has_table(db, "dispatch_attempts"):
                db.execute(
                    "UPDATE dispatch_attempts SET status=?, error_code=?, completed_at=? WHERE attempt_id=?",
                    (status, error_code[:64] if error_code else None, now, attempt_id),
                )

    def list_dispatch_attempts(
        self, *, run_id: Optional[str] = None, stage: Optional[str] = None,
        request_id: Optional[str] = None,
    ) -> list[dict[str, Any]]:
        with self._connection() as db:
            if not (db and self._has_table(db, "dispatch_attempts")):
                return []
            clauses, params = [], []
            if run_id is not None:
                clauses.append("run_id=?")
                params.append(run_id)
            if stage is not None:
                clauses.append("stage=?")
                params.append(stage)
            if request_id is not None:
                clauses.append("request_id=?")
                params.append(request_id)
            where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
            return [dict(r) for r in db.execute(
                f"SELECT * FROM dispatch_attempts {where} ORDER BY reserved_at, attempt_id", params
            )]


def migrate_quota_state(source_path: Path | str, target_path: Path | str, *, now: Optional[float] = None) -> int:
    """Explicitly copy active cooldown records from a legacy quota DB into the canonical ledger
    using a genuinely read-only connection so the historical source DB is never mutated."""
    src_path = Path(source_path).resolve()
    if not src_path.is_file():
        return 0
    now = time.time() if now is None else now
    uri = "file:" + quote(src_path.as_posix(), safe="/:") + "?mode=ro"
    rows = []
    try:
        with closing(sqlite3.connect(uri, uri=True, timeout=_BUSY_TIMEOUT_MS / 1000.0)) as db:
            db.row_factory = sqlite3.Row
            db.execute("PRAGMA query_only = ON")
            has_quota = db.execute(
                "SELECT 1 FROM sqlite_schema WHERE type='table' AND name='quota'"
            ).fetchone()
            if has_quota is not None:
                rows = [dict(r) for r in db.execute(
                    "SELECT provider, model, project_alias, blocked_until, reason FROM quota WHERE blocked_until > ?",
                    (now,),
                )]
    except (OSError, sqlite3.Error):
        raise QuotaStateError(f"Cannot read legacy quota state at {src_path}") from None
    target = QuotaStateStore(target_path, clock=lambda: now)
    copied = 0
    for row in rows:
        target.block(row["provider"], row["model"], row["project_alias"],
                     row["blocked_until"], row["reason"], now)
        copied += 1
    return copied
