"""Experiment A observable dispatch, grounding-context and failure-boundary regressions."""
from copy import deepcopy
from contextlib import closing, redirect_stdout
from datetime import datetime, timezone
import hashlib
from io import StringIO
import json
import os
from pathlib import Path
import sys
import sqlite3
import tempfile
from types import SimpleNamespace
import unittest
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_story_pipeline_v0 import PLAN, brief_json  # noqa: E402
from tools.story_pipeline import experiment_a as e, stages  # noqa: E402
from tools.story_pipeline.profile import load_profile  # noqa: E402
from tools.story_pipeline.source import load_scope  # noqa: E402
from tools.story_pipeline.run_pipeline import DEFAULT_MANIFEST  # noqa: E402


def inputs_fixture():
    scope = load_scope(DEFAULT_MANIFEST, (1, 1))
    chapter = scope.chapters[0]
    brief = brief_json(1)
    profile = load_profile()
    pack = e.evidence_pack.build_episode_evidence_pack(scope=scope, briefs=[brief], background=(),
        all_briefs=[brief], profile=profile, coverage_results={}, requested_mode="adaptive")
    raw = DEFAULT_MANIFEST.parent.joinpath("raw/chapter_001.txt").read_bytes()
    return {"source_text": raw.decode("utf-8"), "source_version": chapter.version, "story_id": scope.story_id,
            "document_id": chapter.document_id, "source_language": "ja", "chapter": 1,
            "passages": [{"passage_id": p.passage_id, "text": p.text} for p in chapter.passages],
            "briefs": [brief], "profile": profile.to_dict(), "evidence": pack}


def plan_fixture(arm="A0"):
    p = deepcopy(PLAN)
    p["logline"] = "Một cuộc gặp." if arm == "A0" else "Chiếc ô."
    for beat in p["beats"]:
        beat["target_words"] = 500
    return p


def script_fixture():
    return {"title_idea": "Cơn mưa", "sections": [
        {"beat_id": b, "text": ("Amane nhìn mưa. " * 167).strip()} for b in ("B1", "B2")]}


def responding(request, _remaining):
    obj = plan_fixture(request["id"][:2]) if request["id"].endswith("PLAN") else script_fixture()
    return {"raw_content": json.dumps(obj, ensure_ascii=False), "candidate_count": 1,
            "finish_reason": "STOP", "model_reported": e.MODEL, "usage_metadata": {"total_token_count": 10}}


def request_fixture(request_id="A0_PLAN"):
    request = e.compile_request(request_id[:2], "plan", inputs_fixture())
    return {**request, "id": request_id, "model": e.MODEL, "generation": dict(e.BUDGET),
            "plan_sha256": None, "parent_response_sha256": None}


class ExperimentATests(unittest.TestCase):
    def test_prepare_binds_inputs_code_and_output_location_and_rejects_changed_locks(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); parent = root / "parent"; parent.mkdir()
            inputs = inputs_fixture()
            raw_source = inputs["source_text"].encode("utf-8")
            (parent / "source.txt").write_bytes(raw_source)
            objects = {"brief.json": inputs["briefs"][0], "profile.json": inputs["profile"],
                       "passages.json": {"document_id": inputs["document_id"], "passages": inputs["passages"]},
                       "evidence.json": inputs["evidence"]}
            for name, value in objects.items(): e.write_json(parent/name, value)
            def spec(name): return {"path": name, "sha256": e.digest((parent/name).read_bytes())}
            old = {"brief": spec("brief.json"), "profile": spec("profile.json"), "source_passages": spec("passages.json"),
                   "source": spec("source.txt"), "source_version": inputs["source_version"], "story_id": inputs["story_id"],
                   "evidence": {"path": "evidence.json", "file_sha256": e.digest((parent/"evidence.json").read_bytes())}}
            path = parent / "parent.json"; e.write_json(path, old); original = path.read_bytes()
            with mock.patch.object(e, "PARENT_SHA256", e.digest(original)), mock.patch.object(e, "revision", return_value="f"*40):
                with redirect_stdout(StringIO()):
                    self.assertEqual(e.main(["prepare", "--parent", str(path), "--out", str(root/"out"),
                                              "--credential-slot", "gemini_slot_1"]), 0)
                lockpath = root/"out/EXPERIMENT_A_MANIFEST.json"
                lock = e.read_json(lockpath); lockhash = e.digest(lockpath.read_bytes())
                with mock.patch.object(e.subprocess, "check_output", return_value=b""):
                    self.assertEqual(e.load_lock(lockpath, lockhash)[1], inputs)
                    with self.assertRaisesRegex(e.ExperimentBlocked, "MANIFEST_HASH"):
                        e.load_lock(lockpath, "0"*64)
                    for field, value in (("model", "other"), ("budget", {}), ("outputs", "elsewhere"),
                                         ("code_hashes", {}), ("credential_slot", "bad"),
                                         ("version", "EXPERIMENT_A_LOCK/v1"), ("execution_policy", "old")):
                        with self.subTest(field=field):
                            e.write_json(lockpath, {**lock, field: value})
                            with self.assertRaises(e.ExperimentBlocked):
                                e.load_lock(lockpath, e.digest(lockpath.read_bytes()))
                    e.write_json(lockpath, lock)
                    (root/"out/inputs.json").write_text("{}")
                    with self.assertRaisesRegex(e.ExperimentBlocked, "INPUT_HASH"):
                        e.load_lock(lockpath, lockhash)
                with self.assertRaisesRegex(e.ExperimentBlocked, "OUTPUT_EXISTS"):
                    e.prepare(path, root/"out", "gemini_slot_1")
            self.assertEqual(path.read_bytes(), original)
            with mock.patch.dict(os.environ, {"LLM_ROUTING_LOCKED": "1"}):
                with self.assertRaisesRegex(e.ExperimentBlocked, "LOCKED_M9"):
                    e.prepare(path, root/"locked", "gemini_slot_1")

    def test_cli_run_cannot_contact_provider_when_live_gate_is_blocked(self):
        with mock.patch.object(e, "load_lock", return_value=({}, inputs_fixture())), \
             mock.patch.object(e, "live_credentials", side_effect=e.ExperimentBlocked("BILLING_DISABLED_DECLARATION_REQUIRED")), \
             mock.patch.object(e, "sdk_once") as network, redirect_stdout(StringIO()) as output:
            result = e.main(["run", "--manifest", "unused", "--manifest-sha256", "h", "--authorization", "a",
                             "--dotenv", "d", "--attestation", "t"])
        self.assertEqual(result, 2)
        self.assertIn("BILLING_DISABLED_DECLARATION_REQUIRED", output.getvalue())
        network.assert_not_called()
        # Exercise the real CLI -> execution -> SDK-boundary callback chain offline.
        execute = e.execute
        for delay in (0, 1):
            with self.subTest(start_delay=delay), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                records = root/"record.json"; e.write_json(records, {"synthetic": True})
                lock = {"outputs": "outputs", "code_revision": "r", "inputs_sha256": "i", "evidence_pack_sha256": "p"}
                def delayed_execute(*args, **kwargs):
                    return execute(*args, **kwargs, clock=lambda: 1, wall_clock=lambda: 1000 + delay)
                def sdk(secret, request, remaining, *, before_dispatch):
                    before_dispatch()
                    return responding(request, remaining)
                with mock.patch.object(e, "load_lock", return_value=(lock, inputs_fixture())), \
                     mock.patch.object(e, "live_credentials", return_value=("gemini_slot_1", "fake-secret",
                         {"authorization": 4600})), \
                     mock.patch.object(e, "execute", side_effect=delayed_execute), \
                     mock.patch.object(e, "sdk_once", side_effect=sdk) as network, redirect_stdout(StringIO()):
                    result = e.main(["run", "--manifest", str(root/"lock.json"), "--manifest-sha256", "h",
                        "--authorization", str(records), "--dotenv", "unused", "--attestation", str(records)])
                self.assertEqual(result, 2 if delay else 0)
                self.assertEqual(network.call_count, 0 if delay else 4)

    def test_four_dispatches_and_each_writer_uses_its_exact_plan_with_pre_dispatch_hash(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "execution"
            seen = []
            def transport(request, remaining):
                state = e.read_json(out / "state.json")
                self.assertEqual(state["attempts"][-1]["status"], "RESERVED")
                body = (out / (request["id"] + ".request.json")).read_bytes()
                self.assertEqual(state["attempts"][-1]["payload_sha256"], hashlib.sha256(body).hexdigest())
                self.assertGreater(remaining, 0)
                if request["id"].endswith("SCRIPT"):
                    actual = json.loads(request["user"].split("Narrative Plan:\n", 1)[1].split("\n\nWrite the script", 1)[0])
                    expected = plan_fixture(request["id"][:2])
                    self.assertEqual(actual, expected)
                    self.assertEqual(request["plan_sha256"], e.digest(e.compact(expected).encode()))
                    self.assertIsNotNone(request["parent_response_sha256"])
                seen.append(request["id"])
                return responding(request, remaining)
            state = e.execute(inputs_fixture(), out, "gemini_slot_1", transport)
            self.assertEqual(seen, list(e.ORDER))
            self.assertEqual(state["status"], "COMPLETED_RESEARCH_DRAFTS_NOT_PRODUCTION_APPROVED")
            self.assertEqual(len(state["attempts"]), 4)
            with self.assertRaises(FileExistsError):
                e.execute(inputs_fixture(), out, "gemini_slot_1", transport)
            self.assertEqual(len(seen), 4)

    def test_fifth_switch_deadline_and_input_or_context_overflow_reject_before_transport(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            calls = []
            clock = [1.0]
            journal = e.FourDispatches(root / "run", "gemini_slot_1", clock=lambda: clock[0])
            first = request_fixture()
            variants = [("switch", first, "gemini_slot_2"),
                        ("budget", {**first, "generation": {**e.BUDGET, "output": 8193}}, "gemini_slot_1"),
                        ("input", {**first, "system": "x" * 40000}, "gemini_slot_1"),
                        ("context", {**first, "system": "x" * 24000}, "gemini_slot_1")]
            for label, request, slot in variants:
                with self.subTest(label=label), self.assertRaises(e.ExperimentBlocked):
                    rejected = e.FourDispatches(root / label, "gemini_slot_1", clock=lambda: clock[0])
                    rejected.dispatch(request, slot, lambda *a: calls.append(a))
            clock[0] = 3602
            with self.assertRaisesRegex(e.ExperimentBlocked, "EXPIRED"):
                journal.dispatch(first, "gemini_slot_1", lambda *a: calls.append(a))
            self.assertEqual(calls, [])
            clock[0] = 2.0
            for request_id in e.ORDER:
                journal.dispatch({**first, "id": request_id}, "gemini_slot_1", responding)
            with self.assertRaisesRegex(e.ExperimentBlocked, "DISPATCH_LIMIT"):
                journal.dispatch(first, "gemini_slot_1", lambda *a: calls.append(a))
            self.assertEqual(calls, [])

    def test_invalid_plan_provider_failure_and_soft_validation_stop_without_retry(self):
        for mode in ("invalid_plan", "provider_failure", "soft_plan", "extra_candidates", "truncated", "wrong_model"):
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as tmp:
                calls = []
                def bad(request, remaining):
                    calls.append(request["id"])
                    if mode == "provider_failure":
                        raise RuntimeError("provider error text must not be persisted")
                    response = responding(request, remaining)
                    if mode == "invalid_plan":
                        response["raw_content"] = '{"beats": []}'
                    elif mode == "soft_plan":
                        p = plan_fixture(); p["beats"][0]["target_words"] = 1
                        response["raw_content"] = json.dumps(p)
                    elif mode == "extra_candidates":
                        response["candidate_count"] = 2
                    elif mode == "truncated":
                        response["finish_reason"] = "MAX_TOKENS"
                    elif mode == "wrong_model":
                        response["model_reported"] = "another-model"
                    return response
                with self.assertRaises(e.ExperimentBlocked):
                    e.execute(inputs_fixture(), Path(tmp), "gemini_slot_1", bad)
                state = e.read_json(Path(tmp) / "state.json")
                self.assertEqual(calls, ["A0_PLAN"])
                self.assertEqual(state["status"], "FAILED")
                self.assertNotIn("provider error text", json.dumps(state))
                if mode != "provider_failure":
                    response = Path(tmp) / "A0_PLAN.response.json"
                    self.assertTrue(response.is_file())
                    self.assertEqual(state["attempts"][0]["response_sha256"], e.digest(response.read_bytes()))

    def test_interrupted_reserved_attempt_is_durable_and_cannot_restart(self):
        with tempfile.TemporaryDirectory() as tmp:
            def interrupted(*_):
                raise KeyboardInterrupt()
            with self.assertRaises(KeyboardInterrupt):
                e.execute(inputs_fixture(), Path(tmp), "gemini_slot_1", interrupted)
            state = e.read_json(Path(tmp) / "state.json")
            self.assertEqual(state["status"], "RUNNING")
            self.assertEqual(state["attempts"][0]["status"], "RESERVED")
            with self.assertRaises(FileExistsError):
                e.execute(inputs_fixture(), Path(tmp), "gemini_slot_1", responding)

    def test_compaction_preserves_all_evidence_schema_and_legacy_bytes(self):
        inputs = inputs_fixture()
        # Add all chapter passages using the existing source-independent assembly boundary.
        source = {p["passage_id"]: p["text"] for p in inputs["passages"]}
        pack = inputs["evidence"]
        template = deepcopy(pack["current_episode"]["passages"][0])
        pack["current_episode"]["passages"] = [dict(template, passage_id=pid, text=text,
            source_key=e.evidence_pack.source_key(inputs["story_id"], 1, pid)) for pid, text in source.items()]
        pack["fingerprints"]["pack_sha256"] = e.evidence_pack._compute_pack_sha256(pack)
        original = deepcopy(inputs)
        for stage in ("plan", "script"):
            with self.subTest(stage=stage):
                p = plan_fixture() if stage == "script" else None
                a0 = e.compile_request("A0", stage, inputs, p)
                legacy = e.compile_request("A0", stage, inputs, p, optimized=False)
                self.assertEqual((a0["system"], a0["user"]), (legacy["system"], legacy["user"]))
                captures = []
                def old_response(name, system, user):
                    captures.append((system, user))
                    return json.dumps(plan_fixture() if name == "plan" else script_fixture(), ensure_ascii=False)
                from tools.story_pipeline.llm import ScriptedLLMClient, CallLog
                profile = e.NarrativeProfile(**inputs["profile"])
                scope = load_scope(DEFAULT_MANIFEST, (1, 1))
                if stage == "plan":
                    stages.run_plan(ScriptedLLMClient(old_response), scope, inputs["briefs"], profile, CallLog(), 0)
                else:
                    stages.run_script(ScriptedLLMClient(old_response), scope, inputs["briefs"], p, profile, CallLog(), 0)
                self.assertEqual(captures, [(a0["system"], a0["user"])])
                self.assertNotIn("CURRENT-EPISODE SOURCE EVIDENCE", a0["user"])
                a1 = e.compile_request("A1", stage, inputs, p)
                before = e.compile_request("A1", stage, inputs, p, optimized=False)
                self.assertLess(a1["estimated_input_tokens"], before["estimated_input_tokens"])
                self.assertEqual(len(a1["evidence_keys"]), len(source))
                for pid, text in source.items():
                    self.assertIn(f"[{pid}] {text}", a1["user"])
                self.assertIn(inputs["source_version"], a1["user"])
                self.assertIn(inputs["document_id"], a1["user"])
                self.assertIn("status=incomplete_check", a1["user"])
                schema = stages.dump(stages.load_schema("narrative_plan_v0" if stage == "plan" else "script_v0"))
                compact_schema = e.compact(json.loads(schema))
                self.assertIn(compact_schema, a1["system"])
                self.assertAlmostEqual(sum(r["input_percent"] for r in a1["components"]), 100)
        self.assertEqual(inputs, original)

    def test_live_gates_reuse_declarations_without_provider_artifacts_and_pin_slot(self):
        with tempfile.TemporaryDirectory() as tmp, mock.patch.dict(os.environ, {}, clear=True):
            root = Path(tmp)
            lock = {"code_revision": "r", "credential_slot": "gemini_slot_1", "pool_revision": "1"}
            auth = {"manifest_sha256": "h", "code_revision": "r", "owner_approved": True, "brief_approved": True,
                    "accept_incomplete_check": True, "revision_approved": True, "budget": e.BUDGET,
                    "context_policy": e.POLICY, "execution_policy": e.DEV_EXECUTION_POLICY, "expires_at": 5000}
            att = {"scope": "ai-storytelling:gemini-dev", "source": "owner_project_review", "confirmed_on": "1970-01-01",
                   "pool_revision": "1", "credential_access": "active", "free_tier": "active", "operator_eligibility": "active",
                   "billing_disabled": {"gemini_slot_1": "active"}}
            env = root / ".env"; env.write_text("GEMINI_API_KEY_1=fake-first\nGEMINI_API_KEY_2=fake-second\n")
            for f, data in (("auth.json", auth), ("att.json", att)):
                e.write_json(root / f, data)
            args = (lock, "h", root/"auth.json", env, root/"att.json")
            self.assertEqual(e.live_credentials(*args, now=1000), ("gemini_slot_1", "fake-first",
                             {"authorization": 5000}))
            self.assertEqual({p.name for p in root.iterdir()}, {".env", "auth.json", "att.json"})
            for owner_expiry, code in ((999, "EXPIRED"), (4599, "INSUFFICIENT"),
                                       (True, "EXPIRED"), (float("nan"), "EXPIRED")):
                with self.subTest(owner=owner_expiry):
                    e.write_json(root/"auth.json", {**auth, "expires_at": owner_expiry})
                    with self.assertRaisesRegex(e.ExperimentBlocked, code), \
                         mock.patch.object(e, "inspect_settings") as credentials, mock.patch.object(e, "sdk_once") as network:
                        e.live_credentials(*args, now=1000)
                    credentials.assert_not_called()
                    network.assert_not_called()
            e.write_json(root/"auth.json", auth)
            for declarations in ({}, {"gemini_slot_1": "unverified"}, {"gemini_slot_1": "revoked"},
                                 {"gemini_slot_2": "active"}):
                with self.subTest(declarations=declarations):
                    e.write_json(root/"att.json", {**att, "billing_disabled": declarations})
                    with self.assertRaisesRegex(e.ExperimentBlocked, "BILLING_DISABLED"), \
                         mock.patch.object(e, "sdk_once") as network:
                        e.live_credentials(*args, now=1000)
                    network.assert_not_called()
            e.write_json(root/"att.json", {**att, "operator_eligibility": "unverified"})
            with self.assertRaises(e.ExperimentBlocked):
                e.live_credentials(*args, now=1000)
            e.write_json(root/"att.json", att)
            for field, value in (("execution_policy", "old"), ("manifest_sha256", "other"),
                                 ("owner_approved", False), ("brief_approved", False)):
                with self.subTest(field=field):
                    e.write_json(root/"auth.json", {**auth, field: value})
                    with self.assertRaisesRegex(e.ExperimentBlocked, "OWNER_APPROVAL"):
                        e.live_credentials(*args, now=1000)
            e.write_json(root/"auth.json", auth)
            for config in ("GEMINI_PROJECT_BILLING_1=BILLING_ENABLED\n", "LLM_ALLOW_PAID=true\n",
                           "MAX_PAID_SPEND_USD=1\n", "LLM_FREE_ONLY=false\n",
                           "GEMINI_API_KEY_2=fake-first\nGEMINI_PROJECT_BILLING_2=BILLING_ENABLED\n"):
                with self.subTest(config=config):
                    env.write_text("GEMINI_API_KEY_1=fake-first\n" + config)
                    with self.assertRaises(RuntimeError):
                        e.live_credentials(*args, now=1000)
            env.write_text("GEMINI_API_KEY_1=fake-first\nGEMINI_API_KEY_2=fake-second\n")
            with mock.patch.dict(os.environ, {"GEMINI_API_KEY_1": "fake-override"}):
                with self.assertRaisesRegex(e.ExperimentBlocked, "OVERRIDE"):
                    e.live_credentials(*args, now=1000)
            with self.assertRaisesRegex(e.ExperimentBlocked, "EXPIRED"):
                e.live_credentials(*args, now=6000)
            state = root / ".local/llm_quota_state.sqlite3"; state.parent.mkdir()
            from tools.llm_infra.gemini_config import inspect_settings, merged_settings
            cfg = inspect_settings(merged_settings(env, {}), model=e.MODEL)
            group = cfg.credentials[0].group_id
            with closing(sqlite3.connect(state)) as db, db:
                db.execute("PRAGMA user_version=2")
                db.execute("CREATE TABLE quota(provider,model,project_alias,blocked_until)")
                db.execute("INSERT INTO quota VALUES(?,?,?,?)", ("gemini",e.MODEL,group,1500))
            before = state.read_bytes()
            with self.assertRaisesRegex(e.ExperimentBlocked, "LOCAL_QUOTA"):
                e.live_credentials(*args, now=1000)
            self.assertEqual(state.read_bytes(), before)

    def test_authorizations_bind_actual_start_and_recheck_before_each_dispatch(self):
        for mode in ("expired", "short_owner", "start_delay", "valid", "subsequent_expiry", "write_delay", "sdk_delay"):
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as tmp:
                wall, monotonic, calls = [1000.0], [10.0], []
                expiries = {"authorization": 4600}
                if mode == "expired": expiries["authorization"] = 999
                if mode == "short_owner": expiries["authorization"] = 4599
                # These records covered the full window at initial validation, before the start delay.
                if mode == "start_delay": wall[0] = 1001
                out = Path(tmp)
                original_write = e.write_json
                def write(path, value):
                    original_write(path, value)
                    if mode == "write_delay" and path.name == "state.json" and value.get("attempts"):
                        wall[0] = 4601
                    if mode == "subsequent_expiry" and path.name == "A0_PLAN.validated.json":
                        wall[0] = 5001
                def send(request, remaining):
                    if mode == "sdk_delay": wall[0] = 4601
                    request["before_dispatch"]()
                    calls.append(request["id"])
                    return responding(request, remaining)
                with mock.patch.object(e, "write_json", side_effect=write):
                    if mode == "valid":
                        state = e.execute(inputs_fixture(), out, "gemini_slot_1", send,
                            clock=lambda: monotonic[0], wall_clock=lambda: wall[0], expiries=expiries)
                        self.assertEqual(calls, list(e.ORDER))
                        self.assertEqual(state["deadline_unix"], 4600)
                        self.assertEqual(state["approval_expiries"], expiries)
                    else:
                        with self.assertRaises(e.ExperimentBlocked):
                            e.execute(inputs_fixture(), out, "gemini_slot_1", send,
                                clock=lambda: monotonic[0], wall_clock=lambda: wall[0], expiries=expiries)
                        state = e.read_json(out/"state.json")
                        self.assertEqual(state["status"], "FAILED")
                        self.assertEqual(calls, ["A0_PLAN"] if mode == "subsequent_expiry" else [])
                        self.assertEqual(sum(a["physical_dispatches"] for a in state["attempts"]), len(calls))
                        if mode == "subsequent_expiry":
                            self.assertEqual(e.read_json(out/"A0_PLAN.validated.json"), plan_fixture())
                self.assertEqual(expiries["authorization"], 999 if mode == "expired" else 4599 if mode == "short_owner" else 4600)

    def test_a1_writer_overflow_preserves_completed_outputs_and_atomic_diagnostic(self):
        for padding in (18000, 40000):
            with self.subTest(padding=padding), tempfile.TemporaryDirectory() as tmp:
                inputs, out, calls, saved = inputs_fixture(), Path(tmp), [], {}
                plan = plan_fixture("A1")
                plan["logline"] += "x" * padding
                def send(request, remaining):
                    calls.append(request["id"])
                    if request["id"] == "A1_PLAN":
                        for path in out.glob("A0_*.json"):
                            saved[path.name] = path.read_bytes()
                        response = responding(request, remaining)
                        response["raw_content"] = json.dumps(plan, ensure_ascii=False)
                        return response
                    return responding(request, remaining)
                with self.assertRaisesRegex(e.ExperimentBlocked, "CONTEXT_OR_INPUT_BUDGET"):
                    e.execute(inputs, out, "gemini_slot_1", send)
                self.assertEqual(calls, list(e.ORDER[:3]))
                state = e.read_json(out/"state.json")
                self.assertEqual(state["status"], "FAILED")
                self.assertEqual(len(state["attempts"]), 3)
                path = out/"A1_SCRIPT.admission-rejected.json"
                diagnostic = e.read_json(path)
                self.assertEqual(state["rejected_admission"]["sha256"], e.digest(path.read_bytes()))
                self.assertEqual((diagnostic["arm"], diagnostic["stage"]), ("A1", "SCRIPT"))
                self.assertEqual(diagnostic["status"], "REJECTED_ADMISSION_NOT_DISPATCHED")
                self.assertEqual(diagnostic["physical_dispatches_already_consumed"], 3)
                self.assertEqual(diagnostic["physical_dispatches_consumed"], 0)
                self.assertEqual(diagnostic["plan_sha256"], e.digest(e.compact(plan).encode("utf-8")))
                self.assertEqual(e.read_json(out/"A1_PLAN.validated.json"), plan)
                self.assertEqual(diagnostic["parent_response_sha256"], e.digest((out/"A1_PLAN.response.json").read_bytes()))
                self.assertEqual(diagnostic["evidence_pack_sha256"], inputs["evidence"]["fingerprints"]["pack_sha256"])
                self.assertEqual(diagnostic["output_reservation"], 8192)
                self.assertEqual(diagnostic["safety_margin"], 512)
                self.assertEqual(diagnostic["application_context_guard"], 16384)
                self.assertEqual(diagnostic["experiment_input_budget"], 12000)
                self.assertEqual(diagnostic["total_admission_estimate"], diagnostic["estimated_input_tokens"] + 8704)
                self.assertEqual(diagnostic["overflow_tokens"]["context"], diagnostic["total_admission_estimate"] - 16384)
                self.assertEqual(diagnostic["overflow_tokens"]["experiment_input"], max(0, diagnostic["estimated_input_tokens"] - 12000))
                self.assertEqual("experiment_input_budget" in diagnostic["rejection_reasons"], padding == 40000)
                compiled = e.compile_request("A1", "script", inputs, plan)
                self.assertEqual(diagnostic["components"], compiled["components"])
                self.assertTrue(all(c["characters"] >= 0 and c["estimated_tokens"] >= 0 for c in diagnostic["components"]))
                for name, content in saved.items(): self.assertEqual((out/name).read_bytes(), content)
                self.assertFalse((out/"A1_SCRIPT.request.json").exists())
                self.assertFalse((out/"A1_SCRIPT.response.json").exists())
                self.assertEqual(list(out.glob("*.tmp")), [])
                with self.assertRaises(FileExistsError): e.execute(inputs, out, "gemini_slot_1", send)
                self.assertEqual(len(calls), 3)

    def test_sdk_transport_disables_retries_redirects_and_bounds_timeout_without_network(self):
        from google import genai
        response = SimpleNamespace(text='{}', candidates=[SimpleNamespace(finish_reason="STOP")],
                                   model_version=e.MODEL, usage_metadata=None)
        client = mock.Mock()
        client.models.generate_content.return_value = response
        with mock.patch.object(genai, "Client", return_value=client) as factory:
            result = e.sdk_once("fake-secret", {"system": "s", "user": "u"}, 2.5,
                                before_dispatch=lambda: 1.5)
        options = factory.call_args.kwargs["http_options"]
        self.assertEqual(options.retry_options.attempts, 1)
        self.assertFalse(options.client_args["follow_redirects"])
        self.assertEqual(options.timeout, 2500)
        config = client.models.generate_content.call_args.kwargs["config"]
        self.assertEqual((config.candidate_count, config.max_output_tokens, config.temperature), (1, 8192, 0.4))
        self.assertEqual(config.http_options.timeout, 1500)
        self.assertEqual(result["candidate_count"], 1)
        client.models.generate_content.assert_called_once()
        client.close.assert_called_once()
        client.reset_mock()
        def expired_before_network():
            factory.assert_called()
            raise e.ExperimentBlocked("EXPIRED_APPROVAL")
        with mock.patch.object(genai, "Client", return_value=client) as factory:
            with self.assertRaisesRegex(e.ExperimentBlocked, "EXPIRED_APPROVAL"):
                e.sdk_once("fake-secret", {"system": "s", "user": "u"}, 2.5,
                           before_dispatch=expired_before_network)
        client.models.generate_content.assert_not_called()
        client.close.assert_called_once()
