"""Guarded, auditable promotion of ATLAS Council PAPER profiles.

This module has no broker integration and cannot authorize order execution.
Promotion requires independent PAPER evidence bound to the exact candidate
profile digest. Audit intent is durably recorded before the active profile is
atomically replaced.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
from datetime import datetime, timezone
from pathlib import Path
from tempfile import NamedTemporaryFile
from threading import RLock
from typing import Any, Mapping

_LOCK = RLock()
_REQUIRED_RISK_CHECKS = ("max_drawdown", "daily_loss", "data_quality", "leakage")


def _canonical(payload: Mapping[str, Any]) -> str:
    return json.dumps(dict(payload), sort_keys=True, separators=(",", ":"), allow_nan=False)


def profile_digest(profile: Mapping[str, Any]) -> str:
    """Return a stable SHA-256 digest for the exact candidate profile."""
    return hashlib.sha256(_canonical(profile).encode("utf-8")).hexdigest()


def _finite_metric(report: Mapping[str, Any], key: str) -> float:
    try:
        value = float(report[key])
    except (KeyError, TypeError, ValueError) as exc:
        raise ValueError(f"{key} must be a finite number") from exc
    if not math.isfinite(value):
        raise ValueError(f"{key} must be a finite number")
    return value


def _atomic_write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary: Path | None = None
    try:
        with NamedTemporaryFile("w", encoding="utf-8", dir=path.parent, delete=False) as handle:
            temporary = Path(handle.name)
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())
        temporary.replace(path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def verify_audit_chain(path: str | Path) -> bool:
    """Validate every event hash and every link to its immediate predecessor."""
    audit_path = Path(path)
    if not audit_path.exists():
        return True
    previous_hash = "GENESIS"
    with audit_path.open("r", encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, start=1):
            if not line.strip():
                raise ValueError(f"Audit log contains a blank record at line {line_number}")
            try:
                event = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"Audit log is corrupt at line {line_number}") from exc
            if not isinstance(event, dict):
                raise ValueError(f"Audit log record is invalid at line {line_number}")
            supplied_hash = event.get("event_hash")
            supplied_previous = event.get("previous_hash")
            if supplied_previous != previous_hash:
                raise ValueError(f"Audit predecessor link failed at line {line_number}")
            body = {key: value for key, value in event.items() if key != "event_hash"}
            expected_hash = hashlib.sha256(_canonical(body).encode("utf-8")).hexdigest()
            if supplied_hash != expected_hash:
                raise ValueError(f"Audit event hash verification failed at line {line_number}")
            previous_hash = supplied_hash
    return True


def _append_audit(path: Path, event: dict[str, Any]) -> dict[str, Any]:
    path.parent.mkdir(parents=True, exist_ok=True)
    verify_audit_chain(path)
    previous_hash = "GENESIS"
    if path.exists() and path.stat().st_size:
        with path.open("r", encoding="utf-8") as handle:
            for line in handle:
                previous_hash = json.loads(line)["event_hash"]
    record = dict(event)
    record["previous_hash"] = previous_hash
    record["event_hash"] = hashlib.sha256(_canonical(record).encode("utf-8")).hexdigest()
    encoded = _canonical(record) + "\n"
    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
    try:
        with os.fdopen(descriptor, "a", encoding="utf-8") as handle:
            handle.write(encoded)
            handle.flush()
            os.fsync(handle.fileno())
    except Exception:
        # fdopen owns and closes the descriptor once entered.
        raise
    return record


def _rejection_reason(
    current: Mapping[str, Any],
    candidate: Mapping[str, Any],
    report: Mapping[str, Any],
    minimum_samples: int,
    minimum_improvement: float,
) -> str | None:
    if report.get("execution_environment") != "PAPER":
        return "NON_PAPER_EVIDENCE"
    if report.get("broker_execution_allowed") is not False:
        return "BROKER_EXECUTION_EVIDENCE"
    if report.get("out_of_sample") is not True:
        return "NOT_OUT_OF_SAMPLE"
    try:
        sample_size = int(report.get("sample_size", 0))
    except (TypeError, ValueError):
        sample_size = 0
    if sample_size < minimum_samples:
        return "INSUFFICIENT_SAMPLE"
    if report.get("candidate_profile_sha256") != profile_digest(candidate):
        return "CANDIDATE_DIGEST_MISMATCH"

    incumbent_accuracy = _finite_metric(report, "incumbent_accuracy")
    candidate_accuracy = _finite_metric(report, "candidate_accuracy")
    incumbent_drawdown = _finite_metric(report, "incumbent_max_drawdown_pct")
    candidate_drawdown = _finite_metric(report, "candidate_max_drawdown_pct")
    if not all(0 <= value <= 1 for value in (incumbent_accuracy, candidate_accuracy)):
        raise ValueError("accuracy metrics must be between 0 and 1")
    if incumbent_drawdown < 0 or candidate_drawdown < 0:
        raise ValueError("drawdown metrics must be non-negative")
    if candidate_accuracy - incumbent_accuracy < minimum_improvement:
        return "IMPROVEMENT_BELOW_THRESHOLD"
    if candidate_drawdown > incumbent_drawdown:
        return "RISK_REGRESSION"
    checks = report.get("risk_checks")
    if not isinstance(checks, Mapping) or any(
        checks.get(name) != "PASS" for name in _REQUIRED_RISK_CHECKS
    ):
        return "RISK_CHECK_FAILED"

    try:
        current_version = int(current.get("version", 0))
        candidate_version = int(candidate.get("version", 0))
    except (TypeError, ValueError):
        return "INVALID_PROFILE_VERSION"
    if candidate_version <= current_version:
        return "INVALID_PROFILE_VERSION"
    return None


def promote_council_profile(
    current_profile: Mapping[str, Any],
    candidate_profile: Mapping[str, Any],
    evaluation_report: Mapping[str, Any],
    *,
    profile_path: str | Path = "data/atlas_council_profile.json",
    audit_path: str | Path = "data/audit_changelog.jsonl",
    minimum_samples: int = 100,
    minimum_improvement: float = 0.02,
) -> dict[str, Any]:
    """Promote only a digest-bound, independently evaluated PAPER challenger."""
    if minimum_samples < 1 or not math.isfinite(minimum_improvement) or minimum_improvement <= 0:
        raise ValueError("promotion thresholds must be positive and finite")
    profile_file, audit_file = Path(profile_path), Path(audit_path)
    current, candidate, report = dict(current_profile), dict(candidate_profile), dict(evaluation_report)

    # Refuse dangerous path aliasing, including symlink-resolved aliases.
    if profile_file.resolve() == audit_file.resolve():
        raise ValueError("active profile and audit log must be different files")

    with _LOCK:
        reason = _rejection_reason(current, candidate, report, minimum_samples, minimum_improvement)
        timestamp = datetime.now(timezone.utc).isoformat()
        action = "REJECTED" if reason else "PROMOTION_PREPARED"
        event = {
            "timestamp": timestamp,
            "source": "atlas_council_auto_promoter",
            "action": action,
            "reason": reason or "ALL_GATES_PASSED",
            "previous_version": current.get("version"),
            "candidate_version": candidate.get("version"),
            "candidate_profile_sha256": profile_digest(candidate),
            "sample_size": report.get("sample_size"),
            "execution_environment": report.get("execution_environment"),
            "broker_execution_allowed": False,
        }

        if reason:
            record = _append_audit(audit_file, event)
            return {
                "status": "REJECTED",
                "reason": reason,
                "profile_version": current.get("version"),
                "audit_hash": record["event_hash"],
                "broker_execution_allowed": False,
            }

        # The audit chain is verified and the durable intent is appended BEFORE
        # touching the active profile. Corrupt/unwritable audit storage blocks promotion.
        prepared = _append_audit(audit_file, event)

        if profile_file.exists():
            backup = profile_file.with_name(
                f"{profile_file.stem}_v{current.get('version', 0)}{profile_file.suffix}"
            )
            if not backup.exists():
                _atomic_write(backup, profile_file.read_text(encoding="utf-8"))

        _atomic_write(
            profile_file,
            json.dumps(candidate, indent=2, sort_keys=True, allow_nan=False) + "\n",
        )
        try:
            applied = _append_audit(
                audit_file,
                {
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                    "source": "atlas_council_auto_promoter",
                    "action": "PROMOTION_APPLIED",
                    "reason": "ACTIVE_PROFILE_REPLACED",
                    "candidate_profile_sha256": profile_digest(candidate),
                    "prepared_event_hash": prepared["event_hash"],
                    "broker_execution_allowed": False,
                },
            )
            audit_hash = applied["event_hash"]
            status = "PROMOTED"
        except (OSError, ValueError):
            # The pre-write intent remains durable; report this explicitly rather
            # than claiming the audit trail is fully finalized.
            audit_hash = prepared["event_hash"]
            status = "PROMOTED_AUDIT_FINALIZATION_PENDING"

        return {
            "status": status,
            "reason": "ALL_GATES_PASSED",
            "profile_version": candidate.get("version"),
            "audit_hash": audit_hash,
            "broker_execution_allowed": False,
        }
