"""Guarded, auditable promotion of ATLAS Council PAPER profiles.

This module never connects to a broker and never authorizes order execution.
Candidate evidence must be out-of-sample PAPER evidence from real, provenance-
verified market observations supplied by the existing evaluation pipeline.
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


def _finite_metric(report: Mapping[str, Any], key: str) -> float:
    try:
        value = float(report[key])
    except (KeyError, TypeError, ValueError) as exc:
        raise ValueError(f"{key} must be a finite number") from exc
    if not math.isfinite(value):
        raise ValueError(f"{key} must be a finite number")
    return value


def _canonical(payload: Mapping[str, Any]) -> str:
    return json.dumps(dict(payload), sort_keys=True, separators=(",", ":"), allow_nan=False)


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


def _append_audit(path: Path, event: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    previous_hash = "GENESIS"
    if path.exists():
        with path.open("r", encoding="utf-8") as handle:
            for line_number, line in enumerate(handle, 1):
                if not line.strip():
                    continue
                try:
                    previous = json.loads(line)
                except json.JSONDecodeError as exc:
                    raise ValueError(f"Audit log is corrupt at line {line_number}") from exc
                supplied = previous.get("event_hash")
                body = {key: value for key, value in previous.items() if key != "event_hash"}
                expected = hashlib.sha256(_canonical(body).encode("utf-8")).hexdigest()
                if supplied != expected:
                    raise ValueError(f"Audit hash-chain verification failed at line {line_number}")
                previous_hash = supplied
    event["previous_hash"] = previous_hash
    event["event_hash"] = hashlib.sha256(_canonical(event).encode("utf-8")).hexdigest()
    encoded = _canonical(event) + "\n"
    with path.open("a", encoding="utf-8") as handle:
        handle.write(encoded)
        handle.flush()
        os.fsync(handle.fileno())


def _reason(current: Mapping[str, Any], candidate: Mapping[str, Any],
            report: Mapping[str, Any], minimum_samples: int,
            minimum_improvement: float) -> str | None:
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

    incumbent_accuracy = _finite_metric(report, "incumbent_accuracy")
    candidate_accuracy = _finite_metric(report, "candidate_accuracy")
    incumbent_drawdown = _finite_metric(report, "incumbent_max_drawdown_pct")
    candidate_drawdown = _finite_metric(report, "candidate_max_drawdown_pct")
    if not all(0 <= x <= 1 for x in (incumbent_accuracy, candidate_accuracy)):
        raise ValueError("accuracy metrics must be between 0 and 1")
    if incumbent_drawdown < 0 or candidate_drawdown < 0:
        raise ValueError("drawdown metrics must be non-negative")
    if candidate_accuracy - incumbent_accuracy < minimum_improvement:
        return "IMPROVEMENT_BELOW_THRESHOLD"
    if candidate_drawdown > incumbent_drawdown:
        return "RISK_REGRESSION"

    checks = report.get("risk_checks")
    if not isinstance(checks, Mapping) or any(checks.get(name) != "PASS" for name in _REQUIRED_RISK_CHECKS):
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
    """Promote a candidate only when every evidence, quality and risk gate passes.

    The improvement threshold is an absolute accuracy-point delta (0.02 = 2
    percentage points), not a relative percentage. Rejections are also audited.
    """
    if minimum_samples < 1 or not math.isfinite(minimum_improvement) or minimum_improvement <= 0:
        raise ValueError("promotion thresholds must be positive and finite")
    profile_file, audit_file = Path(profile_path), Path(audit_path)
    current, candidate, report = dict(current_profile), dict(candidate_profile), dict(evaluation_report)

    with _LOCK:
        reason = _reason(current, candidate, report, minimum_samples, minimum_improvement)
        status = "REJECTED" if reason else "PROMOTED"
        timestamp = datetime.now(timezone.utc).isoformat()
        event: dict[str, Any] = {
            "timestamp": timestamp,
            "source": "auto_promoter",
            "action": status,
            "reason": reason or "ALL_GATES_PASSED",
            "previous_version": current.get("version"),
            "candidate_version": candidate.get("version"),
            "sample_size": report.get("sample_size"),
            "incumbent_accuracy": report.get("incumbent_accuracy"),
            "candidate_accuracy": report.get("candidate_accuracy"),
            "minimum_improvement": minimum_improvement,
            "execution_environment": report.get("execution_environment"),
            "broker_execution_allowed": False,
        }

        if reason is None:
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

        _append_audit(audit_file, event)
        return {
            "status": status,
            "reason": event["reason"],
            "profile_version": candidate.get("version") if reason is None else current.get("version"),
            "audit_hash": event["event_hash"],
            "broker_execution_allowed": False,
        }
