"""Four-request Experiment A adapter. Preparation is offline; live execution requires separate approval."""
from __future__ import annotations

import argparse
from contextlib import closing
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import json
import math
import os
from pathlib import Path
import re
import sqlite3
import subprocess
import time
from typing import Any

from tools.llm_infra.dev_gemini_preflight import read_attestation
from tools.llm_infra.gemini_config import inspect_settings, merged_settings
from tools.llm_infra.model_capabilities_v1 import check_context_admission, effective_capabilities, model_capability
from tools.llm_infra.token_estimate import estimate_input_tokens
from tools.story_pipeline import checks, evidence_pack, stages
from tools.story_pipeline.llm import CallLog, run_json_stage
from tools.story_pipeline.plan_review import plan_soft_errors
from tools.story_pipeline.profile import NarrativeProfile
from tools.story_pipeline.run_pipeline import routing_locked, write_json
from tools.story_pipeline.source import Chapter, Passage
from tools.story_extraction.gemini_transport_v1 import _safe_usage

REPO = Path(__file__).resolve().parents[2]
MODEL = "gemini-3.5-flash-lite"
PARENT_SHA256 = "990c55946b64d743d5e7e31cfc3b43a0a88b94104a6eb4da4fc5ac1990d255d2"
POLICY = "EXPERIMENT_A_COMPACT_CONTEXT/v1"
ORDER = ("A0_PLAN", "A0_SCRIPT", "A1_PLAN", "A1_SCRIPT")
BUDGET = {"dispatches": 4, "input_estimate": 12000, "output": 8192, "seconds": 3600,
          "temperature": 0.4, "candidate_count": 1, "retry": 0, "repair": 0, "fallback": 0, "paid_usd": 0}
# The evidence-aware base prompts already impose source support, uncertainty, speaker,
# chronology, spoiler and historical-background rules. Keep their additional unique rules once.
EXTRA_RULES = ("Current-episode source is authoritative where it differs from a Brief. "
               "M7 advisories are unverified hypotheses: verify against cited passages; never promote them "
               "to verified Story Memory. Source evidence creates no new Brief/recap event references. "
               "Preserve forbidden inferences, cutoff, chronology, attribution and uncertainty. "
               "Historical evidence is background only, never current events.")
CODE_FILES = ("tools/story_pipeline/experiment_a.py", "tools/story_pipeline/stages.py",
              "tools/story_pipeline/evidence_pack.py", "tools/story_pipeline/llm.py",
              "tools/story_pipeline/profile.py", "tools/story_pipeline/checks.py",
              "tools/story_pipeline/plan_review.py", "tools/llm_infra/model_capabilities_v1.py",
              "tools/llm_infra/token_estimate.py")


class ExperimentBlocked(RuntimeError):
    """A deliberately non-sensitive failure code, with no provider exception text."""


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def compact(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def revision() -> str:
    return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=REPO, text=True).strip()


def code_hashes() -> dict[str, str]:
    paths = [*(REPO / p for p in CODE_FILES), *sorted(stages.PROMPT_DIR.glob("*.md")),
             *sorted(stages.SCHEMA_DIR.glob("*.json"))]
    return {str(p.relative_to(REPO)).replace("\\", "/"): digest(p.read_bytes()) for p in paths}


def context_parts(parts: list[tuple[str, str]]) -> list[dict[str, Any]]:
    """Disjoint UTF-8 components; fractional estimates sum to the unrounded byte proxy."""
    total = sum(len(text.encode("utf-8")) for _, text in parts)
    return [{"component": name, "characters": len(text), "utf8_bytes": len(text.encode("utf-8")),
             "estimated_tokens": len(text.encode("utf-8")) / 3,
             "input_percent": 100 * len(text.encode("utf-8")) / total if total else 0}
            for name, text in parts]


def compile_request(arm: str, stage: str, inputs: dict, plan: dict | None = None,
                    *, optimized: bool = True) -> dict:
    """Full frozen-pack delivery: no evidence removed, all text byte-identical, once.

    This is an explicit experiment-only policy, not a new production selection default.
    """
    if arm not in ("A0", "A1") or stage not in ("plan", "script") or (stage == "script" and plan is None):
        raise ExperimentBlocked("INVALID_STAGE")
    profile = NarrativeProfile(**inputs["profile"])
    briefs = inputs["briefs"]
    schema = stages.load_schema("narrative_plan_v0" if stage == "plan" else "script_v0")
    enabled = arm == "A1"
    small = optimized and enabled
    dump = compact if small else stages.dump
    schema_text = dump(schema)
    if stage == "plan":
        system = stages.render("plan_evidence_system" if enabled else "plan_system",
                               min_words=profile.min_words, max_words=profile.max_words,
                               target_language_name=profile.target_language_name, schema=schema_text)
    else:
        system = stages._script_system(profile, evidence_aware=enabled)
        system = system.replace(stages.dump(schema), schema_text)
    # Only remove exact duplicate name policy when that literal text is already in system.
    profile_value = profile.to_dict()
    if small:
        if profile.name_policy in system:
            profile_value["name_policy"] = "See identical name policy in system instructions."
        profile_value["name_readings"] = {k: v for k, v in profile.name_readings.items()
                                         if k == inputs["source_language"]}
        profile_text = compact(profile_value)
    else:
        profile_text = profile.render()
    brief_text = dump(json.loads(stages.briefs_for_prompt(briefs)))
    background = stages.NO_BACKGROUND
    values = {"scope_label": "chapter 1", "profile": profile_text, "briefs": brief_text, "background": background}
    if stage == "script":
        values["plan"] = dump(plan)
    user = stages.render("plan_user" if stage == "plan" else "script_user", **values)
    parts = []
    start = system.index(schema_text)
    parts += [("system_instructions", system[:start] + system[start + len(schema_text):]),
              ("output_schema", schema_text)]
    remainder = user
    for name, text in [("profile", profile_text), ("story_brief", brief_text),
                       *(([("narrative_plan", values["plan"])]) if stage == "script" else []),
                       ("recap_memory", background)]:
        if remainder.count(text) != 1:
            raise ExperimentBlocked("AMBIGUOUS_COMPONENT")
        remainder = remainder.replace(text, "", 1)
        parts.append((name, text))
    if enabled:
        pack = inputs["evidence"]
        if evidence_pack.validate_evidence_pack(pack) or pack["story_id"] != inputs["story_id"]:
            raise ExperimentBlocked("INVALID_EVIDENCE")
        current, history = pack["current_episode"], pack["historical_context"]
        if history["passages"] or history["cutoff_chapter"] != 0 or pack["chapters"] != [1]:
            raise ExperimentBlocked("EXPERIMENT_SCOPE")
        if small:
            # Full provenance remains in immutable pack; shared source identities are serialized once.
            sources = [{k: s[k] for k in ("chapter_order", "document_id", "source_version")}
                       for s in pack["fingerprints"]["inputs"]["sources"]]
            lines = ["=== CURRENT-EPISODE SOURCE EVIDENCE (GROUNDING) ===",
                     f"story={pack['story_id']}; cutoff=1; sources={compact(sources)}"]
            lines += [f"[{p['passage_id']}] {p['text']}" for p in current["passages"]]
            lines += [f"M7 advisory_only=true; status={current['coverage_status']}; completeness is not guaranteed.",
                      compact(current["coverage_gaps"]), compact(current["coverage_errors"]),
                      "HISTORICAL CONTEXT: none; earlier-chapter cutoff=0."]
            section = "\n".join(lines)
            rules = EXTRA_RULES
        else:
            section = evidence_pack.render_evidence_prompt_section(current["passages"], history["passages"],
                                                                   current_episode=current, historical_context=history)
            rules = evidence_pack.EVIDENCE_GROUNDING_INSTRUCTIONS
        old_heading = "Story Briefs (truth boundary):"
        new_heading = "Reviewed Story Briefs (with source evidence below):"
        if old_heading in user:
            user = user.replace(old_heading, new_heading, 1)
            remainder = remainder.replace(old_heading, new_heading, 1)
        system += "\n\n" + rules
        user += "\n\n" + section
        parts.append(("additional_grounding_instructions", "\n\n" + rules))
        metadata = section
        texts = []
        for p in current["passages"]:
            # Remove exact passage payload only at its line, not coincidental text in metadata.
            rendered = f"[{p['passage_id']}] {p['text']}" if small else (
                f"[{p['source_key']} | {p['priority']} | refs: {', '.join(p['brief_refs']) or 'unmapped_coverage_gap'}] {p['text']}")
            if section.count(rendered) != 1:
                raise ExperimentBlocked("AMBIGUOUS_PASSAGE")
            metadata = metadata.replace(rendered, rendered[:-len(p["text"])] if p["text"] else rendered, 1)
            texts.append(p["text"])
        parts += [("evidence_passages", "".join(texts)), ("evidence_metadata_provenance", "\n\n" + metadata)]
    parts.append(("user_instructions_serialization", remainder))
    assert sum(len(t.encode("utf-8")) for _, t in parts) == len(system.encode("utf-8")) + len(user.encode("utf-8"))
    return {"system": system, "user": user, "components": context_parts(parts),
            "estimated_input_tokens": estimate_input_tokens(system, user),
            "evidence_keys": [p["source_key"] for p in inputs["evidence"]["current_episode"]["passages"]] if enabled else []}


def admission(request: dict, arm: str) -> dict:
    cap = model_capability("gemini", MODEL, effective_capabilities())
    decision = check_context_admission("gemini", MODEL, cap, system=request["system"], user=request["user"],
                                       reserved_output_tokens=8192, reasoning_budget_tokens=512 if arm == "A1" else 0)
    return {**decision.to_metadata(), "admitted": decision.admitted and
            estimate_input_tokens(request["system"], request["user"]) <= 12000}


def verify_inputs(inputs: dict) -> None:
    source = inputs["source_text"].encode("utf-8")
    if digest(source) != inputs["source_version"] or inputs["profile"]["min_words"] != 900 or inputs["profile"]["max_words"] != 1100:
        raise ExperimentBlocked("INVALID_FIXED_INPUTS")
    if inputs["profile"]["target_language"] != "vi" or inputs["profile"]["call_to_action"] or inputs["chapter"] != 1:
        raise ExperimentBlocked("EXPERIMENT_SCOPE")
    if evidence_pack.validate_evidence_pack(inputs["evidence"]):
        raise ExperimentBlocked("INVALID_EVIDENCE")
    sources = inputs["evidence"]["fingerprints"]["inputs"]["sources"]
    if len(sources) != 1 or sources[0]["source_version"] != inputs["source_version"]:
        raise ExperimentBlocked("SOURCE_IDENTITY")
    ch = Chapter(1, inputs["document_id"], "chapter 1", tuple(Passage(p["passage_id"], p["text"])
                 for p in inputs["passages"]), inputs["source_version"])
    for b in inputs["briefs"]:
        if stages.brief_semantic_errors(b, ch, "ja", "vi"):
            raise ExperimentBlocked("INVALID_BRIEF")
    evidence = {p["passage_id"]: p["text"] for p in inputs["passages"]}
    for p in inputs["evidence"]["current_episode"]["passages"]:
        if p["text"] != evidence.get(p["passage_id"]):
            raise ExperimentBlocked("PASSAGE_MUTATION")


def prepare(parent: Path, out: Path, credential_slot: str) -> dict:
    """Create a successor, never modify the historical parent or call a provider."""
    if routing_locked(out) or routing_locked(parent.parent):
        raise ExperimentBlocked("LOCKED_M9")
    raw = parent.read_bytes()
    old = json.loads(raw)
    base = parent.parent
    if digest(raw) != PARENT_SHA256:
        raise ExperimentBlocked("UNEXPECTED_PARENT")
    for spec in (old["brief"], old["profile"], old["source_passages"], old["source"]):
        if digest((base / spec["path"]).read_bytes()) != spec["sha256"]:
            raise ExperimentBlocked("PARENT_INPUT_HASH")
    if digest((base / old["evidence"]["path"]).read_bytes()) != old["evidence"]["file_sha256"]:
        raise ExperimentBlocked("PARENT_EVIDENCE_HASH")
    if out.exists():
        raise ExperimentBlocked("OUTPUT_EXISTS")
    data = read_json(base / old["source_passages"]["path"])
    inputs = {"source_text": (base / old["source"]["path"]).read_bytes().decode("utf-8"),
              "source_version": old["source_version"], "story_id": old["story_id"], "document_id": data["document_id"],
              "source_language": "ja", "chapter": 1, "passages": data["passages"],
              "briefs": [read_json(base / old["brief"]["path"])], "profile": read_json(base / old["profile"]["path"]),
              "evidence": read_json(base / old["evidence"]["path"])}
    verify_inputs(inputs)
    out.mkdir(parents=True)
    write_json(out / "inputs.json", inputs)
    manifest = {"version": "EXPERIMENT_A_LOCK/v1", "parent_sha256": digest(raw), "code_revision": revision(),
                "code_hashes": code_hashes(), "inputs_sha256": digest((out / "inputs.json").read_bytes()),
                "context_policy": POLICY, "model": MODEL, "budget": BUDGET,
                "credential_slot": credential_slot, "pool_revision": "1", "order": list(ORDER),
                "evidence_pack_sha256": inputs["evidence"]["fingerprints"]["pack_sha256"],
                "brief_sha256": old["brief"]["sha256"], "brief_owner_approved": False,
                "engineering_status": "ADAPTER_IMPLEMENTED_ACTUAL_REQUEST_ADMISSION_REQUIRED",
                "live_status": "BLOCKED_OWNER_APPROVAL_ENTITLEMENT_AND_REVISION_DISPOSITION",
                "evidence_delivery": "Every frozen pack passage; no optional context pruning. Owner approves this explicit experiment configuration.",
                "authorization": "Separate manifest-hash-bound owner record required; this file grants no dispatches.",
                "writer_dependency": "Exact validated Plan from same arm; raw response and canonical JSON hashes bound before dispatch.",
                "outputs": "outputs"}
    manifest["output_directory"] = str((out / "outputs").resolve())
    write_json(out / "EXPERIMENT_A_MANIFEST.json", manifest)
    return manifest


def load_lock(path: Path, expected: str) -> tuple[dict, dict]:
    if routing_locked(path.parent):
        raise ExperimentBlocked("LOCKED_M9")
    if digest(path.read_bytes()) != expected:
        raise ExperimentBlocked("MANIFEST_HASH")
    lock = read_json(path)
    if (lock.get("version") != "EXPERIMENT_A_LOCK/v1" or lock.get("budget") != BUDGET or lock.get("model") != MODEL
            or lock.get("context_policy") != POLICY or lock.get("order") != list(ORDER)
            or lock.get("code_revision") != revision() or lock.get("code_hashes") != code_hashes()
            or lock.get("outputs") != "outputs"
            or lock.get("output_directory") != str((path.parent / "outputs").resolve())
            or not re.fullmatch(r"gemini_slot_[1-9][0-9]*", lock.get("credential_slot", ""))):
        raise ExperimentBlocked("LOCK_CONFIG_OR_REVISION")
    if subprocess.check_output(["git", "status", "--porcelain", "--untracked-files=no"], cwd=REPO):
        raise ExperimentBlocked("DIRTY_EXECUTION_CODE")
    raw = (path.parent / "inputs.json").read_bytes()
    if digest(raw) != lock["inputs_sha256"]:
        raise ExperimentBlocked("INPUT_HASH")
    inputs = json.loads(raw)
    verify_inputs(inputs)
    if lock["evidence_pack_sha256"] != inputs["evidence"]["fingerprints"]["pack_sha256"]:
        raise ExperimentBlocked("EVIDENCE_HASH")
    return lock, inputs


def check_validity(expiries: dict[str, float], deadline: float, now: float) -> None:
    """Neither a standing declaration nor a later start extends the reviewed records."""
    if set(expiries) != {"authorization", "entitlement"}:
        raise ExperimentBlocked("INVALID_APPROVAL_VALIDITY")
    for expiry in expiries.values():
        if type(expiry) not in (int, float) or not math.isfinite(expiry) or expiry <= now:
            raise ExperimentBlocked("EXPIRED_APPROVAL")
        if expiry < deadline:
            raise ExperimentBlocked("INSUFFICIENT_APPROVAL_WINDOW")


def live_credentials(lock: dict, manifest_sha: str, authorization: Path, entitlement: Path,
                     dotenv: Path, attestation: Path, *, now: float) -> tuple[str, str, dict[str, float]]:
    """Check explicit owner/provider evidence declarations; never upgrade UNKNOWN ourselves."""
    auth, free = read_json(authorization), read_json(entitlement)
    expiries = {"authorization": auth.get("expires_at", 0), "entitlement": free.get("expires_at", 0)}
    check_validity(expiries, now + BUDGET["seconds"], now)
    if (auth.get("manifest_sha256") != manifest_sha or auth.get("code_revision") != lock["code_revision"]
            or auth.get("owner_approved") is not True or auth.get("brief_approved") is not True
            or auth.get("accept_incomplete_check") is not True or auth.get("revision_approved") is not True
            or auth.get("budget") != BUDGET or auth.get("context_policy") != POLICY):
        raise ExperimentBlocked("OWNER_APPROVAL")
    if (free.get("model") != MODEL or free.get("free_tier") is not True or free.get("billing_disabled") is not True
            or free.get("model_available") is not True or free.get("non_inference") is not True
            or free.get("authority") != "owner_review_of_provider_evidence"
            or free.get("credential_slot") != lock["credential_slot"] or free.get("pool_revision") != lock["pool_revision"]):
        raise ExperimentBlocked("UNVERIFIED_ENTITLEMENT")
    evidence = entitlement.parent / free.get("evidence_file", "")
    if not evidence.is_file() or digest(evidence.read_bytes()) != free.get("evidence_sha256"):
        raise ExperimentBlocked("MISSING_PROVIDER_EVIDENCE")
    entry = read_attestation(attestation, datetime.fromtimestamp(now, timezone.utc).date())
    if any(entry[k] != "active" for k in ("credential_access", "free_tier", "operator_eligibility")):
        raise ExperimentBlocked("OWNER_ATTESTATION")
    local = merged_settings(dotenv, {})
    if any(value != local.get(name) for name, value in os.environ.items()
           if name.startswith(("GEMINI_API_KEY_", "GEMINI_PROJECT_LABEL_", "GEMINI_PROJECT_BILLING_"))
           or name == "GEMINI_KEYS_FREE_TIER_CONFIRMED"):
        raise ExperimentBlocked("PROCESS_CREDENTIAL_OVERRIDE")
    settings = {**local, **os.environ}
    if any(settings.get(k) for k in ("GOOGLE_GENAI_USE_VERTEXAI", "GOOGLE_GEMINI_BASE_URL", "GOOGLE_VERTEX_BASE_URL")):
        raise ExperimentBlocked("ENDPOINT_OVERRIDE")
    if entry["pool_revision"] != lock["pool_revision"] or settings.get("GEMINI_DEV_POOL_REVISION", "1") != lock["pool_revision"]:
        raise ExperimentBlocked("POOL_REVISION")
    config = inspect_settings(settings, model=MODEL)
    config.policy.check_models((MODEL,))
    slots = [s for s in config.policy.eligible_credentials(config.credentials) if s.slot_id == lock["credential_slot"]]
    if len(slots) != 1:
        raise ExperimentBlocked("PINNED_CREDENTIAL_UNAVAILABLE")
    # Read only: do not bypass known cooldown/circuit state or migrate/purge the shared ledger.
    state = Path(settings.get("LLM_QUOTA_STATE_PATH") or dotenv.parent / ".local/llm_quota_state.sqlite3")
    if state.exists():
        with closing(sqlite3.connect(state.resolve().as_uri() + "?mode=ro", uri=True)) as db:
            if db.execute("PRAGMA user_version").fetchone()[0] not in (1, 2):
                raise ExperimentBlocked("UNKNOWN_QUOTA_STATE")
            row = db.execute("SELECT blocked_until FROM quota WHERE provider=? AND model=? AND project_alias=?",
                             ("gemini", MODEL, slots[0].group_id)).fetchone()
            if row and row[0] > now:
                raise ExperimentBlocked("LOCAL_QUOTA_BLOCK")
            if db.execute("SELECT 1 FROM sqlite_master WHERE name='circuit_breakers'").fetchone():
                row = db.execute("SELECT state FROM circuit_breakers WHERE provider=? AND model=? AND scope=?",
                                 ("gemini", MODEL, slots[0].group_id)).fetchone()
                if row and row[0] != "CLOSED":
                    raise ExperimentBlocked("LOCAL_CIRCUIT_BLOCK")
    return slots[0].slot_id, slots[0]._api_key, expiries


def sdk_once(secret: str, request: dict, remaining: float, *, before_dispatch=None) -> dict:
    """One SDK HTTP attempt, no router/key pool/fallback; deadline bounds HTTP timeout."""
    from google import genai
    from google.genai import types
    client = genai.Client(api_key=secret, http_options=types.HttpOptions(
        timeout=max(1, int(remaining * 1000)), client_args={"follow_redirects": False},
        retry_options=types.HttpRetryOptions(attempts=1)))
    try:
        if before_dispatch is not None:
            remaining = before_dispatch()
        response = client.models.generate_content(model=MODEL, contents=request["user"],
            config=types.GenerateContentConfig(system_instruction=request["system"], temperature=0.4,
                candidate_count=1, max_output_tokens=8192, response_mime_type="application/json",
                http_options=types.HttpOptions(timeout=max(1, int(remaining * 1000)))))
        candidates = getattr(response, "candidates", None) or []
        finish = str(getattr(candidates[0], "finish_reason", "")) if len(candidates) == 1 else ""
        return {"raw_content": response.text, "usage_metadata": _safe_usage(response),
                "model_reported": getattr(response, "model_version", None), "candidate_count": len(candidates),
                "finish_reason": finish}
    finally:
        client.close()


class FourDispatches:
    """One non-resumable execution. RESERVED attempts survive crashes and cannot be refunded."""

    def __init__(self, directory: Path, credential_id: str, *, clock=time.monotonic,
                 wall_clock=time.time, expiries: dict[str, float] | None = None):
        self.directory, self.credential_id, self.clock = directory, credential_id, clock
        self.wall_clock, self.expiries = wall_clock, deepcopy(expiries)
        directory.mkdir(parents=True, exist_ok=True)
        self.state_path = directory / "state.json"
        # Exclusive permanent claim prevents concurrent or resumed runs from resetting the budget.
        with (directory / "execution.claim").open("x", encoding="utf-8") as claim:
            claim.write("one-shot; inspect state.json; never rerun this output directory\n")
            claim.flush()
            os.fsync(claim.fileno())
        self.started = clock()
        self.started_unix = wall_clock()
        self.deadline_unix = self.started_unix + BUDGET["seconds"]
        self.state = {"status": "RUNNING", "started_at": self.started, "deadline": self.started + BUDGET["seconds"],
                      "clock": "monotonic", "started_utc": datetime.now(timezone.utc).isoformat(),
                      "deadline_unix": self.deadline_unix, "approval_expiries": self.expiries,
                      "credential_id": credential_id, "attempts": []}
        write_json(self.state_path, self.state)

    def remaining_window(self) -> float:
        # A backwards wall-clock adjustment must not replenish authorization time.
        elapsed = self.clock() - self.started
        now = max(self.wall_clock(), self.started_unix + elapsed)
        if self.expiries is not None:
            check_validity(self.expiries, self.deadline_unix, now)
        remaining = min(BUDGET["seconds"] - elapsed, self.deadline_unix - now)
        if remaining <= 0:
            raise ExperimentBlocked("EXECUTION_EXPIRED")
        return remaining

    def dispatch(self, request: dict, credential_id: str, send) -> dict:
        persisted = read_json(self.state_path)
        if persisted != self.state or self.state["status"] != "RUNNING":
            raise ExperimentBlocked("EXECUTION_STATE")
        count = len(self.state["attempts"])
        if count >= 4:
            raise ExperimentBlocked("DISPATCH_LIMIT")
        if credential_id != self.credential_id:
            raise ExperimentBlocked("CREDENTIAL_SWITCH")
        self.remaining_window()
        if request["id"] != ORDER[count] or request["generation"] != BUDGET or request["model"] != MODEL:
            raise ExperimentBlocked("REQUEST_ORDER_OR_BUDGET")
        decision = admission(request, request["id"][:2])
        if not decision["admitted"]:
            guard = decision["limits"]["context_tokens"] or decision["limits"]["unknown_context_guard"]
            overflow = {"context": max(0, decision["estimated_total_tokens"] - guard),
                        "experiment_input": max(0, decision["estimated_input_tokens"] - BUDGET["input_estimate"])}
            if decision["applicable_limit"] is not None:
                value = decision["reserved_output_tokens"] if decision["constraint"] == "max_output_tokens" else (
                    decision["estimated_input_tokens"] if decision["constraint"] == "max_input_tokens" else decision["estimated_total_tokens"])
                overflow["application_constraint"] = max(0, value - decision["applicable_limit"])
            components = request["components"]
            if sum(c["utf8_bytes"] for c in components) != sum(len(request[k].encode("utf-8")) for k in ("system", "user")):
                components = context_parts([(k + "_instructions", request[k]) for k in ("system", "user")])
            diagnostic = {"status": "REJECTED_ADMISSION_NOT_DISPATCHED", "arm": request["id"][:2],
                "stage": request["id"].split("_", 1)[1], "reason": "CONTEXT_OR_INPUT_BUDGET",
                "rejection_reasons": ([decision["constraint"]] if decision["constraint"] else []) +
                    (["experiment_input_budget"] if overflow["experiment_input"] else []),
                "estimated_input_tokens": decision["estimated_input_tokens"],
                "output_reservation": decision["reserved_output_tokens"], "safety_margin": decision["reasoning_budget_tokens"],
                "total_admission_estimate": decision["estimated_total_tokens"], "application_context_guard": guard,
                "experiment_input_budget": BUDGET["input_estimate"], "overflow_tokens": overflow,
                "overflow_amount": max(overflow.values()), "components": components,
                "plan_sha256": request["plan_sha256"], "parent_response_sha256": request["parent_response_sha256"],
                "evidence_pack_sha256": request.get("evidence_pack_sha256"), "admission": decision,
                "physical_dispatches_already_consumed": sum(a["physical_dispatches"] for a in self.state["attempts"]),
                "physical_dispatches_consumed": 0}
            path = self.directory / (request["id"] + ".admission-rejected.json")
            write_json(path, diagnostic)
            self.state.update(status="FAILED", error_code="CONTEXT_OR_INPUT_BUDGET",
                              rejected_admission={"path": path.name, "sha256": digest(path.read_bytes())})
            write_json(self.state_path, self.state)
            raise ExperimentBlocked("CONTEXT_OR_INPUT_BUDGET")
        body = {k: request[k] for k in ("id", "model", "generation", "system", "user", "plan_sha256", "parent_response_sha256")}
        request_path = self.directory / (request["id"] + ".request.json")
        write_json(request_path, body)
        # Bind actual written payload bytes, not an assumed SDK wire serialization.
        payload_sha = digest(request_path.read_bytes())
        attempt = {"id": request["id"], "status": "RESERVED", "physical_dispatches": 0, "payload_sha256": payload_sha,
                   "plan_sha256": request["plan_sha256"], "parent_response_sha256": request["parent_response_sha256"],
                   "admission": decision, "credential_id": credential_id, "reserved_at": self.clock()}
        self.state["attempts"].append(attempt)
        write_json(self.state_path, self.state)
        start = time.monotonic()
        dispatched = False
        def before_dispatch():
            nonlocal dispatched
            dispatched = False
            available = self.remaining_window()
            dispatched = True
            return available
        try:
            self.remaining_window()
            attempt["physical_dispatches"] = 1
            write_json(self.state_path, self.state)
            remaining = before_dispatch()
            result = send({**request, "before_dispatch": before_dispatch}, remaining)
            write_json(self.directory / (request["id"] + ".response.json"), result)
            attempt.update(status="RESPONDED", response_sha256=digest((self.directory / (request["id"] + ".response.json")).read_bytes()),
                           latency_seconds=time.monotonic() - start)
            if result.get("candidate_count") != 1 or str(result.get("finish_reason", "")).upper().split(".")[-1] != "STOP":
                raise ExperimentBlocked("PROVIDER_OUTPUT_CONTRACT")
            reported = result.get("model_reported")
            if reported and reported.removeprefix("models/") != MODEL and not reported.removeprefix("models/").startswith(MODEL + "-"):
                raise ExperimentBlocked("MODEL_SWITCH")
            self.remaining_window()
        except Exception as error:
            if not dispatched:
                attempt["physical_dispatches"] = 0
            attempt.update(status="FAILED", error_code=str(error) if isinstance(error, ExperimentBlocked) else "PROVIDER_FAILURE",
                           latency_seconds=time.monotonic() - start)
            self.state["status"] = "FAILED"
            write_json(self.state_path, self.state)
            raise ExperimentBlocked(attempt["error_code"]) from None
        write_json(self.state_path, self.state)
        return result


def execute(inputs: dict, directory: Path, credential_id: str, send, *, clock=time.monotonic,
            wall_clock=time.time, expiries: dict[str, float] | None = None, provenance: dict | None = None) -> dict:
    """Existing validators, exactly Plan/Writer per arm, with no orchestration side stages."""
    verify_inputs(inputs)
    journal = FourDispatches(directory, credential_id, clock=clock, wall_clock=wall_clock, expiries=expiries)
    journal.state["provenance"] = provenance or {"mode": "offline_injected_transport"}
    write_json(journal.state_path, journal.state)
    try:
        journal.remaining_window()
        for arm in ("A0", "A1"):
            plan, parent_response = None, None
            profile = NarrativeProfile(**inputs["profile"])
            for stage in ("plan", "script"):
                compiled = compile_request(arm, stage, inputs, plan)
                request = {**compiled, "id": arm + "_" + stage.upper(), "model": MODEL, "generation": BUDGET,
                           "evidence_pack_sha256": inputs["evidence"]["fingerprints"]["pack_sha256"],
                           "plan_sha256": digest(compact(plan).encode("utf-8")) if plan else None,
                           "parent_response_sha256": parent_response}
                class Adapter:
                    name = "experiment-a-pinned"

                    def complete(self, **kwargs):
                        if kwargs["system"] != request["system"] or kwargs["user"] != request["user"]:
                            raise ExperimentBlocked("PAYLOAD_CHANGED")
                        return journal.dispatch(request, credential_id, send)

                log = CallLog()
                common = {"system": request["system"], "user": request["user"], "max_repairs": 0, "log": log}
                if stage == "plan":
                    obj = run_json_stage(Adapter(), stage="plan", schema=stages.load_schema("narrative_plan_v0"),
                        semantic_check=lambda p: stages.plan_semantic_errors(p, inputs["briefs"], profile),
                        soft_check=plan_soft_errors, **common)
                else:
                    obj = run_json_stage(Adapter(), stage="script", schema=stages.load_schema("script_v0"),
                        semantic_check=lambda s: stages.script_structure_errors(s, plan),
                        soft_check=lambda s: stages.script_soft_errors(s, profile), **common)
                if any(row["errors"] for row in log.entries) or (stage == "script" and not 900 <= len(checks.script_text(obj).split()) <= 1100):
                    raise ExperimentBlocked("VALIDATION_FAILED")
                write_json(directory / (request["id"] + ".validated.json"), obj)
                if stage == "plan":
                    plan = obj
                    parent_response = journal.state["attempts"][-1]["response_sha256"]
        journal.state["status"] = "COMPLETED_RESEARCH_DRAFTS_NOT_PRODUCTION_APPROVED"
        write_json(journal.state_path, journal.state)
    except Exception as error:
        journal.state.update(status="FAILED", error_code=str(error) if isinstance(error, ExperimentBlocked) else "VALIDATION_OR_LOCAL_FAILURE")
        write_json(journal.state_path, journal.state)
        raise ExperimentBlocked(journal.state["error_code"]) from None
    return journal.state


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    prep = sub.add_parser("prepare")
    prep.add_argument("--parent", type=Path, required=True)
    prep.add_argument("--out", type=Path, required=True)
    prep.add_argument("--credential-slot", required=True)
    run = sub.add_parser("run")
    for key in ("manifest", "authorization", "entitlement", "dotenv", "attestation"):
        run.add_argument("--" + key, type=Path, required=True)
    run.add_argument("--manifest-sha256", required=True)
    args = parser.parse_args(argv)
    try:
        if args.command == "prepare":
            prepare(args.parent, args.out, args.credential_slot)
            print("PREPARED_OFFLINE; live authorization remains blocked")
        else:
            lock, inputs = load_lock(args.manifest, args.manifest_sha256)
            slot, secret, expiries = live_credentials(lock, args.manifest_sha256, args.authorization, args.entitlement,
                                             args.dotenv, args.attestation, now=time.time())
            # Closure retains one credential. It is never part of any request or persisted identity.
            def send(request, remaining):
                result = sdk_once(secret, request, remaining, before_dispatch=request["before_dispatch"])
                if secret in compact(result):
                    raise ExperimentBlocked("SECRET_IN_PROVIDER_RESPONSE")
                return result
            execute(inputs, args.manifest.parent / lock["outputs"], slot, send, expiries=expiries, provenance={
                "manifest_sha256": args.manifest_sha256, "code_revision": lock["code_revision"],
                "inputs_sha256": lock["inputs_sha256"], "evidence_pack_sha256": lock["evidence_pack_sha256"],
                "context_policy": POLICY, "authorization_sha256": digest(args.authorization.read_bytes()),
                "entitlement_record_sha256": digest(args.entitlement.read_bytes())})
            print("COMPLETED_RESEARCH_DRAFTS_NOT_PRODUCTION_APPROVED")
        return 0
    except Exception as error:
        print("BLOCKED: " + (str(error) if isinstance(error, ExperimentBlocked) else type(error).__name__))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
