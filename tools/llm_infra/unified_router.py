"""Select eligible free providers without changing pipeline validation."""
from copy import copy
import re
import time

from tools.llm_infra.model_capabilities_v1 import CAPABILITIES, check_context_admission, model_capability
from tools.llm_infra.pipeline_clients import (
    JSON_PROMPT, ProviderAdapter, ProviderFailure, normalized_record, transport_budget,
)
from tools.llm_infra.quota_state import QuotaStateStore
from tools.llm_infra.resilience import (
    ResilienceBudget, ResilienceBudgetExhausted, active_resilience_budget,
    dispatch_context_scope, resilience_budget_scope,
)
from tools.llm_infra.telemetry import record_event


MAX_PROVIDER_CALLS = 12
_TRANSIENT = frozenset({"SERVER_FAILURE", "TRANSPORT_FAILURE", "TIMEOUT", "NETWORK_FAILURE"})
_FALLBACK = _TRANSIENT | {"QUOTA_EXHAUSTED", "MODEL_UNAVAILABLE", "CIRCUIT_OPEN",
                          "LOCAL_RPM_LIMIT", "LOCAL_TPM_LIMIT", "LOCAL_RPD_LIMIT"}
_LEGACY_CODE = re.compile(r"transport failed(?: safely)?: ([A-Z_]+)", re.IGNORECASE)


def request_stage(request_id):
    return request_id.split(":", 1)[0]


class _TelemetryClient:
    run_id = None

    def for_run(self, run_id):
        bound = copy(self)
        bound.run_id = run_id
        return bound

    def _record(self, request_id, stage, *, provider=None, model=None, outcome, code=None, record=None,
                estimated=None, skips=(), elapsed=None):
        record = record or {}
        tokens = record.get("usage") or {}
        cost = record.get("cost_reported")
        if any(value is not None for value in tokens.values()):
            source = "reported"
        elif estimated is not None:
            source = "estimated"
            tokens = dict(zip(("input_tokens", "output_tokens"), estimated))
        else:
            source = "unknown"
        record_event(self.telemetry, run_id=self.run_id, stage=stage, request_id=request_id,
                     provider=provider, model_requested=record.get("model_requested", model),
                     model_reported=record.get("model_reported"), outcome=outcome, error_code=code,
                     **tokens, tokens_source=source, latency_ms=record.get("latency_ms", elapsed),
                     quota_scope=record.get("quota_scope"), quota_remaining=record.get("quota_remaining"),
                     cost_reported=cost, cost_source="reported" if cost is not None else "unknown",
                     routing_policy_sha256=self.policy_hash, skip_reasons=skips)


class ObservedGeminiClient(_TelemetryClient):
    """Preserve the legacy Gemini model chain, request settings and exception behavior."""
    provider = "gemini"
    policy_hash = None

    def __init__(self, client, telemetry):
        self.client = client
        self.name = client.name
        self.telemetry = telemetry

    @property
    def resilience_store(self):
        return getattr(self.client, "resilience_store", None)

    @property
    def resilience_clock(self):
        return getattr(self.client, "resilience_clock", time.time)

    @property
    def resilience_limits(self):
        return getattr(self.client, "resilience_limits", None)

    def complete(self, *, system, user, request_id):
        stage = request_stage(request_id)
        start = time.monotonic()
        try:
            record = normalized_record("gemini", self.client.complete(system=system, user=user, request_id=request_id))
        except Exception as error:
            match = _LEGACY_CODE.search(str(error))
            self._record(request_id, stage, provider="gemini", model=getattr(self.client, "model", None),
                         outcome="FAILED", code=match[1] if match else "PROVIDER_FAILURE",
                         elapsed=round(1000 * (time.monotonic() - start)))
            raise
        self._record(request_id, stage, provider="gemini", outcome="SUCCESS", record=record)
        return record


class UnifiedLLMClient(_TelemetryClient):
    def __init__(self, policy, adapters, capabilities=CAPABILITIES, telemetry=None,
                 stage_resolver=request_stage, *, provider="auto", resilience_limits=None):
        self.policy = policy
        self.adapters = adapters
        self.capabilities = capabilities
        self.telemetry = telemetry
        self.stage_resolver = stage_resolver
        self.provider = provider
        self.policy_hash = policy.sha256
        self.name = "auto" if provider == "auto" else adapters[provider].name
        self.resilience_limits = resilience_limits

    @property
    def resilience_store(self):
        for adapter in self.adapters.values():
            store = getattr(adapter, "store", None)
            if isinstance(store, QuotaStateStore):
                return store
        return None

    @property
    def resilience_clock(self):
        for adapter in self.adapters.values():
            clock = getattr(adapter, "clock", None)
            if callable(clock) and isinstance(getattr(adapter, "store", None), QuotaStateStore):
                return clock
        return time.time

    def candidates(self, tier):
        seen = set()
        for provider, selector in tier.selectors():
            adapter = self.adapters.get(provider)
            models = (adapter.models or ("*",)) if selector == "*" and adapter else (selector,)
            for model in models:
                if (provider, model) not in seen:
                    seen.add((provider, model))
                    yield provider, model, adapter

    def eligibility(self, provider, model, adapter, tier, system="", user=""):
        if adapter is None:
            return "NOT_CONFIGURED", None, None, None
        capability = model_capability(provider, model, self.capabilities)
        if capability is None or not adapter.allows(model):
            return "MODEL_NOT_FREE_TIER", None, None, None
        extra = JSON_PROMPT if capability.json_mode == "prompt" else ""
        admission = check_context_admission(
            provider, model, capability,
            system=system, user=user, extra=extra,
            reserved_output_tokens=tier.max_output_tokens,
        )
        estimated = (admission.estimated_input_tokens, tier.max_output_tokens)
        if not admission.admitted:
            return admission.code, None, estimated, admission
        if capability.json_mode not in {"native", "prompt"}:
            return "JSON_UNSUPPORTED", None, estimated, None
        reason, resume = adapter.availability(model, system, user)
        return reason, resume, estimated, admission

    def complete(self, *, system, user, request_id):
        with transport_budget(), resilience_budget_scope(None if active_resilience_budget() else ResilienceBudget()):
            return self._complete(system, user, request_id)

    def _complete(self, system, user, request_id):
        stage = self.stage_resolver(request_id)
        tier = self.policy.tier_for(stage)
        budget = active_resilience_budget()
        candidate_list = list(self.candidates(tier))
        skips, resumes, fallback, rejections = [], [], [], []
        blocked_providers: set[str] = set()
        calls = quota_count = 0
        for index, (provider, model, adapter) in enumerate(candidate_list):
            if provider in blocked_providers:
                continue
            reason, resume, estimated, admission = self.eligibility(provider, model, adapter, tier, system, user)
            if reason is None and calls >= MAX_PROVIDER_CALLS:
                reason = "DISPATCH_LIMIT"
            if reason is None:
                if budget is not None:
                    try:
                        budget.consume_candidate()
                    except ResilienceBudgetExhausted as exc:
                        raise ProviderFailure(exc.code, metadata={"budget": exc.snapshot}) from None
                calls += 1
                start = time.monotonic()
                try:
                    kwargs = dict(system=system, user=user, request_id=request_id, model=model,
                                  max_output_tokens=tier.max_output_tokens)
                    if isinstance(adapter, ProviderAdapter):
                        kwargs["capabilities"] = self.capabilities
                    with dispatch_context_scope(run_id=self.run_id, stage=stage, request_id=request_id,
                                                candidate_index=index):
                        record = adapter.complete(**kwargs)
                except ProviderFailure as error:
                    reason, resume = error.code, error.resume_after
                    # A failed transport has no trustworthy usage. The estimates on
                    # skipped requests describe the preflight decision instead.
                    self._record(request_id, stage, provider=provider, model=model, outcome="FAILED",
                                 code=reason, record=error.metadata, skips=skips,
                                 elapsed=round(1000 * (time.monotonic() - start)))
                    if reason not in _FALLBACK:
                        raise
                    if not tier.same_provider_fallback:
                        blocked_providers.add(provider)
                    remaining = candidate_list[index + 1:]
                    has_authorized_next = any(
                        (cand_provider == provider and tier.same_provider_fallback)
                        or (cand_provider != provider and tier.cross_provider_fallback
                            and cand_provider not in blocked_providers)
                        for cand_provider, _, _ in remaining
                    )
                    if not has_authorized_next and not fallback:
                        raise
                    fb_entry = {"provider": provider, "model": model, "code": reason}
                    if type(getattr(error, "attempts", None)) is int and error.attempts >= 1:
                        fb_entry["attempts"] = error.attempts
                    fallback.append(fb_entry)
                else:
                    self._record(request_id, stage, provider=provider, model=model, outcome="SUCCESS",
                                 record=record, estimated=estimated, skips=skips)
                    return record | {"fallback_from": fallback}
            else:
                if reason == "REQUEST_TOO_LARGE" and admission is not None:
                    rejections.append(admission)
                self._record(request_id, stage, provider=provider, model=model, outcome="SKIPPED",
                             code=reason, estimated=estimated, skips=[f"{provider}:{reason}"])
            skips.append(f"{provider}:{reason}")
            if reason == "QUOTA_EXHAUSTED":
                quota_count += 1
                if resume is not None:
                    resumes.append(resume)
        if skips and quota_count == len(skips):
            raise ProviderFailure("QUOTA_EXHAUSTED", min(resumes, default=None))
        # Keep quota messages mixed with other failures from matching QUOTA_PATTERN.
        public = ", ".join(reason.replace("QUOTA_EXHAUSTED", "TEMPORARILY_BLOCKED") for reason in skips)
        detail = ""
        if rejections:
            detail = "; " + "; ".join(item.format_rejection(has_eligible_fallback=False) for item in rejections)
        raise RuntimeError(f"NO_ELIGIBLE_PROVIDER ({public or 'no candidates'}{detail})")
