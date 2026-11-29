"""Deterministic acceptance and integration tests for PFS-01B2 resilience, quota, and attempts."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest

from fixtures import Error, groq_settings, settings
from tools.llm_infra.groq_transport import GroqHTTPError


class _Clock:
    def __init__(self, now: float = 1000.0):
        self.now = now

    def __call__(self) -> float:
        return self.now
from tools.llm_infra.pipeline_clients import ProviderFailure, build_adapter
from tools.llm_infra.quota_state import SCHEMA_VERSION, QuotaStateError, QuotaStateStore, migrate_quota_state
from tools.llm_infra.resilience import (
    CircuitBreaker, ProactiveRateLimiter, RateLimitSpec, ResilienceBudget,
    ResilienceBudgetExhausted, ResilienceLimits, resilience_budget_scope,
)
from tools.llm_infra.routing_policy import RoutingPolicy, Tier
from tools.llm_infra.unified_router import UnifiedLLMClient
from tools.ops_dashboard.quota_reader import read_resilience_state
from tools.story_pipeline.llm import CallLog, GeminiLLMClient, run_json_stage
from tools.story_pipeline.run_pipeline import _provider_attempts


class ResilienceTests(unittest.TestCase):
    def test_circuit_breaker_lifecycle_restart_and_non_transient_exclusions(self):
        clock = _Clock(1000.0)
        with TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "quota.sqlite3"
            store = QuotaStateStore(db_path, clock=clock)
            cb = CircuitBreaker(store, failure_threshold=3, cooldown_seconds=30.0,
                                probe_lease_seconds=20.0, clock=clock)

            # Non-transient errors MUST NOT open circuit.
            for code in ("RATE_LIMIT", "QUOTA_EXHAUSTED", "AUTH_FAILURE", "FORBIDDEN",
                         "REQUEST_TOO_LARGE", "REQUEST_FAILURE", "MALFORMED_RESPONSE"):
                self.assertIsNone(cb.record_failure("gemini", "gemini-3.8-flash", code))
            self.assertEqual(cb.inspect("gemini", "gemini-3.8-flash").state, "CLOSED")

            # 3 consecutive transient failures open the circuit.
            cb.record_failure("gemini", "gemini-3.8-flash", "SERVER_FAILURE")
            cb.record_failure("gemini", "gemini-3.8-flash", "TIMEOUT")
            self.assertEqual(cb.inspect("gemini", "gemini-3.8-flash").state, "CLOSED")
            opened = cb.record_failure("gemini", "gemini-3.8-flash", "NETWORK_FAILURE")
            self.assertEqual(opened["state"], "OPEN")
            self.assertEqual(opened["cooldown_until"], 1030.0)

            # OPEN blocks dispatch across restart until cooldown expires.
            restarted = CircuitBreaker(QuotaStateStore(db_path, clock=clock),
                                       failure_threshold=3, cooldown_seconds=30.0,
                                       probe_lease_seconds=20.0, clock=clock)
            blocked = restarted.acquire("gemini", "gemini-3.8-flash")
            self.assertFalse(blocked.allowed)
            self.assertEqual((blocked.state, blocked.cooldown_until), ("OPEN", 1030.0))

            # Ops Dashboard reads v2 circuit state cleanly without WAL sidecars.
            blocks, _neurons, circuits = read_resilience_state(db_path, datetime.fromtimestamp(1010.0, timezone.utc))
            self.assertEqual(blocks, [])
            self.assertEqual(len(circuits), 1)
            self.assertEqual((circuits[0]["provider"], circuits[0]["state"]), ("gemini", "OPEN"))

            # Cooldown expires -> exactly ONE HALF_OPEN probe lease granted; concurrent caller blocked!
            clock.now = 1031.0
            probe1 = restarted.acquire("gemini", "gemini-3.8-flash")
            probe2 = restarted.acquire("gemini", "gemini-3.8-flash")
            self.assertTrue(probe1.allowed)
            self.assertEqual(probe1.state, "HALF_OPEN")
            self.assertTrue(probe1.is_probe)
            self.assertFalse(probe2.allowed)
            self.assertEqual(probe2.state, "HALF_OPEN")

            # Failed probe immediately reopens circuit.
            reopened = restarted.record_failure("gemini", "gemini-3.8-flash", "SERVER_FAILURE")
            self.assertEqual(reopened["state"], "OPEN")
            self.assertEqual(reopened["cooldown_until"], 1061.0)

            # After second cooldown, successful probe closes circuit.
            clock.now = 1062.0
            probe3 = restarted.acquire("gemini", "gemini-3.8-flash")
            self.assertTrue(probe3.allowed)
            restarted.record_success("gemini", "gemini-3.8-flash")
            self.assertEqual(restarted.inspect("gemini", "gemini-3.8-flash").state, "CLOSED")

    def test_shared_resilience_budget_prevents_cascading_retries_and_survives_restart(self):
        clock = _Clock(2000.0)
        with TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "quota.sqlite3"
            store = QuotaStateStore(db_path, clock=clock)
            limits = ResilienceLimits(max_logical_requests=4, max_repair_attempts=2,
                                      max_candidate_attempts=4, max_physical_dispatches=3)
            budget = ResilienceBudget(limits, store=store, budget_key="run1:plan", clock=clock)

            # Lower layer cannot reset upper budget; physical dispatches shared across retries & fallback.
            dispatches = 0

            def failing_generate(**kwargs):
                nonlocal dispatches
                dispatches += 1
                raise GroqHTTPError(kind="SERVER_FAILURE", status=503)

            adapter = build_adapter("groq", groq_settings(""), store,
                                    client_factory=lambda key: SimpleNamespace(generate=failing_generate),
                                    clock=clock)
            adapter.router._sleep = lambda _s: None
            tier = Tier(("groq:*",), cross_provider_fallback=False, max_output_tokens=1024)
            client = UnifiedLLMClient(RoutingPolicy({"default": "t"}, {"t": tier}, "a" * 64), {"groq": adapter})

            with resilience_budget_scope(budget):
                with self.assertRaises(ProviderFailure) as raised:
                    client.complete(system="s", user="u", request_id="plan::attempt1")
            self.assertEqual(raised.exception.code, "RESILIENCE_BUDGET_EXHAUSTED")
            # Bounded strictly by physical_dispatches=3 (not 3 retries x 2 models = 6!).
            self.assertEqual(dispatches, 3)

            # Restart with same budget_key MUST NOT silently replenish exhausted budget!
            reloaded = ResilienceBudget(limits, store=QuotaStateStore(db_path, clock=clock),
                                        budget_key="run1:plan", clock=clock)
            self.assertEqual(reloaded.exhausted_reason, "physical_dispatch_budget_exhausted")
            with self.assertRaises(ResilienceBudgetExhausted):
                reloaded.check_available()

            # A distinct new stage uses its own budget_key cleanly.
            new_stage = ResilienceBudget(limits, store=store, budget_key="run1:script", clock=clock)
            new_stage.check_available()
            self.assertEqual(new_stage.physical_dispatches, 0)

    def test_proactive_rate_limiter_atomic_concurrency_and_reconciliation(self):
        clock = _Clock(3000.0)
        with TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "quota.sqlite3"
            store = QuotaStateStore(db_path, clock=clock)
            limiter = ProactiveRateLimiter(store, clock=clock)
            spec = RateLimitSpec(rpm=3, tpm=1000, rpd=10, provenance="owner_configured")

            # 6 concurrent callers requesting 400 tokens each under TPM=1000 -> at most 2 admitted!
            def try_one(_i):
                return limiter.try_admit("groq", "openai/gpt-oss-20b", "org1",
                                         estimated_tokens=400, spec=spec)

            with ThreadPoolExecutor(max_workers=6) as pool:
                decisions = list(pool.map(try_one, range(6)))
            admitted = [d for d in decisions if d.admitted]
            rejected = [d for d in decisions if not d.admitted]
            self.assertEqual(len(admitted), 2)
            self.assertEqual(len(rejected), 4)
            self.assertTrue(all(d.reason == "LOCAL_TPM_LIMIT" and d.resume_after == 3060.0 for d in rejected))

            # Reconciling actual tokens frees headroom within the same minute window.
            limiter.reconcile(admitted[0].reservation_id, 100)
            limiter.reconcile(admitted[1].reservation_id, 100)
            third = limiter.try_admit("groq", "openai/gpt-oss-20b", "org1", estimated_tokens=400, spec=spec)
            self.assertTrue(third.admitted)
            # 4th request hits RPM=3 even though TPM still has headroom.
            fourth = limiter.try_admit("groq", "openai/gpt-oss-20b", "org1", estimated_tokens=10, spec=spec)
            self.assertFalse(fourth.admitted)
            self.assertEqual(fourth.reason, "LOCAL_RPM_LIMIT")

    def test_legacy_v1_migration_preserves_cooldowns_and_rejects_corrupt_db(self):
        clock = _Clock(4000.0)
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            v1_path = root / "legacy_v1.sqlite3"
            # Construct a real v1 quota DB manually.
            with closing(sqlite3.connect(v1_path)) as db, db:
                db.execute("""CREATE TABLE quota (
                    provider TEXT, model TEXT, project_alias TEXT, blocked_until REAL,
                    reason TEXT, unknown_streak INTEGER, recorded_at REAL, updated_at REAL,
                    PRIMARY KEY(provider, model, project_alias))""")
                db.execute("INSERT INTO quota VALUES ('gemini','gemini-3.8-flash','p1',5000.0,'RPD',0,3900.0,3900.0)")
                db.execute("PRAGMA user_version = 1")

            # Opening v1 with QuotaStateStore migrates safely to v2 while preserving cooldowns.
            migrated = QuotaStateStore(v1_path, clock=clock)
            self.assertEqual(migrated.blocked_until("gemini", "gemini-3.8-flash", "p1", 4000.0), 5000.0)
            with closing(sqlite3.connect(v1_path)) as db:
                self.assertEqual(db.execute("PRAGMA user_version").fetchone()[0], SCHEMA_VERSION)

            # Explicit migration helper copies active cooldowns to canonical DB without modifying source.
            canonical = root / "canonical.sqlite3"
            copied = migrate_quota_state(v1_path, canonical, now=4000.0)
            self.assertEqual(copied, 1)
            self.assertEqual(QuotaStateStore(canonical, clock=clock).blocked_until("gemini", "gemini-3.8-flash", "p1", 4000.0),
                             5000.0)

            # Corrupt DB fails closed with QuotaStateError (never silently reset!).
            corrupt = root / "corrupt.sqlite3"
            corrupt.write_bytes(b"not a sqlite database")
            with self.assertRaises(QuotaStateError):
                QuotaStateStore(corrupt, clock=clock)

    def test_complete_physical_attempt_accounting_on_all_fail_crash_and_validation_repair(self):
        clock = _Clock(5000.0)
        with TemporaryDirectory() as tmp:
            store = QuotaStateStore(Path(tmp) / "quota.sqlite3", clock=clock)
            # 1. All 5 attempts fail (3 on model A + 2 on model B) -> durably audited in dispatch_attempts & CallLog.
            attempts_seen = []

            def always_503(**kwargs):
                attempts_seen.append(kwargs["model"])
                raise GroqHTTPError(kind="SERVER_FAILURE", status=503)

            adapter = build_adapter("groq", groq_settings(""), store,
                                    client_factory=lambda key: SimpleNamespace(generate=always_503),
                                    clock=clock)
            adapter.router._retries = 1  # 2 physical attempts per model
            adapter.router._sleep = lambda _s: None
            tier = Tier(("groq:*",), cross_provider_fallback=False, max_output_tokens=1024)
            client = UnifiedLLMClient(RoutingPolicy({"default": "t"}, {"t": tier}, "b" * 64),
                                      {"groq": adapter}).for_run("run-allfail")
            log = CallLog(include_provider=True)
            with self.assertRaises(RuntimeError):
                run_json_stage(client, stage="plan", system="s", user="u",
                               schema={"type": "object", "required": ["ok"]}, max_repairs=0, log=log)
            recorded = store.list_dispatch_attempts(run_id="run-allfail")
            self.assertEqual(len(recorded), len(attempts_seen))
            self.assertTrue(all(r["status"] == "FAILED" for r in recorded))
            # Failed CallLog entry preserved without fabricating token usage!
            self.assertEqual(len(log.failed_entries), 1)
            self.assertEqual(log.failed_entries[0]["outcome"], "FAILED")
            self.assertIsNone(log.failed_entries[0]["usage"])

            # 2. Process crash mid-dispatch leaves RESERVED attempt auditable (uncertain outcome).
            def crash_mid(**kwargs):
                raise KeyboardInterrupt("simulated SIGKILL mid-HTTP")

            adapter2 = build_adapter("groq", groq_settings(""), store,
                                     client_factory=lambda key: SimpleNamespace(generate=crash_mid),
                                     clock=clock)
            client2 = UnifiedLLMClient(RoutingPolicy({"default": "t"}, {"t": tier}, "c" * 64),
                                       {"groq": adapter2}).for_run("run-crash")
            with self.assertRaises(KeyboardInterrupt):
                client2.complete(system="s", user="u", request_id="script::attempt1")
            crashed = store.list_dispatch_attempts(run_id="run-crash")
            self.assertEqual(len(crashed), 1)
            self.assertEqual(crashed[0]["status"], "RESERVED")

            # 3. Local semantic validation failure consumes repair budget, NOT circuit breaker!
            responses = ['{"wrong": 1}', '{"ok": true}']
            fake_client = SimpleNamespace(
                name="fake",
                complete=lambda **kw: {"raw_content": responses.pop(0), "provider": "gemini",
                                       "model_requested": "gemini-3.8-flash", "transport_attempts": [{}]},
            )
            cb = CircuitBreaker(store, clock=clock)
            budget = ResilienceBudget(ResilienceLimits(max_repair_attempts=2), clock=clock)
            repair_log = CallLog(include_provider=True)
            with resilience_budget_scope(budget):
                out = run_json_stage(fake_client, stage="brief", system="s", user="u",
                                     schema={"type": "object", "required": ["ok"]}, max_repairs=2, log=repair_log)
            self.assertEqual(out, {"ok": True})
            self.assertEqual((budget.logical_requests, budget.repair_attempts), (2, 1))
            self.assertEqual(cb.inspect("gemini", "gemini-3.8-flash").state, "CLOSED")
            self.assertEqual(sum(_provider_attempts(e) for e in repair_log.entries), 2)

    def test_unlocked_gemini_client_uses_circuit_breaker_while_locked_stays_isolated(self):
        clock = _Clock(6000.0)
        with TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "quota.sqlite3"
            calls = []

            def fail_503(key):
                def generate(**kw):
                    calls.append(kw["model"])
                    raise Error(503)
                return SimpleNamespace(generate=generate)

            unlocked = GeminiLLMClient(
                "gemini-3.8-flash", environ=settings("p"), quota_state_path=db_path,
                max_transport_retries=0, client_factory=fail_503, clock=clock, sleep=lambda _s: None,
                enable_resilience=True,
            )
            for _ in range(3):
                with self.assertRaises(RuntimeError):
                    unlocked.complete(system="s", user="u", request_id="brief::attempt1")
            self.assertEqual(len(calls), 3)
            # 4th call blocked immediately by OPEN circuit -> 0 physical dispatch!
            with self.assertRaisesRegex(RuntimeError, "CIRCUIT_OPEN"):
                unlocked.complete(system="s", user="u", request_id="brief::attempt1")
            self.assertEqual(len(calls), 3)

            # Locked path (enable_resilience=False) remains isolated and unchanged.
            locked = GeminiLLMClient(
                "gemini-3.8-flash", environ=settings("p"), quota_state_path=db_path,
                max_transport_retries=0, client_factory=fail_503, clock=clock, sleep=lambda _s: None,
                enable_resilience=False,
            )
            with self.assertRaises(RuntimeError):
                locked.complete(system="s", user="u", request_id="brief::attempt1")
            self.assertEqual(len(calls), 4)


if __name__ == "__main__":
    unittest.main()
