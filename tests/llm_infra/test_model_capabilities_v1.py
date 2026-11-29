from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import yaml

from tools.llm_infra import cloudflare_free_models_v1, gemini_free_models_v1, groq_free_models_v1
from tools.llm_infra.model_capabilities_v1 import (
    CAPABILITIES, ESTIMATION_METHOD, UNKNOWN_CONTEXT_TOKENS, ModelCapability,
    check_context_admission, effective_capabilities, load_capability_overrides,
    model_capability, reconcile_capabilities,
)
from tools.llm_infra.openrouter_free_models_v1 import DEFAULT_MODEL_CHAIN


class CapabilityTests(unittest.TestCase):
    def test_snapshot_covers_maintained_free_models(self):
        lists = {"gemini": gemini_free_models_v1.FREE_TIER_TEXT_MODELS,
                 "groq": groq_free_models_v1.FREE_TIER_TEXT_MODELS,
                 "cloudflare": cloudflare_free_models_v1.ACTIVE_NEURON_PRICES, "openrouter": DEFAULT_MODEL_CHAIN}
        self.assertEqual(set(CAPABILITIES), {(provider, model) for provider, models in lists.items() for model in models})
        for (provider, model), capability in CAPABILITIES.items():
            with self.subTest(provider=provider, model=model):
                self.assertTrue(capability.source.startswith("https://"))
                self.assertRegex(capability.verified_on, r"^2026-11-2[34]$")
                self.assertEqual(capability.json_mode, "prompt" if provider == "cloudflare" else "native")
                self.assertEqual(capability.capacity, 8000 if provider == "groq" else UNKNOWN_CONTEXT_TOKENS)
                self.assertEqual(capability.field_status["context_tokens"], "unknown")
                self.assertEqual(capability.field_status["max_request_tokens"],
                                 "verified" if provider == "groq" else "unknown")
        self.assertIsNotNone(model_capability("openrouter", "example/model:free"))
        self.assertIsNone(model_capability("openrouter", "example/model"))

    def test_verified_catalog_reconciliation_and_override_conflict_detection(self):
        # Verified OpenRouter catalog model resolves 262,144 context tokens instead of 16,384 fallback.
        gemma = model_capability("openrouter", "google/gemma-4-31b-it:free")
        self.assertIsNotNone(gemma)
        self.assertEqual(gemma.context_tokens, 262144)
        self.assertEqual(gemma.verification_status, "verified")
        self.assertEqual(gemma.provenance, "verified_catalog")
        self.assertEqual(gemma.field_status["context_tokens"], "verified")
        self.assertEqual(gemma.field_status["max_output_tokens"], "unknown")

        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "overrides.yaml"
            # Owner override files cannot claim independent repository verification ("verified").
            path.write_text(yaml.safe_dump({
                "version": 1,
                "capabilities": [{
                    "provider": "gemini",
                    "model": "gemini-3.8-flash",
                    "context_tokens": 131072,
                    "source": "https://example.invalid/gemini-docs",
                    "verified_on": "2026-11-29",
                    "verification_status": "verified",
                }],
            }), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "Invalid capability overrides"):
                load_capability_overrides(path)

            # Valid owner-configured override distinguishes provenance from repository-verified facts.
            path.write_text(yaml.safe_dump({
                "version": 1,
                "capabilities": [{
                    "provider": "gemini",
                    "model": "gemini-3.8-flash",
                    "context_tokens": 131072,
                    "max_input_tokens": 120000,
                    "max_output_tokens": 8192,
                    "source": "https://example.invalid/gemini-docs",
                    "verified_on": "2026-11-29",
                }],
            }), encoding="utf-8")
            overrides = load_capability_overrides(path)
            merged = effective_capabilities(overrides)
            cap = model_capability("gemini", "gemini-3.8-flash", merged)
            self.assertEqual((cap.context_tokens, cap.max_input_tokens, cap.max_output_tokens), (131072, 120000, 8192))
            self.assertEqual(cap.verification_status, "owner_configured")
            self.assertEqual(cap.provenance, "owner_override")
            self.assertEqual(cap.field_status["context_tokens"], "owner_configured")
            self.assertEqual(cap.field_status["max_request_tokens"], "unknown")
            # Verified catalog facts survive custom capability registry construction!
            gemma_after = model_capability("openrouter", "google/gemma-4-31b-it:free", merged)
            self.assertEqual((gemma_after.context_tokens, gemma_after.provenance, gemma_after.verification_status),
                             (262144, "verified_catalog", "verified"))

            # Conflicting verified limits across registries must fail closed.
            conflicting = {
                ("gemini", "gemini-3.8-flash"): ModelCapability(
                    65536, None, "native", None, "https://example.invalid/other", "2026-11-29",
                    verification_status="owner_configured", provenance="owner_override",
                ),
            }
            with self.assertRaisesRegex(ValueError, "Conflicting capability"):
                reconcile_capabilities(merged, conflicting)

            # Paid OpenRouter model remains ineligible even if present in an override dict.
            paid = {("openrouter", "paid/model"): ModelCapability(
                131072, None, "native", None, "https://example.invalid/paid", "2026-11-29",
                verification_status="owner_configured", provenance="owner_override",
            )}
            self.assertIsNone(model_capability("openrouter", "paid/model", effective_capabilities(paid)))

            # Bad override schema fails closed.
            path.write_text(yaml.safe_dump({"version": 2, "capabilities": []}), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "Invalid capability overrides"):
                load_capability_overrides(path)

    def test_context_admission_constraints_boundaries_and_evidence_preservation(self):
        large = ModelCapability(
            context_tokens=128_000, max_request_tokens=None, json_mode="native", reasoning=True,
            source="https://example.invalid/large", verified_on="2026-11-29",
            max_input_tokens=100_000, max_output_tokens=8192, verification_status="verified",
        )
        # Request > 16,384 tokens admitted for verified large-context model; exact prompt untouched.
        big_user = "a" * (20_000 * 3)
        ok = check_context_admission("gemini", "gemini-3.8-flash", large, system="sys", user=big_user,
                                     reserved_output_tokens=8192)
        self.assertTrue(ok.admitted)
        self.assertGreater(ok.estimated_input_tokens, UNKNOWN_CONTEXT_TOKENS)
        meta = ok.to_metadata()
        self.assertTrue(meta["is_estimated"])
        self.assertEqual(meta["estimation_method"], ESTIMATION_METHOD)

        # Exact boundary: total == context_tokens admitted; total == context_tokens + 1 rejected.
        small = ModelCapability(
            context_tokens=1000, max_request_tokens=None, json_mode="native", reasoning=None,
            source="https://example.invalid/small", verified_on="2026-11-29",
            max_output_tokens=500, verification_status="verified",
        )
        at_limit = check_context_admission("gemini", "m", small, user="a" * (500 * 3), reserved_output_tokens=500)
        self.assertTrue(at_limit.admitted)
        over_one = check_context_admission("gemini", "m", small, user="a" * (501 * 3), reserved_output_tokens=500)
        self.assertFalse(over_one.admitted)
        self.assertEqual((over_one.code, over_one.constraint, over_one.limit), ("REQUEST_TOO_LARGE", "context_tokens", 1000))

        # Exceeding max_output_tokens rejected even when input + output <= context_tokens.
        over_out = check_context_admission("gemini", "m", small, user="hi", reserved_output_tokens=501)
        self.assertFalse(over_out.admitted)
        self.assertEqual((over_out.constraint, over_out.limit), ("max_output_tokens", 500))

        # Exceeding max_input_tokens rejected distinctly from context_tokens.
        in_capped = ModelCapability(
            context_tokens=10000, max_request_tokens=None, json_mode="native", reasoning=None,
            source="https://example.invalid/in", verified_on="2026-11-29",
            max_input_tokens=400, max_output_tokens=4096, verification_status="verified",
        )
        over_in = check_context_admission("gemini", "m", in_capped, user="a" * (401 * 3), reserved_output_tokens=100)
        self.assertFalse(over_in.admitted)
        self.assertEqual((over_in.constraint, over_in.limit), ("max_input_tokens", 400))

        # Unknown context capability fails closed at UNKNOWN_CONTEXT_TOKENS (16,384).
        unknown = model_capability("gemini", "gemini-3.8-flash")
        over_unknown = check_context_admission("gemini", "gemini-3.8-flash", unknown,
                                               user="a" * (16_000 * 3), reserved_output_tokens=1000)
        self.assertFalse(over_unknown.admitted)
        self.assertEqual((over_unknown.constraint, over_unknown.limit), ("unknown_context_guard", UNKNOWN_CONTEXT_TOKENS))

        # Reasoning budget tokens included in total context check.
        over_reason = check_context_admission("gemini", "m", small, user="a" * (400 * 3),
                                              reserved_output_tokens=400, reasoning_budget_tokens=201)
        self.assertFalse(over_reason.admitted)
        self.assertEqual(over_reason.constraint, "context_tokens")
