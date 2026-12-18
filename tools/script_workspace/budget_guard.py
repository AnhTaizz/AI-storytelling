"""Persistent worst-case API budget reservation and reconciliation ledger.

Rejects naive fixed multipliers (such as 1.5x expected cost) in favor of
explicit worst-case ceilings computed from ``max_output_tokens``,
``(1 + max_retries)``, and all billable token categories. Pure standard
library; performs zero network calls and loads zero credentials.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, Optional


@dataclass(frozen=True)
class RequestCeiling:
    """Explicit worst-case billable token ceiling for one request (with retries)."""

    request_id: str
    input_tokens: int
    max_output_tokens: int
    input_usd_per_1m: float
    output_usd_per_1m: float
    max_retries: int = 0
    reasoning_output_tokens: int = 0
    cached_input_tokens: int = 0
    cached_input_usd_per_1m: float = 0.0

    def __post_init__(self) -> None:
        if not self.request_id or not self.request_id.strip():
            raise ValueError("request_id must be non-empty.")
        if min(
            self.input_tokens,
            self.max_output_tokens,
            self.max_retries,
            self.reasoning_output_tokens,
            self.cached_input_tokens,
        ) < 0:
            raise ValueError("Token counts and retries must be non-negative.")
        if min(self.input_usd_per_1m, self.output_usd_per_1m, self.cached_input_usd_per_1m) < 0:
            raise ValueError("Token rates must be non-negative.")

    def worst_case_usd(self) -> float:
        """Maximum possible spend across initial attempt plus all allowed retries."""
        attempts = 1 + self.max_retries
        per_attempt = (
            (self.input_tokens / 1_000_000.0) * self.input_usd_per_1m
            + (self.cached_input_tokens / 1_000_000.0) * self.cached_input_usd_per_1m
            + ((self.max_output_tokens + self.reasoning_output_tokens) / 1_000_000.0)
            * self.output_usd_per_1m
        )
        return round(attempts * per_attempt, 6)


class PersistentBudgetLedger:
    """Append-only JSONL budget guard supporting concurrent reservations and restarts."""

    def __init__(self, ledger_path: Path, budget_cap_usd: float) -> None:
        if budget_cap_usd < 0:
            raise ValueError("budget_cap_usd must be non-negative.")
        self.ledger_path = Path(ledger_path)
        self.budget_cap_usd = round(float(budget_cap_usd), 6)
        self.ledger_path.parent.mkdir(parents=True, exist_ok=True)
        self._records: Dict[str, Dict[str, Any]] = {}
        self._load()

    def _load(self) -> None:
        if not self.ledger_path.exists():
            return
        for line in self.ledger_path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            event = json.loads(line)
            rid = event["request_id"]
            self._records[rid] = event

    def _append(self, event: Dict[str, Any]) -> None:
        with self.ledger_path.open("a", encoding="utf-8", newline="\n") as handle:
            handle.write(json.dumps(event, ensure_ascii=False) + "\n")
        self._records[event["request_id"]] = event

    def committed_usd(self) -> float:
        """Sum of active reservations, unknown-cost holds, and reconciled actual spend."""
        total = 0.0
        for rec in self._records.values():
            status = rec["status"]
            if status in {"reserved", "interrupted", "unknown_cost"}:
                total += float(rec["reserved_usd"])
            elif status == "reconciled":
                total += float(rec["actual_usd"])
        return round(total, 6)

    def remaining_usd(self) -> float:
        return round(self.budget_cap_usd - self.committed_usd(), 6)

    def reserve(self, ceiling: RequestCeiling) -> Dict[str, Any]:
        """Reserve worst-case ceiling before dispatch; raises ValueError if over cap."""
        if ceiling.request_id in self._records:
            raise ValueError(f"Duplicate request_id: {ceiling.request_id}")
        need = ceiling.worst_case_usd()
        if need > self.remaining_usd() + 1e-9:
            raise ValueError(
                f"Budget exceeded: need {need:.6f} USD, remaining {self.remaining_usd():.6f} USD."
            )
        event = {
            "request_id": ceiling.request_id,
            "status": "reserved",
            "reserved_usd": need,
            "actual_usd": None,
        }
        self._append(event)
        return event

    def reconcile(
        self,
        request_id: str,
        *,
        actual_usd: Optional[float],
        status: str = "reconciled",
    ) -> Dict[str, Any]:
        """Reconcile actual provider spend, or hold worst-case reservation if unknown/interrupted."""
        if request_id not in self._records:
            raise KeyError(f"Unknown request_id: {request_id}")
        prev = self._records[request_id]
        if status == "reconciled":
            if actual_usd is None or actual_usd < 0:
                raise ValueError("reconciled status requires non-negative actual_usd.")
            event = {
                "request_id": request_id,
                "status": "reconciled",
                "reserved_usd": prev["reserved_usd"],
                "actual_usd": round(float(actual_usd), 6),
            }
        elif status in {"interrupted", "unknown_cost"}:
            event = {
                "request_id": request_id,
                "status": status,
                "reserved_usd": prev["reserved_usd"],
                "actual_usd": None,
            }
        else:
            raise ValueError(f"Unsupported reconciliation status: {status}")
        self._append(event)
        return event
