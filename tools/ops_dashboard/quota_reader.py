"""Read active cooldowns and UTC-day Neuron estimates without the writers."""

from datetime import datetime, timezone

from tools.llm_infra.quota_policy import REASONS
from tools.llm_infra.routing_policy import PROVIDERS

from .data_source import SCOPES, utc_stamp
from .privacy import label, number
from .sqlite_reader import SourceUnavailable, read_database


def _read_quota_db(path, now, *, include_circuits=False):
    with read_database(path) as db:
        db.execute("BEGIN")
        tables = {row[0] for row in db.execute(
            "SELECT name FROM sqlite_schema WHERE type='table' "
            "AND name IN ('quota', 'estimated_neurons', 'circuit_breakers')")}
        version = db.execute("PRAGMA user_version").fetchone()[0]
        # The Neuron writer can create the file before the quota writer sets v1/v2.
        if version not in (1, 2) and not (version == 0 and tables == {"estimated_neurons"}):
            raise SourceUnavailable("schema_mismatch")
        blocks = []
        scopes = {}
        if "quota" in tables:
            for provider, model, alias, reason, until in db.execute(
                    "SELECT provider, model, project_alias, reason, blocked_until FROM quota "
                    "WHERE blocked_until > ? ORDER BY provider, project_alias, model LIMIT 500",
                    (now.timestamp(),)):
                if provider not in PROVIDERS or reason not in REASONS or number(until) is None:
                    continue
                try:
                    stamp = utc_stamp(datetime.fromtimestamp(until, timezone.utc))
                except (ValueError, OverflowError, OSError):
                    continue
                # Scope aliases can be account IDs. Use per-provider opaque ordinals.
                provider_scopes = scopes.setdefault(provider, {})
                scope = provider_scopes.setdefault(alias, len(provider_scopes) + 1)
                blocks.append({"provider": provider, "model": label(model), "scope": SCOPES[provider],
                               "scope_ref": f"{SCOPES[provider]}-{scope}", "reason": reason, "until_utc": stamp})
        neurons = None
        if "estimated_neurons" in tables:
            neurons = db.execute(
                "SELECT SUM(neurons) FROM estimated_neurons WHERE provider=? AND day=?",
                ("cloudflare", now.date().isoformat()),
            ).fetchone()[0]
        if not include_circuits:
            return blocks, number(neurons)
        circuits = []
        if "circuit_breakers" in tables:
            for provider, model, state, failures, until, err_code in db.execute(
                    "SELECT provider, model, state, consecutive_failures, cooldown_until, last_error_code "
                    "FROM circuit_breakers WHERE state != 'CLOSED' ORDER BY provider, model LIMIT 500"):
                if provider not in PROVIDERS or state not in ("OPEN", "HALF_OPEN"):
                    continue
                until_utc = None
                if number(until) is not None:
                    try:
                        until_utc = utc_stamp(datetime.fromtimestamp(until, timezone.utc))
                    except (ValueError, OverflowError, OSError):
                        until_utc = None
                circuits.append({
                    "provider": provider, "model": label(model), "state": state,
                    "consecutive_failures": number(failures) or 0,
                    "cooldown_until": until_utc, "last_error_code": label(err_code),
                })
        return blocks, number(neurons), circuits


def read_quota(path, now):
    return _read_quota_db(path, now, include_circuits=False)


def read_resilience_state(path, now):
    return _read_quota_db(path, now, include_circuits=True)
