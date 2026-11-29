"""Deterministic acceptance and integration tests for PFS-01B2 resilience, quota, and attempts."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from datetime import datetime, timezone
import hashlib
import json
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
from tools.llm_infra.unified_router import ObservedGeminiClient, UnifiedLLMClient
from tools.ops_dashboard.quota_reader import read_resilience_state
from tools.story_pipeline.llm import CallLog, GeminiLLMClient, run_json_stage
from tools.story_pipeline.profile import load_profile
from tools.story_pipeline.run_pipeline import DEFAULT_MANIFEST, DEFAULT_PROFILE_PATH, _provider_attempts, load_scope, run as run_pipeline_run
from tools.story_pipeline.run_story import episode_dir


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
                                    clock=clock,
                                    circuit_breaker=CircuitBreaker(store, failure_threshold=10, clock=clock),
                                    rate_limits={("groq", m): RateLimitSpec(tpm=50000, provenance="owner_configured")
                                                 for m in ("openai/gpt-oss-120b", "openai/gpt-oss-20b",
                                                           "llama-3.3-70b-versatile", "llama-3.1-8b-instant")})
            adapter.router._retries = 1  # 2 physical attempts per model
            adapter.router._sleep = lambda _s: None
            tier = Tier(("groq:openai/gpt-oss-120b", "groq:openai/gpt-oss-20b"),
                        same_provider_fallback=True, cross_provider_fallback=False, max_output_tokens=1024)
            client = UnifiedLLMClient(RoutingPolicy({"default": "t"}, {"t": tier}, "b" * 64),
                                      {"groq": adapter}).for_run("run-allfail")
            log = CallLog(include_provider=True)
            with self.assertRaises(RuntimeError):
                run_json_stage(client, stage="plan", system="s", user="u",
                               schema={"type": "object", "required": ["ok"]}, max_repairs=0, log=log)
            recorded = store.list_dispatch_attempts(run_id="run-allfail")
            self.assertEqual(attempts_seen, [
                "openai/gpt-oss-120b", "openai/gpt-oss-120b",
                "openai/gpt-oss-20b", "openai/gpt-oss-20b",
            ])
            self.assertEqual(len(recorded), 4)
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

    def test_f1_production_stage_budget_shared_persists_wait_pause_and_reset(self):
        clock = _Clock(7000.0)
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            db_path = root / "quota.sqlite3"
            dispatches = 0

            def bad_json_client(_key):
                def generate(**_kw):
                    nonlocal dispatches
                    dispatches += 1
                    return SimpleNamespace(text='{"wrong": 1}', usage_metadata=None,
                                           candidates=[SimpleNamespace(finish_reason="STOP")])
                return SimpleNamespace(generate=generate)

            limits = ResilienceLimits(max_logical_requests=6, max_repair_attempts=5,
                                      max_candidate_attempts=6, max_physical_dispatches=3,
                                      max_wait_seconds=4.0, max_elapsed_seconds=60.0)
            client = ObservedGeminiClient(
                GeminiLLMClient(
                    "gemini-3.8-flash", environ=settings("p"), quota_state_path=db_path,
                    max_transport_retries=0, client_factory=bad_json_client, clock=clock,
                    sleep=lambda _s: None, enable_resilience=True, resilience_limits=limits,
                ),
                telemetry=None,
            ).for_run("run-f1")

            # 1. Production entry run_json_stage (no manual resilience_budget_scope) shares
            #    one persistent SQLite budget across initial request + repairs (capped at 3).
            with self.assertRaises(ResilienceBudgetExhausted) as raised:
                run_json_stage(client, stage="brief", system="s", user="u",
                               schema={"type": "object", "required": ["ok"]},
                               max_repairs=4, request_suffix="ch1")
            self.assertEqual(raised.exception.reason, "physical_dispatch_budget_exhausted")
            self.assertEqual(dispatches, 3)

            # 2. Restarting the same (run_id, stage, request_suffix) MUST NOT reset budget.
            with self.assertRaises(ResilienceBudgetExhausted):
                run_json_stage(client, stage="brief", system="s", user="u",
                               schema={"type": "object", "required": ["ok"]},
                               max_repairs=2, request_suffix="ch1")
            self.assertEqual(dispatches, 3)

            # 3. Different chapter/request_suffix gets its own distinct budget key.
            ok_client = ObservedGeminiClient(
                GeminiLLMClient(
                    "gemini-3.8-flash", environ=settings("p"), quota_state_path=db_path,
                    max_transport_retries=0,
                    client_factory=lambda _k: SimpleNamespace(
                        generate=lambda **_kw: SimpleNamespace(
                            text='{"ok": true}', usage_metadata=None,
                            candidates=[SimpleNamespace(finish_reason="STOP")],
                        )
                    ),
                    clock=clock, sleep=lambda _s: None, enable_resilience=True, resilience_limits=limits,
                ),
                telemetry=None,
            ).for_run("run-f1")
            self.assertEqual(
                run_json_stage(ok_client, stage="brief", system="s", user="u",
                               schema={"type": "object", "required": ["ok"]},
                               max_repairs=1, request_suffix="ch2"),
                {"ok": True},
            )

            # 4. Wait budget bounds actual router backoff via budgeted_sleep.
            slept = []
            wait_dispatches = 0

            def fail_503(_key):
                def generate(**_kw):
                    nonlocal wait_dispatches
                    wait_dispatches += 1
                    raise Error(503)
                return SimpleNamespace(generate=generate)

            wait_client = ObservedGeminiClient(
                GeminiLLMClient(
                    "gemini-3.8-flash", environ=settings("p"), quota_state_path=db_path,
                    max_transport_retries=5, base_backoff_seconds=5.0,
                    client_factory=fail_503, clock=clock, sleep=slept.append,
                    enable_resilience=True,
                    resilience_limits=ResilienceLimits(max_physical_dispatches=10, max_wait_seconds=4.0),
                ),
                telemetry=None,
            ).for_run("run-wait")
            with self.assertRaises(ResilienceBudgetExhausted) as wait_exc:
                run_json_stage(wait_client, stage="plan", system="s", user="u",
                               schema={"type": "object", "required": ["ok"]}, max_repairs=0)
            self.assertEqual(wait_exc.exception.reason, "wait_budget_exhausted")
            self.assertEqual(wait_dispatches, 1)
            self.assertEqual(slept, [])

            # 5. Legitimate multi-hour PAUSED_QUOTA pause does NOT fail elapsed_seconds on resume.
            store = QuotaStateStore(db_path, clock=clock)
            store.consume_budget_atomic("run-pause:brief:ch1", column="logical_requests", delta=1,
                                        limit=6, exhausted_reason="logical_request_budget_exhausted", now=clock.now)
            clock.now += 7200.0  # 2-hour legitimate quota pause
            resumed_client = ObservedGeminiClient(
                GeminiLLMClient(
                    "gemini-3.8-flash", environ=settings("p"), quota_state_path=db_path,
                    max_transport_retries=0,
                    client_factory=lambda _k: SimpleNamespace(
                        generate=lambda **_kw: SimpleNamespace(
                            text='{"ok": true}', usage_metadata=None,
                            candidates=[SimpleNamespace(finish_reason="STOP")],
                        )
                    ),
                    clock=clock, sleep=lambda _s: None, enable_resilience=True, resilience_limits=limits,
                ),
                telemetry=None,
            ).for_run("run-pause")
            self.assertEqual(
                run_json_stage(resumed_client, stage="brief", system="s", user="u",
                               schema={"type": "object", "required": ["ok"]},
                               max_repairs=0, request_suffix="ch1"),
                {"ok": True},
            )

            # 6. Explicit owner recovery (reset_resilience_budget=True) clears run budgets auditably
            #    and is rejected on locked runs.
            scope = load_scope(DEFAULT_MANIFEST, (1, 1))
            profile = load_profile(DEFAULT_PROFILE_PATH)
            out_dir = root / "run-f1-reset"
            with self.assertRaisesRegex(ValueError, "Cannot reset resilience budget on a locked run"):
                run_pipeline_run(ok_client, scope, profile, out_dir, locked=True,
                                 reset_resilience_budget=True, stop_after="brief", memory=None)
            fail_manifest = run_pipeline_run(
                client, scope, profile, out_dir, stop_after="brief", memory=None, max_repairs=4,
            )
            self.assertEqual(fail_manifest["status"], "FAILED")
            self.assertIn("execution_id", fail_manifest)
            manifest = run_pipeline_run(
                ok_client, scope, profile, out_dir, stop_after="brief", memory=None,
                resume=True, reset_resilience_budget=True, max_repairs=0,
            )
            self.assertEqual(manifest["execution_id"], fail_manifest["execution_id"])
            self.assertIn("resilience_budget_reset", manifest)
            self.assertEqual(manifest["resilience_budget_reset"]["budgets_cleared"], 1)

    def test_f2_physical_dispatch_boundary_rate_probe_stale_and_scope_isolation(self):
        clock = _Clock(8000.0)
        with TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "quota.sqlite3"
            store = QuotaStateStore(db_path, clock=clock)

            # 1. 3 physical 503 retries through GroqRouter consume exact 3 RPM reservations;
            #    4th physical attempt blocked locally by LOCAL_RPM_LIMIT with 0 extra HTTP calls.
            http_calls = []

            def always_503(_key):
                def generate(**kw):
                    http_calls.append(kw["model"])
                    raise GroqHTTPError(kind="SERVER_FAILURE", status=503)
                return SimpleNamespace(generate=generate)

            model = "openai/gpt-oss-20b"
            rate_limits = {("groq", model): RateLimitSpec(rpm=3, provenance="owner_configured")}
            cb = CircuitBreaker(store, failure_threshold=10, cooldown_seconds=30.0,
                                probe_lease_seconds=20.0, clock=clock)
            adapter = build_adapter("groq", groq_settings("orgA"), store, model=model,
                                    client_factory=always_503, clock=clock,
                                    rate_limits=rate_limits, circuit_breaker=cb)
            adapter.router._retries = 5
            adapter.router._sleep = lambda _s: None
            with self.assertRaises(ProviderFailure) as raised:
                adapter.complete(system="s", user="u", request_id="plan::attempt1", model=model)
            self.assertEqual(raised.exception.code, "LOCAL_RPM_LIMIT")
            self.assertEqual(len(http_calls), 3)

            # 2. Preflight REQUEST_TOO_LARGE rejection dispatches exact 0 physical calls and
            #    leaves circuit & rate counters completely untouched.
            before_calls = len(http_calls)
            with self.assertRaises(ProviderFailure) as large_exc:
                adapter.complete(system="s", user="x" * 700_000, request_id="plan::attempt2", model=model)
            self.assertEqual(large_exc.exception.code, "REQUEST_TOO_LARGE")
            self.assertEqual(len(http_calls), before_calls)

            # 3. HALF_OPEN probe returning 503 dispatches exact 1 physical call (NO nested retry!)
            #    and immediately reopens the circuit; probe blocked by rate limiter leaves NO stuck lease.
            clock.now = 8120.0  # fresh minute window
            cb2 = CircuitBreaker(store, failure_threshold=2, cooldown_seconds=30.0,
                                 probe_lease_seconds=20.0, clock=clock)
            probe_calls = []

            def probe_503(_key):
                def generate(**kw):
                    probe_calls.append(kw["model"])
                    raise GroqHTTPError(kind="SERVER_FAILURE", status=503)
                return SimpleNamespace(generate=generate)

            adapter2 = build_adapter(
                "groq", groq_settings("orgB"), store, model=model,
                client_factory=probe_503, clock=clock,
                rate_limits={("groq", model): RateLimitSpec(rpm=2, provenance="owner_configured")},
                circuit_breaker=cb2,
            )
            adapter2.router._retries = 4  # would retry 5x if not halted!
            adapter2.router._sleep = lambda _s: None
            # 2 physical 503s open the circuit (failure_threshold=2) and consume RPM=2;
            # 3rd attempt is blocked immediately by OPEN circuit with 0 extra HTTP calls.
            with self.assertRaises(ProviderFailure) as open_exc:
                adapter2.complete(system="s", user="u", request_id="plan::open", model=model)
            self.assertEqual(open_exc.exception.code, "CIRCUIT_OPEN")
            self.assertEqual(len(probe_calls), 2)
            scope_b = adapter2.router._config.slots[0].scope
            self.assertEqual(cb2.inspect("groq", model, scope_b).state, "OPEN")

            # Advance past circuit cooldown (30s), STILL inside the same RPM minute (8120..8180):
            # rate limiter rejects BEFORE acquiring HALF_OPEN lease -> NO stuck HALF_OPEN lease!
            clock.now = 8155.0
            with self.assertRaises(ProviderFailure) as rate_exc:
                adapter2.complete(system="s", user="u", request_id="plan::rateblocked", model=model)
            self.assertEqual(rate_exc.exception.code, "LOCAL_RPM_LIMIT")
            self.assertEqual(len(probe_calls), 2)
            row = store.get_circuit("groq", model, scope_b)
            self.assertEqual(row["state"], "OPEN")  # NOT stuck in HALF_OPEN!

            # Advance into next minute window -> HALF_OPEN probe executes EXACTLY 1 physical call
            # (router's _retries=4 MUST NOT retry under the probe) and immediately reopens circuit!
            clock.now = 8185.0
            with self.assertRaises(ProviderFailure) as probe_exc:
                adapter2.complete(system="s", user="u", request_id="plan::probe", model=model)
            self.assertEqual(probe_exc.exception.code, "CIRCUIT_OPEN")
            self.assertEqual(len(probe_calls), 3)  # exact +1 physical call!
            self.assertEqual(store.get_circuit("groq", model, scope_b)["state"], "OPEN")

            # 4. Stale probe_id completion MUST NOT overwrite newer circuit state.
            clock.now = 8220.0
            p1 = cb2.acquire("groq", model, scope_b)
            self.assertTrue(p1.allowed and p1.is_probe and p1.probe_id)
            clock.now = 8245.0  # p1 lease expired (20s)
            p2 = cb2.acquire("groq", model, scope_b)
            self.assertTrue(p2.allowed and p2.is_probe and p2.probe_id != p1.probe_id)
            # Late completion from stale p1 is ignored!
            self.assertFalse(cb2.record_success("groq", model, scope_b, probe_id=p1.probe_id))
            self.assertEqual(store.get_circuit("groq", model, scope_b)["state"], "HALF_OPEN")
            self.assertEqual(store.get_circuit("groq", model, scope_b)["half_open_probe_id"], p2.probe_id)
            # Valid p2 closes circuit cleanly.
            self.assertTrue(cb2.record_success("groq", model, scope_b, probe_id=p2.probe_id))
            self.assertEqual(store.get_circuit("groq", model, scope_b)["state"], "CLOSED")

            # 5. Concurrent workers racing at cooldown expiry -> exact 1 probe granted.
            cb2.record_failure("groq", model, "SERVER_FAILURE", scope_b)
            cb2.record_failure("groq", model, "SERVER_FAILURE", scope_b)
            clock.now = 8280.0
            with ThreadPoolExecutor(max_workers=4) as pool:
                races = list(pool.map(lambda _i: cb2.acquire("groq", model, scope_b), range(4)))
            self.assertEqual(sum(1 for r in races if r.allowed and r.is_probe), 1)
            self.assertEqual(sum(1 for r in races if not r.allowed), 3)

            # 6. Distinct credential scope ("orgC") is completely isolated from scope_b's circuit.
            self.assertEqual(cb2.inspect("groq", model, "orgC").state, "CLOSED")

    def test_f3_unlocked_gemini_dispatch_journal_and_exact_five_failed_attempts(self):
        clock = _Clock(9000.0)
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            db_path = root / "quota.sqlite3"
            store = QuotaStateStore(db_path, clock=clock)

            # 1. Unified Router: primary gemini (max_transport_retries=2 -> exact 3 attempts)
            #    + fallback groq (retries=1 -> exact 2 attempts) = EXACT 5 failed physical attempts!
            seen = []

            def gem_503(_key):
                def generate(**kw):
                    seen.append(("gemini", kw["model"]))
                    raise Error(503)
                return SimpleNamespace(generate=generate)

            def groq_503(_key):
                def generate(**kw):
                    seen.append(("groq", kw["model"]))
                    raise GroqHTTPError(kind="SERVER_FAILURE", status=503)
                return SimpleNamespace(generate=generate)

            cb_high = CircuitBreaker(store, failure_threshold=10, cooldown_seconds=30.0, clock=clock)
            gem_adapter = build_adapter("gemini", settings("p1"), store, model="gemini-3.8-flash",
                                        client_factory=gem_503, clock=clock, circuit_breaker=cb_high)
            gem_adapter.router.max_transport_retries = 2
            gem_adapter.router.sleep = lambda _s: None
            groq_adapter = build_adapter(
                "groq", groq_settings("org1"), store, model="openai/gpt-oss-20b",
                client_factory=groq_503, clock=clock, circuit_breaker=cb_high,
                rate_limits={("groq", "openai/gpt-oss-20b"): RateLimitSpec(tpm=50000, provenance="owner_configured")},
            )
            groq_adapter.router._retries = 1
            groq_adapter.router._sleep = lambda _s: None

            tier = Tier(("gemini:gemini-3.8-flash", "groq:openai/gpt-oss-20b"),
                        same_provider_fallback=False, cross_provider_fallback=True, max_output_tokens=1024)
            unified = UnifiedLLMClient(
                RoutingPolicy({"default": "t"}, {"t": tier}, "d" * 64),
                {"gemini": gem_adapter, "groq": groq_adapter},
            )
            scope = load_scope(DEFAULT_MANIFEST, (1, 1))
            profile = load_profile(DEFAULT_PROFILE_PATH)
            out_dir = root / "run-five"
            manifest = run_pipeline_run(unified, scope, profile, out_dir, stop_after="brief",
                                        memory=None, max_repairs=0)
            self.assertEqual(manifest["status"], "FAILED")
            self.assertEqual(manifest["model_calls"], 0)
            self.assertEqual(seen, [
                ("gemini", "gemini-3.8-flash"), ("gemini", "gemini-3.8-flash"), ("gemini", "gemini-3.8-flash"),
                ("groq", "openai/gpt-oss-20b"), ("groq", "openai/gpt-oss-20b"),
            ])
            recorded = store.list_dispatch_attempts(run_id=manifest["execution_id"])
            self.assertEqual(len(recorded), 5)
            self.assertTrue(all(r["status"] == "FAILED" for r in recorded))
            self.assertEqual(manifest["dispatch_journal"],
                             {"total": 5, "succeeded": 0, "failed": 5, "uncertain": 0})
            self.assertEqual(len(manifest["failed_dispatches"]), 1)

            # 2. Unlocked default GeminiLLMClient records durable dispatch_attempts & dispatch_journal
            #    while locked GeminiLLMClient (enable_resilience=False) stays completely isolated.
            gem_db = root / "gem_quota.sqlite3"
            gem_calls = []

            def gem_fail(_key):
                def generate(**kw):
                    gem_calls.append(kw["model"])
                    raise Error(503)
                return SimpleNamespace(generate=generate)

            unlocked_gem = ObservedGeminiClient(
                GeminiLLMClient(
                    "gemini-3.8-flash", environ=settings("p1"), quota_state_path=gem_db,
                    max_transport_retries=2, client_factory=gem_fail, clock=clock,
                    sleep=lambda _s: None, enable_resilience=True,
                ),
                telemetry=None,
            )
            out_unlocked = root / "run-gem-unlocked"
            m_unlocked = run_pipeline_run(unlocked_gem, scope, profile, out_unlocked,
                                          stop_after="brief", memory=None, max_repairs=0)
            self.assertEqual(m_unlocked["status"], "FAILED")
            self.assertEqual(len(gem_calls), 3)
            self.assertEqual(m_unlocked["model_calls"], 0)
            self.assertEqual(m_unlocked["dispatch_journal"],
                             {"total": 3, "succeeded": 0, "failed": 3, "uncertain": 0})

            # Locked GeminiLLMClient: 0 dispatch_journal, 0 dispatch_attempts written, unaffected by circuit.
            locked_gem = GeminiLLMClient(
                "gemini-3.8-flash", environ=settings("p1"), quota_state_path=gem_db,
                max_transport_retries=0, client_factory=gem_fail, clock=clock,
                sleep=lambda _s: None, enable_resilience=False,
            )
            out_locked = root / "run-gem-locked"
            m_locked = run_pipeline_run(locked_gem, scope, profile, out_locked,
                                        stop_after="brief", memory=None, max_repairs=0, locked=True)
            self.assertEqual(m_locked["status"], "FAILED")
            self.assertNotIn("dispatch_journal", m_locked)
            self.assertEqual(len(gem_calls), 4)
            self.assertEqual(QuotaStateStore(gem_db, clock=clock).list_dispatch_attempts(run_id="run-gem-locked"), [])

    def test_f4_migrate_quota_state_does_not_mutate_source_db_and_preserves_stricter_target(self):
        clock = _Clock(4000.0)
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            src = root / "legacy_source_v1.sqlite3"
            with closing(sqlite3.connect(src)) as db, db:
                db.execute("""CREATE TABLE quota (
                    provider TEXT, model TEXT, project_alias TEXT, blocked_until REAL,
                    reason TEXT, unknown_streak INTEGER, recorded_at REAL, updated_at REAL,
                    PRIMARY KEY(provider, model, project_alias))""")
                # 1 active cooldown + 1 expired cooldown + 1 model where target already has stricter cooldown
                db.execute("INSERT INTO quota VALUES ('gemini','gemini-3.8-flash','p1',5000.0,'RPD',0,3900.0,3900.0)")
                db.execute("INSERT INTO quota VALUES ('gemini','gemini-3.6-flash','p1',3500.0,'RPM',0,3400.0,3400.0)")
                db.execute("INSERT INTO quota VALUES ('groq','openai/gpt-oss-20b','org1',4500.0,'RPM',0,3950.0,3950.0)")
                db.execute("PRAGMA user_version = 1")
            before_sha = hashlib.sha256(src.read_bytes()).hexdigest()

            dst = root / "canonical.sqlite3"
            dst_store = QuotaStateStore(dst, clock=clock)
            dst_store.block("groq", "openai/gpt-oss-20b", "org1", 6000.0, "RPD", 3990.0)

            copied = migrate_quota_state(src, dst, now=4000.0)
            after_sha = hashlib.sha256(src.read_bytes()).hexdigest()

            # Source DB MUST be byte-identical (no schema migration, no expired-row purge, no journal mutation)!
            self.assertEqual(before_sha, after_sha)
            with closing(sqlite3.connect(src)) as db:
                self.assertEqual(db.execute("PRAGMA user_version").fetchone()[0], 1)
                self.assertEqual(db.execute("SELECT COUNT(*) FROM quota").fetchone()[0], 3)

            # Target copied active cooldowns, skipped expired row, and preserved stricter target cooldown (6000 > 4500).
            self.assertEqual(copied, 2)
            self.assertEqual(dst_store.blocked_until("gemini", "gemini-3.8-flash", "p1", 4000.0), 5000.0)
            self.assertIsNone(dst_store.blocked_until("gemini", "gemini-3.6-flash", "p1", 4000.0))
            self.assertEqual(dst_store.blocked_until("groq", "openai/gpt-oss-20b", "org1", 4000.0), 6000.0)

    def test_task_a_durable_run_identity_isolation_and_escaped_reset(self):
        clock = _Clock(10000.0)
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            db_path = root / "shared_quota.sqlite3"
            store = QuotaStateStore(db_path, clock=clock)
            scope = load_scope(DEFAULT_MANIFEST, (1, 1))
            profile = load_profile(DEFAULT_PROFILE_PATH)

            # Two separate season directories producing the EXACT SAME episode basename ("ep01_ch1").
            ep_a = episode_dir(root / "season_a", 1, (1, 1))
            ep_b = episode_dir(root / "season_b", 1, (1, 1))
            self.assertEqual(ep_a.name, "ep01_ch1")
            self.assertEqual(ep_b.name, "ep01_ch1")
            self.assertNotEqual(ep_a, ep_b)

            dispatches = {"a": 0, "b": 0}
            limits = ResilienceLimits(max_logical_requests=6, max_repair_attempts=5,
                                      max_candidate_attempts=6, max_physical_dispatches=2)

            def make_bad_client(label):
                def factory(_key):
                    def generate(**_kw):
                        dispatches[label] += 1
                        return SimpleNamespace(text='{"wrong": 1}', usage_metadata=None,
                                               candidates=[SimpleNamespace(finish_reason="STOP")])
                    return SimpleNamespace(generate=generate)
                return ObservedGeminiClient(
                    GeminiLLMClient(
                        "gemini-3.8-flash", environ=settings("p1"), quota_state_path=db_path,
                        max_transport_retries=0, client_factory=factory, clock=clock,
                        sleep=lambda _s: None, enable_resilience=True, resilience_limits=limits,
                    ),
                    telemetry=None,
                )

            # 1. Run A exhausts its physical dispatch budget (exact 2 dispatches).
            m_a = run_pipeline_run(make_bad_client("a"), scope, profile, ep_a,
                                   stop_after="brief", memory=None, max_repairs=4)
            self.assertEqual(m_a["status"], "FAILED")
            self.assertEqual(m_a["run_id"], "ep01_ch1")
            exec_a = m_a["execution_id"]
            self.assertTrue(exec_a.startswith("exec-"))
            self.assertEqual(dispatches["a"], 2)
            self.assertEqual(m_a["dispatch_journal"],
                             {"total": 2, "succeeded": 2, "failed": 0, "uncertain": 0})

            # 2. Run B (identical basename "ep01_ch1", shared SQLite DB) gets a DISTINCT execution_id
            #    and is NOT exhausted by Run A!
            m_b = run_pipeline_run(make_bad_client("b"), scope, profile, ep_b,
                                   stop_after="brief", memory=None, max_repairs=4)
            self.assertEqual(m_b["status"], "FAILED")
            self.assertEqual(m_b["run_id"], "ep01_ch1")
            exec_b = m_b["execution_id"]
            self.assertTrue(exec_b.startswith("exec-"))
            self.assertNotEqual(exec_a, exec_b)
            self.assertEqual(dispatches["b"], 2)
            # Independent dispatch counts per run!
            self.assertEqual(m_b["dispatch_journal"],
                             {"total": 2, "succeeded": 2, "failed": 0, "uncertain": 0})
            self.assertEqual(len(store.list_dispatch_attempts(run_id=exec_a)), 2)
            self.assertEqual(len(store.list_dispatch_attempts(run_id=exec_b)), 2)

            # 3. Resume of Run A preserves exec_a and keeps its exhausted budget (0 extra dispatches).
            m_a_resume = run_pipeline_run(make_bad_client("a"), scope, profile, ep_a,
                                          stop_after="brief", memory=None, resume=True, max_repairs=4)
            self.assertEqual(m_a_resume["execution_id"], exec_a)
            self.assertEqual(dispatches["a"], 2)

            # 4. Reset of Run A clears ONLY Run A's budget and does NOT affect Run B's exhausted budget!
            m_a_reset = run_pipeline_run(make_bad_client("a"), scope, profile, ep_a,
                                         stop_after="brief", memory=None, resume=True,
                                         reset_resilience_budget=True, max_repairs=4)
            self.assertEqual(m_a_reset["execution_id"], exec_a)
            self.assertEqual(m_a_reset["resilience_budget_reset"]["budgets_cleared"], 1)
            self.assertEqual(dispatches["a"], 4)  # +2 fresh dispatches after reset
            # Run B is still exhausted (0 extra dispatches on resume)!
            m_b_resume = run_pipeline_run(make_bad_client("b"), scope, profile, ep_b,
                                          stop_after="brief", memory=None, resume=True, max_repairs=4)
            self.assertEqual(m_b_resume["execution_id"], exec_b)
            self.assertEqual(dispatches["b"], 2)

            # 5. Literal '_' and '%' characters in reset_run_budgets() MUST NOT act as SQL LIKE wildcards.
            for key in ("run_a:brief:ch1", "runXa:brief:ch1", "run%a:brief:ch1", "runXXa:brief:ch1"):
                store.consume_budget_atomic(key, column="logical_requests", delta=1, limit=5,
                                            exhausted_reason="x", now=clock.now)
            self.assertEqual(store.reset_run_budgets("run_a"), 1)
            self.assertIsNone(store.load_budget("run_a:brief:ch1"))
            self.assertIsNotNone(store.load_budget("runXa:brief:ch1"))
            self.assertEqual(store.reset_run_budgets("run%a"), 1)
            self.assertIsNone(store.load_budget("run%a:brief:ch1"))
            self.assertIsNotNone(store.load_budget("runXXa:brief:ch1"))

            # 6. Legacy pre-execution_id manifest does NOT silently attribute old ambiguous basename rows.
            store.reserve_dispatch_attempt(
                attempt_id="att-legacy-ambig", run_id="ep01_ch1", stage="brief",
                request_id="brief:ch1:attempt1", provider="gemini", model="gemini-3.8-flash",
                scope="p1", now=clock.now,
            )
            legacy_dir = episode_dir(root / "season_legacy", 1, (1, 1))
            legacy_dir.mkdir(parents=True, exist_ok=True)
            (legacy_dir / "run_manifest.json").write_text(json.dumps({
                "run_id": "ep01_ch1", "status": "FAILED", "model_calls": 0, "seconds": 0.0,
                "scope": {"story_id": scope.story_id, "chapters": [1], "document_ids": [scope.chapters[0].document_id]},
                "background_chapters": [],
            }), encoding="utf-8")
            m_legacy = run_pipeline_run(make_bad_client("a"), scope, profile, legacy_dir,
                                        stop_after="brief", memory=None, resume=True, max_repairs=0)
            self.assertTrue(m_legacy["execution_id"].startswith("exec-"))
            # Only its own 1 new dispatch — never the old ambiguous "ep01_ch1" row!
            self.assertEqual(m_legacy["dispatch_journal"]["total"], 1)
            self.assertEqual(len(store.list_dispatch_attempts(run_id="ep01_ch1")), 1)

            # 7. Provider-level quota blocks remain shared across run A and run B.
            store.block("gemini", "gemini-3.8-flash", "p1", clock.now + 600.0, "RPD", clock.now)
            self.assertEqual(store.blocked_until("gemini", "gemini-3.8-flash", "p1", clock.now), clock.now + 600.0)

    def test_task_b_strict_stale_probe_guard_after_open_and_closed_transitions(self):
        clock = _Clock(11000.0)
        with TemporaryDirectory() as tmp:
            store = QuotaStateStore(Path(tmp) / "quota.sqlite3", clock=clock)
            cb = CircuitBreaker(store, failure_threshold=2, cooldown_seconds=30.0,
                                probe_lease_seconds=20.0, clock=clock)

            # Open circuit with 2 normal non-probe failures.
            cb.record_failure("groq", "openai/gpt-oss-20b", "SERVER_FAILURE", "org1")
            opened = cb.record_failure("groq", "openai/gpt-oss-20b", "SERVER_FAILURE", "org1")
            self.assertEqual(opened["state"], "OPEN")

            # Case 1: Probe A expires -> Probe B acquires -> Probe B fails & reopens to OPEN
            #         -> Stale Probe A completes successfully -> Circuit MUST remain OPEN!
            clock.now = 11035.0
            probe_a = cb.acquire("groq", "openai/gpt-oss-20b", "org1")
            self.assertTrue(probe_a.allowed and probe_a.is_probe and probe_a.probe_id)
            clock.now = 11060.0  # Probe A lease expired (20s)
            probe_b = cb.acquire("groq", "openai/gpt-oss-20b", "org1")
            self.assertTrue(probe_b.allowed and probe_b.is_probe and probe_b.probe_id != probe_a.probe_id)
            reopened = cb.record_failure("groq", "openai/gpt-oss-20b", "SERVER_FAILURE", "org1",
                                         probe_id=probe_b.probe_id)
            self.assertEqual(reopened["state"], "OPEN")
            # Stale Probe A now reports success -> MUST be rejected!
            self.assertFalse(cb.record_success("groq", "openai/gpt-oss-20b", "org1", probe_id=probe_a.probe_id))
            row_after_stale_ok = store.get_circuit("groq", "openai/gpt-oss-20b", "org1")
            self.assertEqual(row_after_stale_ok["state"], "OPEN")
            self.assertEqual(row_after_stale_ok["cooldown_until"], reopened["cooldown_until"])

            # Case 2: Probe C expires -> Probe D acquires -> Probe D succeeds & closes to CLOSED
            #         -> Stale Probe C arrives with failure -> Circuit MUST remain CLOSED!
            clock.now = 11095.0  # past reopened cooldown (11060 + 30)
            probe_c = cb.acquire("groq", "openai/gpt-oss-20b", "org1")
            self.assertTrue(probe_c.allowed and probe_c.is_probe and probe_c.probe_id)
            clock.now = 11120.0  # Probe C lease expired
            probe_d = cb.acquire("groq", "openai/gpt-oss-20b", "org1")
            self.assertTrue(probe_d.allowed and probe_d.is_probe and probe_d.probe_id != probe_c.probe_id)
            self.assertTrue(cb.record_success("groq", "openai/gpt-oss-20b", "org1", probe_id=probe_d.probe_id))
            self.assertEqual(store.get_circuit("groq", "openai/gpt-oss-20b", "org1")["state"], "CLOSED")
            # Stale Probe C now reports failure -> MUST be rejected!
            self.assertIsNone(cb.record_failure("groq", "openai/gpt-oss-20b", "SERVER_FAILURE", "org1",
                                                probe_id=probe_c.probe_id))
            row_after_stale_fail = store.get_circuit("groq", "openai/gpt-oss-20b", "org1")
            self.assertEqual(row_after_stale_fail["state"], "CLOSED")
            self.assertEqual(row_after_stale_fail["consecutive_failures"], 0)

            # Case 3: Normal non-probe failures (probe_id=None) still work cleanly.
            f1 = cb.record_failure("groq", "openai/gpt-oss-20b", "SERVER_FAILURE", "org1")
            self.assertEqual((f1["state"], f1["consecutive_failures"]), ("CLOSED", 1))
            f2 = cb.record_failure("groq", "openai/gpt-oss-20b", "SERVER_FAILURE", "org1")
            self.assertEqual((f2["state"], f2["consecutive_failures"]), ("OPEN", 2))


if __name__ == "__main__":
    unittest.main()
