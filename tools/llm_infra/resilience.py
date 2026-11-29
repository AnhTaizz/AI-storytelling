"""Shared resilience budget, persistent circuit breaker, and proactive rate limiter (PFS-01B2)."""
from __future__ import annotations

from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from datetime import datetime, timezone
import math
import time
from typing import Any, Callable, Optional
from uuid import uuid4

from tools.llm_infra import groq_free_models_v1 as groq
from tools.llm_infra.quota_state import QuotaStateStore


# Only transient provider/network failures count toward opening a circuit breaker.
# Auth, quota/429, oversized requests, malformed responses, and local validation errors never open a circuit.
TRANSIENT_CIRCUIT_ERRORS = frozenset({
    "SERVER_FAILURE", "TRANSPORT_FAILURE", "TIMEOUT", "NETWORK_FAILURE",
})

# Conservative defaults grounded in existing repository safeguards.
DEFAULT_MAX_LOGICAL_REQUESTS = 12
DEFAULT_MAX_REPAIR_ATTEMPTS = 2
DEFAULT_MAX_CANDIDATE_ATTEMPTS = 12
DEFAULT_MAX_PHYSICAL_DISPATCHES = 12
DEFAULT_MAX_WAIT_SECONDS = 60.0
DEFAULT_MAX_ELAPSED_SECONDS = 300.0

DEFAULT_CIRCUIT_FAILURE_THRESHOLD = 3
DEFAULT_CIRCUIT_COOLDOWN_SECONDS = 30.0
DEFAULT_CIRCUIT_PROBE_LEASE_SECONDS = 60.0

_ACTIVE_BUDGET: ContextVar[Optional["ResilienceBudget"]] = ContextVar("llm_active_resilience_budget", default=None)
_DISPATCH_CONTEXT: ContextVar[Optional[dict[str, Any]]] = ContextVar("llm_dispatch_context", default=None)


class ResilienceBudgetExhausted(RuntimeError):
    """Raised when a shared resilience budget reaches one of its configured limits."""

    def __init__(self, reason: str, snapshot: dict[str, Any]):
        self.code = "RESILIENCE_BUDGET_EXHAUSTED"
        self.reason = reason
        self.snapshot = snapshot
        super().__init__(f"{self.code} ({reason})")


@dataclass(frozen=True)
class ResilienceLimits:
    max_logical_requests: int = DEFAULT_MAX_LOGICAL_REQUESTS
    max_repair_attempts: int = DEFAULT_MAX_REPAIR_ATTEMPTS
    max_candidate_attempts: int = DEFAULT_MAX_CANDIDATE_ATTEMPTS
    max_physical_dispatches: int = DEFAULT_MAX_PHYSICAL_DISPATCHES
    max_wait_seconds: float = DEFAULT_MAX_WAIT_SECONDS
    max_elapsed_seconds: float = DEFAULT_MAX_ELAPSED_SECONDS

    def __post_init__(self):
        for name in ("max_logical_requests", "max_candidate_attempts", "max_physical_dispatches"):
            val = getattr(self, name)
            if type(val) is not int or val < 1:
                raise ValueError(f"{name} must be an integer >= 1")
        if type(self.max_repair_attempts) is not int or self.max_repair_attempts < 0:
            raise ValueError("max_repair_attempts must be an integer >= 0")
        for name in ("max_wait_seconds", "max_elapsed_seconds"):
            val = getattr(self, name)
            if not isinstance(val, (int, float)) or isinstance(val, bool) or not math.isfinite(val) or val < 0:
                raise ValueError(f"{name} must be a finite number >= 0")


class ResilienceBudget:
    """Shared, bounded, optionally SQLite-persisted retry/dispatch budget across layers."""

    def __init__(
        self,
        limits: ResilienceLimits = ResilienceLimits(),
        *,
        store: Optional[QuotaStateStore] = None,
        budget_key: Optional[str] = None,
        clock: Callable[[], float] = time.time,
    ) -> None:
        self.limits = limits
        self.store = store
        self.budget_key = budget_key
        self.clock = clock
        self.logical_requests = 0
        self.repair_attempts = 0
        self.candidate_attempts = 0
        self.physical_dispatches = 0
        self.wait_seconds = 0.0
        self.invocation_started_at = clock()
        self.started_at = self.invocation_started_at
        self.exhausted_reason: Optional[str] = None
        if store is not None and budget_key is not None:
            saved = store.load_budget(budget_key)
            if saved is not None:
                self._sync_from_row(saved)

    def _sync_from_row(self, row: dict[str, Any]) -> None:
        self.logical_requests = int(row["logical_requests"])
        self.repair_attempts = int(row["repair_attempts"])
        self.candidate_attempts = int(row["candidate_attempts"])
        self.physical_dispatches = int(row["physical_attempts"])
        self.wait_seconds = float(row["wait_seconds"])
        self.started_at = float(row["started_at"])
        self.exhausted_reason = row["exhausted_reason"]

    def elapsed_seconds(self) -> float:
        """Elapsed wall-clock time of the current active invocation (never penalizing a legitimate quota pause)."""
        return max(0.0, self.clock() - self.invocation_started_at)

    def snapshot(self) -> dict[str, Any]:
        elapsed = round(self.elapsed_seconds(), 3)
        return {
            "budget_key": self.budget_key,
            "logical_requests": self.logical_requests,
            "repair_attempts": self.repair_attempts,
            "candidate_attempts": self.candidate_attempts,
            "physical_dispatches": self.physical_dispatches,
            "wait_seconds": round(self.wait_seconds, 3),
            "elapsed_seconds": elapsed,
            "exhausted_reason": self.exhausted_reason,
            "remaining": {
                "logical_requests": max(0, self.limits.max_logical_requests - self.logical_requests),
                "repair_attempts": max(0, self.limits.max_repair_attempts - self.repair_attempts),
                "candidate_attempts": max(0, self.limits.max_candidate_attempts - self.candidate_attempts),
                "physical_dispatches": max(0, self.limits.max_physical_dispatches - self.physical_dispatches),
                "wait_seconds": round(max(0.0, self.limits.max_wait_seconds - self.wait_seconds), 3),
                "elapsed_seconds": round(max(0.0, self.limits.max_elapsed_seconds - elapsed), 3),
            },
        }

    def check_available(self) -> None:
        if self.store is not None and self.budget_key is not None:
            saved = self.store.load_budget(self.budget_key)
            if saved is not None:
                self._sync_from_row(saved)
        if self.exhausted_reason is not None:
            raise ResilienceBudgetExhausted(self.exhausted_reason, self.snapshot())
        if self.elapsed_seconds() > self.limits.max_elapsed_seconds:
            self.exhausted_reason = "elapsed_time_exhausted"
            raise ResilienceBudgetExhausted(self.exhausted_reason, self.snapshot())

    def _consume(self, column: str, attr: str, delta: float, limit: float, reason: str) -> None:
        self.check_available()
        if self.store is not None and self.budget_key is not None:
            ok, row = self.store.consume_budget_atomic(
                self.budget_key, column=column, delta=delta, limit=limit,
                exhausted_reason=reason, now=self.clock(),
            )
            self._sync_from_row(row)
            if not ok:
                raise ResilienceBudgetExhausted(self.exhausted_reason or reason, self.snapshot())
            return
        current = getattr(self, attr)
        if current + delta > limit:
            self.exhausted_reason = reason
            raise ResilienceBudgetExhausted(reason, self.snapshot())
        setattr(self, attr, current + delta)

    def consume_logical_request(self) -> None:
        self._consume("logical_requests", "logical_requests", 1,
                      self.limits.max_logical_requests, "logical_request_budget_exhausted")

    def consume_repair(self) -> None:
        self._consume("repair_attempts", "repair_attempts", 1,
                      self.limits.max_repair_attempts, "repair_budget_exhausted")

    def consume_candidate(self) -> None:
        self._consume("candidate_attempts", "candidate_attempts", 1,
                      self.limits.max_candidate_attempts, "candidate_budget_exhausted")

    def consume_physical_dispatch(self) -> None:
        self._consume("physical_attempts", "physical_dispatches", 1,
                      self.limits.max_physical_dispatches, "physical_dispatch_budget_exhausted")

    def consume_wait(self, seconds: float) -> None:
        wait = max(0.0, float(seconds))
        self._consume("wait_seconds", "wait_seconds", wait,
                      self.limits.max_wait_seconds, "wait_budget_exhausted")


def budgeted_sleep(sleep_fn: Callable[[float], None], seconds: float) -> None:
    """Charge cumulative wait time to the active ResilienceBudget before sleeping."""
    wait = max(0.0, float(seconds))
    budget = active_resilience_budget()
    if budget is not None and wait > 0:
        budget.consume_wait(wait)
    if wait > 0:
        sleep_fn(wait)


def active_resilience_budget() -> Optional[ResilienceBudget]:
    return _ACTIVE_BUDGET.get()


@contextmanager
def resilience_budget_scope(budget: Optional[ResilienceBudget]):
    """Bind a ResilienceBudget to the current context without letting lower layers reset an upper budget."""
    existing = _ACTIVE_BUDGET.get()
    if existing is not None or budget is None:
        yield existing
        return
    token = _ACTIVE_BUDGET.set(budget)
    try:
        yield budget
    finally:
        _ACTIVE_BUDGET.reset(token)


def active_dispatch_context() -> Optional[dict[str, Any]]:
    return _DISPATCH_CONTEXT.get()


@contextmanager
def dispatch_context_scope(**fields: Any):
    previous = _DISPATCH_CONTEXT.get()
    merged = {**(previous or {}), **fields}
    token = _DISPATCH_CONTEXT.set(merged)
    try:
        yield merged
    finally:
        _DISPATCH_CONTEXT.reset(token)


@dataclass(frozen=True)
class CircuitDecision:
    allowed: bool
    state: str
    cooldown_until: Optional[float] = None
    is_probe: bool = False
    probe_id: Optional[str] = None


class CircuitBreaker:
    """Persistent CLOSED / OPEN / HALF_OPEN circuit breaker scoped to (provider, model, scope)."""

    def __init__(
        self,
        store: QuotaStateStore,
        *,
        failure_threshold: int = DEFAULT_CIRCUIT_FAILURE_THRESHOLD,
        cooldown_seconds: float = DEFAULT_CIRCUIT_COOLDOWN_SECONDS,
        probe_lease_seconds: float = DEFAULT_CIRCUIT_PROBE_LEASE_SECONDS,
        clock: Callable[[], float] = time.time,
    ) -> None:
        if type(failure_threshold) is not int or failure_threshold < 1:
            raise ValueError("failure_threshold must be an integer >= 1")
        if cooldown_seconds < 0 or probe_lease_seconds <= 0:
            raise ValueError("cooldown_seconds must be >= 0 and probe_lease_seconds > 0")
        self.store = store
        self.failure_threshold = failure_threshold
        self.cooldown_seconds = cooldown_seconds
        self.probe_lease_seconds = probe_lease_seconds
        self.clock = clock

    def inspect(self, provider: str, model: str, scope: str = "default") -> CircuitDecision:
        now = self.clock()
        row = self.store.get_circuit(provider, model, scope)
        if row is None or row["state"] == "CLOSED":
            return CircuitDecision(True, "CLOSED")
        if row["state"] == "OPEN":
            cooldown = row["cooldown_until"]
            if cooldown is not None and now < cooldown:
                return CircuitDecision(False, "OPEN", cooldown_until=cooldown)
            return CircuitDecision(True, "HALF_OPEN")
        probe_exp = row["probe_expires_at"]
        if probe_exp is not None and now < probe_exp:
            return CircuitDecision(False, "HALF_OPEN", cooldown_until=probe_exp)
        return CircuitDecision(True, "HALF_OPEN")

    def acquire(self, provider: str, model: str, scope: str = "default") -> CircuitDecision:
        probe_id = f"probe-{uuid4().hex[:12]}"
        allowed, state, cooldown, is_probe = self.store.try_acquire_circuit_dispatch(
            provider, model, scope, self.clock(),
            probe_id=probe_id, probe_lease_seconds=self.probe_lease_seconds,
        )
        return CircuitDecision(allowed, state, cooldown_until=cooldown, is_probe=is_probe,
                               probe_id=probe_id if is_probe else None)

    def record_success(self, provider: str, model: str, scope: str = "default",
                       *, probe_id: Optional[str] = None) -> bool:
        return self.store.record_circuit_success(provider, model, scope, self.clock(), probe_id=probe_id)

    def release_probe(self, provider: str, model: str, probe_id: Optional[str], scope: str = "default") -> None:
        if probe_id:
            self.store.release_circuit_probe(provider, model, scope, probe_id, self.clock())

    def record_failure(self, provider: str, model: str, error_code: str, scope: str = "default",
                       *, probe_id: Optional[str] = None) -> Optional[dict[str, Any]]:
        if error_code not in TRANSIENT_CIRCUIT_ERRORS:
            return None
        return self.store.record_circuit_failure(
            provider, model, scope, error_code, self.clock(),
            failure_threshold=self.failure_threshold,
            cooldown_seconds=self.cooldown_seconds,
            probe_id=probe_id,
        )


@dataclass(frozen=True)
class RateLimitSpec:
    rpm: Optional[int] = None
    tpm: Optional[int] = None
    rpd: Optional[int] = None
    provenance: str = "unknown"

    def is_configured(self) -> bool:
        return any(v is not None for v in (self.rpm, self.tpm, self.rpd))


@dataclass(frozen=True)
class RateLimitDecision:
    admitted: bool
    reason: Optional[str] = None
    resume_after: Optional[float] = None
    reservation_id: Optional[str] = None
    estimated_tokens: int = 0
    is_estimated: bool = True


def verified_rate_limit_spec(provider: str, model: str) -> RateLimitSpec:
    """Return only repository-verified rate limits; never fabricate unknown account quotas."""
    if provider == "groq" and model in groq.FREE_TIER_TEXT_MODELS:
        return RateLimitSpec(tpm=groq.FREE_PLAN_TPM, provenance="verified_free_plan_tpm")
    return RateLimitSpec(provenance="unknown")


class ProactiveRateLimiter:
    """Atomic local preflight admission control backed by QuotaStateStore."""

    def __init__(
        self,
        store: QuotaStateStore,
        *,
        clock: Callable[[], float] = time.time,
        configured_limits: Optional[dict[tuple[str, str], RateLimitSpec]] = None,
    ) -> None:
        self.store = store
        self.clock = clock
        self.configured_limits = dict(configured_limits or {})

    def spec_for(self, provider: str, model: str) -> RateLimitSpec:
        if (provider, model) in self.configured_limits:
            return self.configured_limits[(provider, model)]
        return verified_rate_limit_spec(provider, model)

    def try_admit(
        self, provider: str, model: str, scope: str, *,
        estimated_tokens: int, spec: Optional[RateLimitSpec] = None,
    ) -> RateLimitDecision:
        now = self.clock()
        blocked = self.store.blocked_until(provider, model, scope, now)
        if blocked is not None:
            return RateLimitDecision(False, reason="QUOTA_EXHAUSTED", resume_after=blocked,
                                     estimated_tokens=estimated_tokens, is_estimated=True)
        effective = spec if spec is not None else self.spec_for(provider, model)
        if not effective.is_configured():
            return RateLimitDecision(True, estimated_tokens=estimated_tokens, is_estimated=True)
        minute_bucket = int(now // 60)
        minute_expires = float((minute_bucket + 1) * 60)
        utc_now = datetime.fromtimestamp(now, timezone.utc)
        day_key = utc_now.strftime("%Y-%m-%d")
        next_midnight = datetime(utc_now.year, utc_now.month, utc_now.day, tzinfo=timezone.utc).timestamp() + 86400.0
        windows = []
        if effective.rpm is not None:
            windows.append(("rpm", str(minute_bucket), minute_expires, effective.rpm, None))
        if effective.tpm is not None:
            windows.append(("tpm", str(minute_bucket), minute_expires, None, effective.tpm))
        if effective.rpd is not None:
            windows.append(("rpd", day_key, next_midnight, effective.rpd, None))
        reservation_id = f"res-{uuid4().hex[:12]}"
        admitted, reason, retry_after = self.store.try_reserve_rate(
            reservation_id=reservation_id, provider=provider, model=model, scope=scope,
            windows=windows, tokens_reserved=max(0, int(estimated_tokens)), now=now,
        )
        if not admitted:
            return RateLimitDecision(False, reason=reason, resume_after=retry_after,
                                     estimated_tokens=estimated_tokens, is_estimated=True)
        return RateLimitDecision(True, reservation_id=reservation_id,
                                 estimated_tokens=estimated_tokens, is_estimated=True)

    def release(self, reservation_id: Optional[str]) -> None:
        if reservation_id:
            self.store.release_rate_reservation(reservation_id)

    def reconcile(self, reservation_id: Optional[str], actual_tokens: Optional[int]) -> None:
        if reservation_id and type(actual_tokens) is int and actual_tokens >= 0:
            self.store.reconcile_rate_reservation(reservation_id, actual_tokens)
