"""Pipeline adapters over the existing free-only provider routers."""
from contextlib import contextmanager
from contextvars import ContextVar
from functools import partial
import time
from uuid import uuid4

from tools.llm_infra.cloudflare_config import CREDENTIAL_PATTERN, inspect_cloudflare_settings
from tools.llm_infra.cloudflare_router import CloudflareRouter, CloudflareTransportError
from tools.llm_infra.cloudflare_transport import CloudflareClient, CloudflareHTTPError
from tools.llm_infra.gemini_config import inspect_settings
from tools.llm_infra.gemini_router import GeminiRouter
from tools.llm_infra.groq_config import GROQ_KEY_PATTERN, inspect_groq_settings
from tools.llm_infra.groq_router import GroqRouter, GroqTransportError
from tools.llm_infra.groq_transport import GroqClient
from tools.llm_infra.model_capabilities_v1 import CAPABILITIES, check_context_admission, model_capability
from tools.llm_infra.neuron_ledger import estimate_prompt_neurons
from tools.llm_infra.openrouter_config import OPENROUTER_KEY_PATTERN, inspect_openrouter_settings
from tools.llm_infra.openrouter_router import OpenRouterRouter, OpenRouterTransportError
from tools.llm_infra.openrouter_transport import OpenRouterClient, OpenRouterHTTPError
from tools.llm_infra.resilience import (
    CircuitBreaker, CircuitDecision, ProactiveRateLimiter, ResilienceBudgetExhausted,
    active_dispatch_context, active_resilience_budget, dispatch_context_scope,
)
from tools.llm_infra.routing_policy import DEFAULT_OUTPUT_TOKENS
from tools.llm_infra.telemetry import public_counters, usage_counts
from tools.llm_infra.token_estimate import estimate_input_tokens
from tools.story_extraction.gemini_errors_v1 import classify_error as classify_gemini_error
from tools.story_extraction.gemini_key_pool_v1 import GeminiConfigError, GeminiKeyPool, _KEY_PATTERN
from tools.story_extraction.gemini_transport_v1 import GeminiTransportError, _utc_iso, official_client_factory


JSON_PROMPT = "\nReply with one JSON object only."
MAX_TRANSPORT_CALLS = 24
_TRANSPORT_ERRORS = (GroqTransportError, OpenRouterTransportError, CloudflareTransportError, GeminiTransportError)
_ERROR_CODES = frozenset({
    "ACCOUNT_BLOCKED", "AUTH_FAILURE", "CIRCUIT_OPEN", "EDGE_BLOCKED", "FORBIDDEN",
    "LOCAL_RPM_LIMIT", "LOCAL_RPD_LIMIT", "LOCAL_TPM_LIMIT", "MALFORMED_RESPONSE",
    "MODEL_NOT_FREE", "MODEL_REQUIRES_PAID", "MODEL_UNAVAILABLE", "NETWORK_FAILURE",
    "NO_USABLE_CREDENTIAL", "PAID_USAGE_DETECTED", "PAYMENT_REQUIRED", "POOL_EXHAUSTED",
    "REQUEST_FAILURE", "REQUEST_TOO_LARGE", "RESILIENCE_BUDGET_EXHAUSTED",
    "SERVER_FAILURE", "TIMEOUT", "TRANSPORT_FAILURE",
})
_QUOTA_SCOPES = {"gemini": "project_model", "groq": "organization_model",
                 "openrouter": "account", "cloudflare": "account_neurons"}
_INSPECTORS = {"groq": inspect_groq_settings, "openrouter": inspect_openrouter_settings,
               "cloudflare": inspect_cloudflare_settings}
_BUDGET = ContextVar("pipeline_transport_budget", default=None)
_COUNTERS = ContextVar("pipeline_public_counters", default=None)


class _DispatchLimit(BaseException):
    """Leave provider retry loops immediately when the shared dispatch budget is spent."""


class _LocalCircuitOpen(BaseException):
    """Leave provider retry loops immediately when a circuit is open or a HALF_OPEN probe reopens it."""

    def __init__(self, decision: CircuitDecision):
        self.decision = decision
        super().__init__("CIRCUIT_OPEN")


class _LocalRateLimited(BaseException):
    """Leave provider retry loops immediately when local proactive rate admission blocks dispatch."""

    def __init__(self, decision):
        self.decision = decision
        super().__init__(decision.reason or "QUOTA_EXHAUSTED")


class _BudgetStop(BaseException):
    """Leave provider retry loops immediately when the shared ResilienceBudget is exhausted."""

    def __init__(self, error: ResilienceBudgetExhausted):
        self.error = error
        super().__init__(str(error))


class ProviderFailure(RuntimeError):
    def __init__(self, code, resume_after=None, *, metadata=None, attempts=None):
        self.code = code
        self.resume_after = resume_after
        self.metadata = metadata
        self.attempts = attempts if type(attempts) is int and attempts >= 0 else None
        suffix = f". Quota resumes at {_utc_iso(resume_after)}" if resume_after is not None else ""
        super().__init__(code + suffix)


@contextmanager
def transport_budget():
    token = _BUDGET.set([MAX_TRANSPORT_CALLS])
    try:
        yield
    finally:
        _BUDGET.reset(token)


def configured_secrets(settings):
    patterns = (_KEY_PATTERN, GROQ_KEY_PATTERN, OPENROUTER_KEY_PATTERN, CREDENTIAL_PATTERN)
    return tuple(value.strip() for name, value in settings.items()
                 if value.strip() and any(pattern.fullmatch(name) for pattern in patterns))


def _classify_physical_error(provider, exc):
    if isinstance(exc, TimeoutError):
        return "TIMEOUT"
    if isinstance(exc, ConnectionError):
        return "NETWORK_FAILURE"
    if provider == "gemini":
        return classify_gemini_error(exc).value
    status = getattr(exc, "status", None)
    if status is None:
        return "TIMEOUT" if "timeout" in str(exc).lower() else "NETWORK_FAILURE"
    if status == 429:
        return "RATE_LIMIT"
    if status == 408:
        return "TIMEOUT"
    if status >= 500:
        return "SERVER_FAILURE"
    if status == 401:
        return "AUTH_FAILURE"
    if status == 403:
        return "FORBIDDEN"
    if status == 402:
        return "PAYMENT_REQUIRED"
    if 400 <= status < 500:
        return "REQUEST_FAILURE"
    return str(getattr(exc, "kind", None) or getattr(exc, "code", None) or "TRANSPORT_FAILURE")


def _reported_total_tokens(response):
    usage = getattr(response, "usage_metadata", None)
    if usage is None and isinstance(getattr(response, "body", None), dict):
        body = response.body
        usage = body.get("usage") or (body.get("result") or {}).get("usage") if isinstance(body.get("result"), dict) else body.get("usage")
    if usage is None:
        return None
    if isinstance(usage, dict):
        total = usage.get("total_tokens")
        if type(total) is int and total >= 0:
            return total
        counts = usage_counts({"usage_metadata": usage})
        if counts.get("input_tokens") is not None or counts.get("output_tokens") is not None:
            return (counts.get("input_tokens") or 0) + (counts.get("output_tokens") or 0)
        return None
    total = getattr(usage, "total_token_count", None)
    if type(total) is int and total >= 0:
        return total
    inp = getattr(usage, "prompt_token_count", None)
    out = getattr(usage, "candidates_token_count", None)
    if type(inp) is int or type(out) is int:
        return (inp if type(inp) is int else 0) + (out if type(out) is int else 0)
    return None


class _ObservedTransport:
    def __init__(self, factory, credentials, *, store=None, provider=None, clock=time.time,
                 circuit_breaker=None, rate_limiter=None):
        self.factory = factory
        self.credentials = credentials
        self.store = store
        self.provider = provider
        self.clock = clock
        self.circuit_breaker = circuit_breaker
        self.rate_limiter = rate_limiter

    def generate(self, **kwargs):
        budget = _BUDGET.get()
        if budget is not None:
            if budget[0] == 0:
                raise _DispatchLimit()
            budget[0] -= 1
        ctx = active_dispatch_context() or {}
        model = str(kwargs.get("model") or ctx.get("model") or "unknown")
        scope = str(ctx.get("scope") or "default")
        est_tokens = int(ctx.get("estimated_tokens") or 0)

        # 1. Inspect circuit before reserving rate window or probe lease.
        if self.circuit_breaker is not None and self.provider is not None:
            inspected = self.circuit_breaker.inspect(self.provider, model, scope)
            if not inspected.allowed:
                raise _LocalCircuitOpen(inspected)

        # 2. Check proactive rate admission BEFORE acquiring a HALF_OPEN probe lease.
        reservation_id = None
        if self.rate_limiter is not None and self.provider is not None:
            rate = self.rate_limiter.try_admit(
                self.provider, model, scope, estimated_tokens=est_tokens,
            )
            if not rate.admitted:
                raise _LocalRateLimited(rate)
            reservation_id = rate.reservation_id

        # 3. Atomically acquire circuit dispatch / HALF_OPEN probe lease.
        circuit = None
        if self.circuit_breaker is not None and self.provider is not None:
            circuit = self.circuit_breaker.acquire(self.provider, model, scope)
            if not circuit.allowed:
                if self.rate_limiter is not None and reservation_id is not None:
                    self.rate_limiter.release(reservation_id)
                raise _LocalCircuitOpen(circuit)

        # 4. Charge shared physical dispatch budget (releasing probe + rate reservation if exhausted).
        res_budget = active_resilience_budget()
        if res_budget is not None:
            try:
                res_budget.consume_physical_dispatch()
            except ResilienceBudgetExhausted as exc:
                if self.circuit_breaker is not None and circuit is not None and circuit.probe_id:
                    self.circuit_breaker.release_probe(self.provider, model, circuit.probe_id, scope)
                if self.rate_limiter is not None and reservation_id is not None:
                    self.rate_limiter.release(reservation_id)
                raise _BudgetStop(exc) from None

        # 5. Reserve durable dispatch_attempts row BEFORE the physical call.
        attempt_id = None
        if self.store is not None and self.provider is not None:
            attempt_id = f"att-{uuid4().hex[:12]}"
            self.store.reserve_dispatch_attempt(
                attempt_id=attempt_id,
                run_id=ctx.get("run_id"),
                stage=str(ctx.get("stage") or "unknown"),
                request_id=str(ctx.get("request_id") or "unknown"),
                provider=self.provider,
                model=model,
                scope=scope,
                logical_attempt=int(ctx.get("logical_attempt") or 1),
                candidate_index=int(ctx.get("candidate_index") or 0),
                now=self.clock(),
            )
        try:
            response = self.factory(*self.credentials).generate(**kwargs)
        except Exception as exc:
            code = _classify_physical_error(self.provider, exc)
            if attempt_id is not None and self.store is not None:
                self.store.complete_dispatch_attempt(attempt_id, status="FAILED", error_code=code, now=self.clock())
            if (self.rate_limiter is not None and reservation_id is not None
                    and code in {"AUTH_FAILURE", "FORBIDDEN", "PAYMENT_REQUIRED", "REQUEST_FAILURE"}):
                self.rate_limiter.release(reservation_id)
            if self.circuit_breaker is not None and self.provider is not None:
                probe_id = circuit.probe_id if circuit is not None else None
                updated = self.circuit_breaker.record_failure(
                    self.provider, model, code, scope, probe_id=probe_id,
                )
                if circuit is not None and circuit.is_probe and updated is not None and updated.get("state") == "OPEN":
                    raise _LocalCircuitOpen(CircuitDecision(
                        False, "OPEN", cooldown_until=updated.get("cooldown_until"),
                    )) from None
                if circuit is not None and circuit.is_probe and updated is None and circuit.probe_id:
                    self.circuit_breaker.release_probe(self.provider, model, circuit.probe_id, scope)
            raise
        if attempt_id is not None and self.store is not None:
            self.store.complete_dispatch_attempt(attempt_id, status="SUCCESS", now=self.clock())
        if self.circuit_breaker is not None and self.provider is not None:
            probe_id = circuit.probe_id if circuit is not None else None
            self.circuit_breaker.record_success(self.provider, model, scope, probe_id=probe_id)
        if self.rate_limiter is not None and reservation_id is not None:
            reported = _reported_total_tokens(response)
            if reported is not None:
                self.rate_limiter.reconcile(reservation_id, reported)
        counters = public_counters(getattr(response, "headers", None) or {})
        _COUNTERS.set(counters)
        return response


def _observe(factory, *, store=None, provider=None, clock=time.time,
             circuit_breaker=None, rate_limiter=None):
    return lambda *credentials: _ObservedTransport(
        factory, credentials, store=store, provider=provider, clock=clock,
        circuit_breaker=circuit_breaker, rate_limiter=rate_limiter,
    )


def wrap_resilient_transport(factory, *, store, provider, clock=time.time,
                             circuit_breaker=None, rate_limiter=None):
    """Wrap a physical transport factory with the shared PFS-01B2 dispatch boundary."""
    return _observe(
        factory, store=store, provider=provider, clock=clock,
        circuit_breaker=circuit_breaker, rate_limiter=rate_limiter,
    )


def normalized_record(provider, record, counters=None):
    return record | {"provider": provider, "model_reported": record.get("model_reported_if_available"),
                     "quota_scope": _QUOTA_SCOPES[provider],
                     "usage": usage_counts(record), "latency_ms": round(1000 * record.get("latency_seconds", 0)),
                     "quota_remaining": counters or {}}


def _object(value):
    return value if isinstance(value, dict) else {}


def _failure_diagnostics(error):
    """Project a provider failure onto fields safe to keep in a benchmark checkpoint."""
    if not isinstance(error, (CloudflareHTTPError, OpenRouterHTTPError)) or error.status is None:
        return {}
    body = _object(error.body)
    data = _object(body.get("result")) if "result" in body else body
    details = {"http_status": error.status, "response_shape": "object" if body else "empty_or_nonobject"}
    native_errors = body.get("errors")
    provider_error = _object(body.get("error")) or _object(data.get("error"))
    if not provider_error and isinstance(native_errors, list):
        provider_error = next((item for item in native_errors if isinstance(item, dict)), {})
    if provider_error or "error" in body or native_errors or body.get("success") is False:
        details["response_shape"] = "error"
        if type(code := provider_error.get("code")) is int and 0 <= code <= 999999:
            details["provider_error_code"] = code
        if (param := provider_error.get("param")) in (
                "response_format", "max_tokens", "temperature", "model", "messages", "provider", "reasoning"):
            details["error_parameter"] = param

    choices = data.get("choices")
    if "choices" in data:
        details["response_shape"] = "result_choices" if data is not body else "choices"
        choice = _object(choices[0]) if isinstance(choices, list) and choices else {}
        if (reason := choice.get("finish_reason")) in ("stop", "length", "tool_calls", "content_filter", "error"):
            details["finish_reason"] = reason
        message = _object(choice.get("message"))
        content = message.get("content")
        state = "missing"
        if "content" in message:
            state = "null" if content is None else "other"
            if isinstance(content, str):
                state = "text" if content.strip() else "empty"
        details["content_state"] = state
    elif "response" in data:
        details["response_shape"] = "result_response" if data is not body else "response"
    usage = _object(data.get("usage")) or _object(body.get("usage"))
    details.update({key: value for key, value in usage_counts({"usage_metadata": usage}).items()
                    if value is not None})
    return details


class ProviderAdapter:
    def __init__(self, provider, router, models, check_models, *, temperature=0.4, clock=time.time,
                 secrets=(), capabilities=None, store=None, circuit_breaker=None, rate_limiter=None,
                 rate_limits=None):
        self.provider = provider
        self.router = router
        self.models = tuple(models)
        self.name = f"{provider}:{','.join(self.models)}"
        self._check_models = check_models
        self.temperature = temperature
        self.clock = clock
        self._secrets = secrets
        self.capabilities = capabilities
        self.store = store if store is not None else getattr(router, "store", None) or getattr(router, "_store", None)
        if circuit_breaker is not None:
            self.circuit_breaker = circuit_breaker
        else:
            self.circuit_breaker = CircuitBreaker(self.store, clock=clock) if self.store is not None else None
        if rate_limiter is not None:
            self.rate_limiter = rate_limiter
        else:
            self.rate_limiter = (
                ProactiveRateLimiter(self.store, clock=clock, configured_limits=rate_limits)
                if self.store is not None else None
            )

    def allows(self, model):
        if any(secret in model for secret in self._secrets):
            return False
        try:
            self._check_models((model,))
        except GeminiConfigError:
            return False
        return True

    def _active_scopes(self):
        router = self.router
        if self.provider == "gemini" and hasattr(router, "pool"):
            return [group for group in router.pool.group_ids() if router.pool.available_slot_count(group)]
        config = getattr(router, "_config", None)
        slots = getattr(config, "slots", None)
        if slots:
            return list(dict.fromkeys(slot.scope for slot in slots))
        return ["default"]

    def availability(self, model, system="", user=""):
        """Return (skip code, earliest resume) using the provider's existing quota and circuit state."""
        if self.circuit_breaker is not None:
            scopes = self._active_scopes()
            decisions = [self.circuit_breaker.inspect(self.provider, model, scope) for scope in scopes]
            if decisions and not any(d.allowed for d in decisions):
                cooldowns = [d.cooldown_until for d in decisions if d.cooldown_until is not None]
                return "CIRCUIT_OPEN", min(cooldowns, default=None)
        now = self.clock()
        router = self.router
        if self.provider == "gemini":
            blocks = [router.store.blocked_until("gemini", model, group, now)
                      for group in router.pool.group_ids() if router.pool.available_slot_count(group)]
            if None in blocks:
                return None, None
            slot, resume = None, min(blocks, default=None)
        elif self.provider == "groq":
            slot, resume = router._next_slot(model, now)
        elif self.provider == "openrouter":
            slot, resume = router._next_slot(now)
        else:
            chars = len(system) + len(user) + len(JSON_PROMPT)
            # Reuse the Neuron calculation and quota-state check in the existing router.
            slot, resume, _ = router._next_slot(now, estimate_prompt_neurons(model, chars))
        if slot is not None:
            return None, None
        return ("QUOTA_EXHAUSTED", resume) if resume is not None else ("NO_USABLE_CREDENTIAL", None)

    def complete(self, *, system, user, request_id, model=None, max_output_tokens=DEFAULT_OUTPUT_TOKENS,
                 capabilities=None):
        model = self.models[0] if model is None else model
        effective = capabilities if capabilities is not None else (
            self.capabilities if self.capabilities is not None else CAPABILITIES
        )
        capability = model_capability(self.provider, model, effective)
        if capability is None or not self.allows(model):
            raise ProviderFailure("MODEL_NOT_FREE_TIER")
        extra = JSON_PROMPT if capability.json_mode == "prompt" else ""
        admission = check_context_admission(
            self.provider, model, capability,
            system=system, user=user, extra=extra,
            reserved_output_tokens=max_output_tokens,
        )
        if not admission.admitted:
            raise ProviderFailure("REQUEST_TOO_LARGE", metadata={"admission": admission.to_metadata()})
        config = {"temperature": self.temperature, "max_output_tokens": max_output_tokens}
        if self.provider == "cloudflare":
            system += JSON_PROMPT
        else:
            config["response_mime_type"] = "application/json"
        token = _COUNTERS.set({})
        try:
            with dispatch_context_scope(
                provider=self.provider, model=model, request_id=request_id,
                estimated_tokens=admission.estimated_total_tokens,
            ):
                record = self.router.generate(system, user, model, config, request_id)
            return normalized_record(self.provider, record, _COUNTERS.get())
        except _TRANSPORT_ERRORS as error:
            code = error.code
            # Only deliberate quota errors match the pipeline's message-based pause contract.
            if code in {"RATE_LIMIT", "QUOTA_EXHAUSTED"}:
                code = "QUOTA_EXHAUSTED"
            elif code not in _ERROR_CODES:
                code = "PROVIDER_FAILURE"
            metadata = {"quota_scope": _QUOTA_SCOPES[self.provider]}
            if diagnostics := _failure_diagnostics(error.__cause__):
                metadata["provider_diagnostics"] = diagnostics
            raise ProviderFailure(code, getattr(error, "resume_after", None),
                                  metadata=metadata, attempts=getattr(error, "attempts", None)) from None
        except _LocalCircuitOpen as error:
            raise ProviderFailure("CIRCUIT_OPEN", error.decision.cooldown_until,
                                  metadata={"circuit_state": error.decision.state}) from None
        except _LocalRateLimited as error:
            raise ProviderFailure(error.decision.reason or "QUOTA_EXHAUSTED",
                                  error.decision.resume_after) from None
        except _BudgetStop as error:
            raise ProviderFailure(error.error.code, metadata={"budget": error.error.snapshot}) from None
        except ResilienceBudgetExhausted as error:
            raise ProviderFailure(error.code, metadata={"budget": error.snapshot}) from None
        except _DispatchLimit:
            raise ProviderFailure("DISPATCH_LIMIT") from None
        finally:
            _COUNTERS.reset(token)


def build_adapter(provider, settings, store, *, model=None, temperature=0.4, clock=time.time,
                  client_factory=None, strict=False, secrets=None, capabilities=None,
                  rate_limits=None, circuit_breaker=None, rate_limiter=None):
    """Use the provider's existing settings loader logic and router over the shared store."""
    secrets = configured_secrets(settings) if secrets is None else secrets
    cb = circuit_breaker if circuit_breaker is not None else (CircuitBreaker(store, clock=clock) if store is not None else None)
    rl = rate_limiter if rate_limiter is not None else (
        ProactiveRateLimiter(store, clock=clock, configured_limits=rate_limits) if store is not None else None
    )
    if provider == "gemini":
        config = inspect_settings(settings, model)
        credentials = config.policy.eligible_credentials(config.credentials)
        check_models = config.policy.check_models
        models = tuple(item.strip() for item in config.model.split(",") if item.strip())
        router = GeminiRouter(
            GeminiKeyPool(credentials, clock=clock), store,
            _observe(client_factory or official_client_factory, store=store, provider="gemini",
                     clock=clock, circuit_breaker=cb, rate_limiter=rl),
            max_rate_limit_hops=config.max_rate_limit_hops, clock=clock,
        )
    else:
        config = _INSPECTORS[provider](settings, model, validate_models=False)
        config.check_eligible()
        check_models, models = config.check_models, config.model_chain
        if provider == "groq":
            router = GroqRouter(
                config, store,
                _observe(client_factory or GroqClient, store=store, provider="groq",
                         clock=clock, circuit_breaker=cb, rate_limiter=rl),
                clock=clock,
            )
        elif provider == "openrouter":
            factory = client_factory or partial(OpenRouterClient, data_collection=config.data_collection)
            router = OpenRouterRouter(
                config, store,
                _observe(factory, store=store, provider="openrouter",
                         clock=clock, circuit_breaker=cb, rate_limiter=rl),
                clock=clock,
            )
        else:
            router = CloudflareRouter(
                config, store,
                _observe(client_factory or CloudflareClient, store=store, provider="cloudflare",
                         clock=clock, circuit_breaker=cb, rate_limiter=rl),
                clock=clock,
            )
    adapter = ProviderAdapter(
        provider, router, models, check_models, temperature=temperature, clock=clock,
        secrets=secrets, capabilities=capabilities, store=store,
        circuit_breaker=cb, rate_limiter=rl, rate_limits=rate_limits,
    )
    if strict and (not models or not all(adapter.allows(item) for item in models)):
        raise GeminiConfigError("MODEL_NOT_FREE_TIER: use a model on the provider's free list")
    return adapter
