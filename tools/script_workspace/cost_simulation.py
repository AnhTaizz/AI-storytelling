"""Offline configurable API cost and budget reservation simulator.

Pure standard library; performs zero external network or provider calls.
Callers must supply explicit token rates (USD per 1M input/output tokens);
no unverified live provider prices are hardcoded.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, Iterable, List


@dataclass(frozen=True)
class PriceProfile:
    """User-supplied token pricing in USD per 1,000,000 tokens."""

    name: str
    input_usd_per_1m: float
    output_usd_per_1m: float
    verified: bool = False

    def __post_init__(self) -> None:
        if not self.name or not self.name.strip():
            raise ValueError("PriceProfile.name must be non-empty.")
        if self.input_usd_per_1m < 0 or self.output_usd_per_1m < 0:
            raise ValueError("Token prices must be non-negative.")


@dataclass(frozen=True)
class EpisodeTokenPlan:
    """Estimated token footprint for one storytelling episode."""

    label: str
    writer_input_tokens: int
    writer_output_tokens: int
    review_output_tokens: int = 1500
    edit_probability: float = 0.5
    retry_overhead_ratio: float = 0.12
    reservation_multiplier: float = 1.5

    def __post_init__(self) -> None:
        if self.writer_input_tokens < 0 or self.writer_output_tokens < 0 or self.review_output_tokens < 0:
            raise ValueError("Token counts must be non-negative.")
        if not 0.0 <= self.edit_probability <= 1.0:
            raise ValueError("edit_probability must be between 0.0 and 1.0.")
        if self.retry_overhead_ratio < 0.0 or self.reservation_multiplier < 1.0:
            raise ValueError("Invalid retry_overhead_ratio or reservation_multiplier.")


def token_cost_usd(input_tokens: float, output_tokens: float, profile: PriceProfile) -> float:
    """Compute token cost in USD for a single call."""
    return (
        (input_tokens / 1_000_000.0) * profile.input_usd_per_1m
        + (output_tokens / 1_000_000.0) * profile.output_usd_per_1m
    )


def simulate_episode_cost(plan: EpisodeTokenPlan, profile: PriceProfile) -> Dict[str, Any]:
    """Estimate per-episode, weekly (3x), and monthly (12x) storytelling API costs."""
    writer_usd = token_cost_usd(plan.writer_input_tokens, plan.writer_output_tokens, profile)
    review_usd = token_cost_usd(
        plan.writer_input_tokens + plan.writer_output_tokens,
        plan.review_output_tokens,
        profile,
    )
    edit_usd = (
        token_cost_usd(
            plan.writer_input_tokens + plan.writer_output_tokens,
            plan.writer_output_tokens,
            profile,
        )
        * plan.edit_probability
    )
    retry_usd = (writer_usd + edit_usd) * plan.retry_overhead_ratio
    total_usd = writer_usd + review_usd + edit_usd + retry_usd
    reservation_usd = total_usd * plan.reservation_multiplier
    return {
        "profile": profile.name,
        "price_verified": profile.verified,
        "episode_label": plan.label,
        "writer_usd": round(writer_usd, 6),
        "review_usd": round(review_usd, 6),
        "edit_usd": round(edit_usd, 6),
        "retry_overhead_usd": round(retry_usd, 6),
        "total_per_episode_usd": round(total_usd, 6),
        "worst_case_reservation_usd": round(reservation_usd, 6),
        "weekly_3_episodes_usd": round(total_usd * 3.0, 6),
        "monthly_12_episodes_usd": round(total_usd * 12.0, 6),
        "tts_and_video_included": False,
    }


def check_budget_cap(
    simulations: Iterable[Dict[str, Any]],
    budget_cap_usd: float,
    *,
    use_worst_case: bool = True,
) -> Dict[str, Any]:
    """Check whether a batch of planned runs fits inside a strict USD budget cap."""
    if budget_cap_usd < 0:
        raise ValueError("budget_cap_usd must be non-negative.")
    items: List[Dict[str, Any]] = list(simulations)
    key = "worst_case_reservation_usd" if use_worst_case else "total_per_episode_usd"
    required = round(sum(float(item[key]) for item in items), 6)
    return {
        "budget_cap_usd": round(budget_cap_usd, 6),
        "required_usd": required,
        "remaining_usd": round(budget_cap_usd - required, 6),
        "within_budget": required <= budget_cap_usd,
        "run_count": len(items),
        "basis": key,
    }
