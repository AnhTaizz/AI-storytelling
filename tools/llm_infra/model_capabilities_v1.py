"""Offline capability snapshot, conflict reconciliation, and context admission."""
from dataclasses import dataclass
import hashlib
from pathlib import Path
from typing import Any, Mapping

from jsonschema import Draft202012Validator
import yaml

from tools.llm_infra import cloudflare_free_models_v1 as cloudflare
from tools.llm_infra import gemini_free_models_v1 as gemini
from tools.llm_infra import groq_free_models_v1 as groq
from tools.llm_infra import openrouter_free_models_v1 as openrouter
from tools.llm_infra.token_estimate import estimate_input_tokens


# Conservative fail-closed guard when a model's total context window is unknown.
UNKNOWN_CONTEXT_TOKENS = 16_384
ESTIMATION_METHOD = "utf8_bytes_div_3_ceil"
VERIFICATION_STATUSES = ("verified", "owner_configured", "partial", "unknown")
PROVENANCE_TYPES = ("repository_snapshot", "verified_catalog", "owner_override")
_LIMIT_FIELDS = ("context_tokens", "max_input_tokens", "max_output_tokens", "max_request_tokens")
_BENCH_REGISTRY_PATH = Path(__file__).resolve().parents[1] / "model_bench" / "model_registry_v1.yaml"

_OVERRIDE_SCHEMA = {
    "type": "object",
    "required": ["version", "capabilities"],
    "additionalProperties": False,
    "properties": {
        "version": {"const": 1},
        "capabilities": {
            "type": "array",
            "items": {
                "type": "object",
                "required": ["provider", "model", "source", "verified_on"],
                "additionalProperties": False,
                "properties": {
                    "provider": {"enum": ["gemini", "groq", "openrouter", "cloudflare"]},
                    "model": {"type": "string", "minLength": 1, "maxLength": 128},
                    "context_tokens": {"type": ["integer", "null"], "minimum": 1},
                    "max_input_tokens": {"type": ["integer", "null"], "minimum": 1},
                    "max_output_tokens": {"type": ["integer", "null"], "minimum": 1},
                    "max_request_tokens": {"type": ["integer", "null"], "minimum": 1},
                    "json_mode": {"enum": ["native", "prompt", "none"]},
                    "reasoning": {"type": ["boolean", "null"]},
                    "source": {"type": "string", "minLength": 1},
                    "verified_on": {"type": "string", "pattern": r"^\d{4}-\d{2}-\d{2}$"},
                    "verification_status": {"enum": ["owner_configured", "unknown"]},
                },
            },
        },
    },
}


@dataclass(frozen=True)
class ModelCapability:
    context_tokens: int | None
    max_request_tokens: int | None
    json_mode: str
    reasoning: bool | None
    source: str
    verified_on: str
    max_input_tokens: int | None = None
    max_output_tokens: int | None = None
    verification_status: str = "unknown"
    provenance: str = "repository_snapshot"

    def __post_init__(self):
        if self.verification_status not in VERIFICATION_STATUSES:
            raise ValueError(f"Invalid verification_status: {self.verification_status!r}")
        if self.provenance not in PROVENANCE_TYPES:
            raise ValueError(f"Invalid provenance: {self.provenance!r}")

    @property
    def capacity(self) -> int:
        context = self.context_tokens or UNKNOWN_CONTEXT_TOKENS
        return min(context, self.max_request_tokens or context)

    @property
    def field_status(self) -> dict[str, str]:
        populated = "owner_configured" if self.provenance == "owner_override" else "verified"
        return {
            field: (populated if getattr(self, field) is not None else "unknown")
            for field in _LIMIT_FIELDS
        }


@dataclass(frozen=True)
class AdmissionDecision:
    admitted: bool
    provider: str
    model: str
    estimated_input_tokens: int
    reserved_output_tokens: int
    reasoning_budget_tokens: int
    estimated_total_tokens: int
    code: str | None = None
    constraint: str | None = None
    limit: int | None = None
    verification_status: str = "unknown"
    limits: Mapping[str, int | None] = None  # type: ignore[assignment]

    def to_metadata(self, *, has_eligible_fallback: bool | None = None) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "provider": self.provider,
            "model": self.model,
            "estimated_input_tokens": self.estimated_input_tokens,
            "reserved_output_tokens": self.reserved_output_tokens,
            "reasoning_budget_tokens": self.reasoning_budget_tokens,
            "estimated_total_tokens": self.estimated_total_tokens,
            "is_estimated": True,
            "estimation_method": ESTIMATION_METHOD,
            "verification_status": self.verification_status,
            "limits": dict(self.limits or {}),
            "constraint": self.constraint,
            "applicable_limit": self.limit,
            "reason": self.code,
        }
        if has_eligible_fallback is not None:
            payload["has_eligible_fallback"] = has_eligible_fallback
        return payload

    def format_rejection(self, *, has_eligible_fallback: bool | None = None) -> str:
        fallback_text = "" if has_eligible_fallback is None else f", fallback_eligible={has_eligible_fallback}"
        return (
            f"{self.provider}:{self.model} rejected ({self.constraint}: "
            f"est_input={self.estimated_input_tokens} [estimated], "
            f"reserved_output={self.reserved_output_tokens}"
            f"{f', reasoning_budget={self.reasoning_budget_tokens}' if self.reasoning_budget_tokens else ''}, "
            f"limit={self.limit}{fallback_text})"
        )


def check_context_admission(
    provider: str,
    model: str,
    capability: ModelCapability,
    *,
    system: str = "",
    user: str = "",
    extra: str = "",
    reserved_output_tokens: int,
    reasoning_budget_tokens: int = 0,
) -> AdmissionDecision:
    """Evaluate model-specific input/output/context/request limits without truncating inputs
    or reducing output budgets."""
    estimated_input = estimate_input_tokens(system, user, extra)
    total_reserved = reserved_output_tokens + max(0, reasoning_budget_tokens)
    estimated_total = estimated_input + total_reserved
    limits = {
        "context_tokens": capability.context_tokens,
        "unknown_context_guard": None if capability.context_tokens is not None else UNKNOWN_CONTEXT_TOKENS,
        "max_input_tokens": capability.max_input_tokens,
        "max_output_tokens": capability.max_output_tokens,
        "max_request_tokens": capability.max_request_tokens,
    }
    common = dict(
        provider=provider,
        model=model,
        estimated_input_tokens=estimated_input,
        reserved_output_tokens=reserved_output_tokens,
        reasoning_budget_tokens=max(0, reasoning_budget_tokens),
        estimated_total_tokens=estimated_total,
        verification_status=capability.verification_status,
        limits=limits,
    )
    if capability.max_output_tokens is not None and reserved_output_tokens > capability.max_output_tokens:
        return AdmissionDecision(admitted=False, code="REQUEST_TOO_LARGE",
                                 constraint="max_output_tokens", limit=capability.max_output_tokens, **common)
    if capability.max_input_tokens is not None and estimated_input > capability.max_input_tokens:
        return AdmissionDecision(admitted=False, code="REQUEST_TOO_LARGE",
                                 constraint="max_input_tokens", limit=capability.max_input_tokens, **common)
    context_limit = capability.context_tokens if capability.context_tokens is not None else UNKNOWN_CONTEXT_TOKENS
    if estimated_total > context_limit:
        constraint = "context_tokens" if capability.context_tokens is not None else "unknown_context_guard"
        return AdmissionDecision(admitted=False, code="REQUEST_TOO_LARGE",
                                 constraint=constraint, limit=context_limit, **common)
    if capability.max_request_tokens is not None and estimated_total > capability.max_request_tokens:
        return AdmissionDecision(admitted=False, code="REQUEST_TOO_LARGE",
                                 constraint="max_request_tokens", limit=capability.max_request_tokens, **common)
    return AdmissionDecision(admitted=True, **common)


def _snapshot(source, json_mode, *, reasoning=None, max_request_tokens=None,
              context_tokens=None, max_input_tokens=None, max_output_tokens=None,
              verification_status=None):
    if verification_status is None:
        has_any = any(v is not None for v in (context_tokens, max_input_tokens, max_output_tokens, max_request_tokens))
        verification_status = "partial" if has_any else "unknown"
    return ModelCapability(
        context_tokens, max_request_tokens, json_mode, reasoning,
        source.SOURCE_URL, source.VERIFIED_ON,
        max_input_tokens=max_input_tokens, max_output_tokens=max_output_tokens,
        verification_status=verification_status,
    )


def _load_bench_catalog_capabilities(path: Path = _BENCH_REGISTRY_PATH) -> dict[tuple[str, str], ModelCapability]:
    """Reconcile verified OpenRouter :free catalog entries recorded in model_registry_v1.yaml."""
    if not path.is_file():
        return {}
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError):
        return {}
    if not isinstance(data, dict) or not isinstance(data.get("models"), list):
        return {}
    out: dict[tuple[str, str], ModelCapability] = {}
    for row in data["models"]:
        if not isinstance(row, dict) or not isinstance(row.get("catalog"), dict):
            continue
        provider, model = row.get("provider"), row.get("model_id")
        catalog = row["catalog"]
        if provider == "openrouter" and isinstance(model, str) and openrouter.is_free_model(model):
            ctx = catalog.get("context_tokens")
            out[(provider, model)] = ModelCapability(
                context_tokens=ctx if type(ctx) is int and ctx >= 1 else None,
                max_request_tokens=None,
                json_mode=str(catalog.get("json_mode") or "native"),
                reasoning=catalog.get("reasoning") if isinstance(catalog.get("reasoning"), bool) else None,
                source=str(catalog.get("source_url") or openrouter.SOURCE_URL),
                verified_on=str(catalog.get("verified_on") or openrouter.VERIFIED_ON),
                verification_status="verified" if (type(ctx) is int and ctx >= 1) else "unknown",
                provenance="verified_catalog",
            )
    return out


def reconcile_capabilities(
    base: Mapping[tuple[str, str], ModelCapability],
    overrides: Mapping[tuple[str, str], ModelCapability],
    *,
    allow_conflict: bool = False,
) -> dict[tuple[str, str], ModelCapability]:
    """Merge capability registries while refusing conflicting verified limits."""
    merged = dict(base)
    for key, incoming in overrides.items():
        existing = merged.get(key)
        if existing is not None and not allow_conflict:
            for field in _LIMIT_FIELDS:
                old_val, new_val = getattr(existing, field), getattr(incoming, field)
                if old_val is not None and new_val is not None and old_val != new_val:
                    raise ValueError(
                        f"Conflicting capability for {key[0]}:{key[1]} field {field}: {old_val} vs {new_val}"
                    )
        if existing is not None:
            merged[key] = ModelCapability(
                context_tokens=incoming.context_tokens if incoming.context_tokens is not None else existing.context_tokens,
                max_request_tokens=(incoming.max_request_tokens if incoming.max_request_tokens is not None
                                    else existing.max_request_tokens),
                json_mode=incoming.json_mode or existing.json_mode,
                reasoning=incoming.reasoning if incoming.reasoning is not None else existing.reasoning,
                source=incoming.source,
                verified_on=incoming.verified_on,
                max_input_tokens=(incoming.max_input_tokens if incoming.max_input_tokens is not None
                                  else existing.max_input_tokens),
                max_output_tokens=(incoming.max_output_tokens if incoming.max_output_tokens is not None
                                   else existing.max_output_tokens),
                verification_status=incoming.verification_status,
                provenance=incoming.provenance,
            )
        else:
            merged[key] = incoming
    return merged


def load_capability_overrides_with_sha256(path: Path | str) -> tuple[dict[tuple[str, str], ModelCapability], str]:
    """Load owner-configured capability overrides and return (overrides, raw_file_sha256)."""
    try:
        raw_bytes = Path(path).read_bytes()
        data = yaml.safe_load(raw_bytes)
    except (OSError, UnicodeError, yaml.YAMLError) as error:
        raise ValueError(f"Cannot read capability overrides ({type(error).__name__})") from None
    if not Draft202012Validator(_OVERRIDE_SCHEMA).is_valid(data):
        raise ValueError("Invalid capability overrides v1 schema")
    out: dict[tuple[str, str], ModelCapability] = {}
    for item in data["capabilities"]:
        key = (item["provider"], item["model"])
        if key in out:
            raise ValueError(f"Duplicate capability override for {key[0]}:{key[1]}")
        ctx = item.get("context_tokens")
        max_in = item.get("max_input_tokens")
        max_out = item.get("max_output_tokens")
        max_req = item.get("max_request_tokens")
        status = item.get("verification_status") or (
            "owner_configured" if any(v is not None for v in (ctx, max_in, max_out, max_req)) else "unknown"
        )
        out[key] = ModelCapability(
            context_tokens=ctx,
            max_request_tokens=max_req,
            json_mode=item.get("json_mode", "prompt" if key[0] == "cloudflare" else "native"),
            reasoning=item.get("reasoning"),
            source=item["source"],
            verified_on=item["verified_on"],
            max_input_tokens=max_in,
            max_output_tokens=max_out,
            verification_status=status,
            provenance="owner_override",
        )
    return out, hashlib.sha256(raw_bytes).hexdigest()


def load_capability_overrides(path: Path | str) -> dict[tuple[str, str], ModelCapability]:
    """Load owner-configured capability overrides from a versioned YAML/JSON file."""
    overrides, _ = load_capability_overrides_with_sha256(path)
    return overrides


OPENROUTER_FREE_VARIANT = _snapshot(openrouter, "native")
CAPABILITIES = {
    **{("gemini", model): _snapshot(gemini, "native") for model in gemini.FREE_TIER_TEXT_MODELS},
    **{("groq", model): _snapshot(groq, "native", reasoning=True, max_request_tokens=groq.FREE_PLAN_TPM)
       for model in groq.FREE_TIER_TEXT_MODELS},
    **{("cloudflare", model): _snapshot(cloudflare, "prompt", reasoning=True if "gpt-oss" in model else None)
       for model in cloudflare.ACTIVE_NEURON_PRICES},
    **{("openrouter", model): OPENROUTER_FREE_VARIANT for model in openrouter.DEFAULT_MODEL_CHAIN},
}
VERIFIED_CATALOG_CAPABILITIES = _load_bench_catalog_capabilities()


def effective_capabilities(
    overrides: Mapping[tuple[str, str], ModelCapability] | None = None,
) -> dict[tuple[str, str], ModelCapability]:
    """Build the effective capability registry from snapshots, verified catalog facts, and overrides."""
    base = reconcile_capabilities(CAPABILITIES, VERIFIED_CATALOG_CAPABILITIES)
    if not overrides:
        return base
    return reconcile_capabilities(base, overrides)


def model_capability(provider, model, capabilities=CAPABILITIES):
    if provider == "openrouter":
        if not openrouter.is_free_model(model):
            return None
        if (provider, model) in capabilities:
            return capabilities[(provider, model)]
        if (provider, model) in VERIFIED_CATALOG_CAPABILITIES:
            return VERIFIED_CATALOG_CAPABILITIES[(provider, model)]
        return OPENROUTER_FREE_VARIANT
    return capabilities.get((provider, model))
