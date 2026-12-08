"""Sanitized, read-only AWS Council PAPER research status for owner API.

Reads only one private journal HEAD and bounded versioned session reports.
Never returns S3 resource names, object keys, model internals or credentials.
No AWS call is made unless ATLAS_AWS_COUNCIL_RESEARCH_BUCKET is configured.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
import json
import os
from typing import Any

INPUT_KEY = "paper/atlas_council_training.jsonl"
REPORT_PREFIX = "research/council-training/sessions/"
MAX_REPORT_BYTES = 64 * 1024
MAX_LIST_PAGES = 10
MAX_REPORT_AGE = timedelta(hours=48)
VALID_REPORT_STATUSES = frozenset({
    "NO_INPUT", "INSUFFICIENT_DATA", "CHALLENGER_RESEARCH_GENERATED",
    "INVALID_INPUT_SIZE", "INVALID_PAPER_JOURNAL",
})


def _base(status: str) -> dict[str, Any]:
    return {
        "status": status,
        "source": "AWS_PRIVATE_S3_RESEARCH",
        "input_present": None,
        "settled_examples": None,
        "minimum_training_examples": 100,
        "generated_at": None,
        "last_session_status": None,
        "stale": None,
        "training_environment": "PAPER",
        "automatic_promotion_allowed": False,
        "broker_execution_allowed": False,
        "active_council_weights_changed": False,
    }


def _missing_key(exc: Exception) -> bool:
    try:
        code = exc.response["Error"]["Code"]
        return str(code) in {"404", "NoSuchKey", "NotFound"}
    except (AttributeError, KeyError, TypeError):
        return False


def _timestamp(value: Any) -> datetime | None:
    if not isinstance(value, str):
        return None
    try:
        stamp = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    return stamp.astimezone(timezone.utc) if stamp.tzinfo else None


def _is_count(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and 0 <= value <= 100_000


def _validated_report(payload: Any, now: datetime) -> dict[str, Any] | None:
    if not isinstance(payload, dict):
        return None
    for key in (
        "broker_execution_allowed",
        "automatic_promotion_allowed",
        "active_council_weights_changed",
        "changes_trade_decision",
    ):
        if payload.get(key) is not False:
            return None
    if (payload.get("schema_version") != 1
        or payload.get("training_environment") != "PAPER"
        or payload.get("mode") != "SHADOW_CHALLENGER_ONLY"
        or payload.get("status") not in VALID_REPORT_STATUSES):
        return None
    count = payload.get("settled_examples")
    minimum = payload.get("minimum_training_examples")
    if not _is_count(count) or not _is_count(minimum) or minimum < 1:
        return None
    at = _timestamp(payload.get("generated_at"))
    if at is None or at > now + timedelta(minutes=1):
        return None
    status = payload["status"]
    if status == "CHALLENGER_RESEARCH_GENERATED":
        if count < minimum or not isinstance(payload.get("model"), dict):
            return None
    elif payload.get("model") is not None:
        return None
    if status == "NO_INPUT" and count != 0:
        return None
    return {
        "settled_examples": count,
        "minimum_training_examples": minimum,
        "generated_at": at.isoformat(),
        "last_session_status": status,
        "stale": now - at > MAX_REPORT_AGE,
    }


def aws_training_readiness(
    *, now: datetime | None = None, bucket: str | None = None, s3: Any = None
) -> dict[str, Any]:
    """Read a bounded status snapshot; never fetch the journal or publish model data."""
    resolved_bucket = (bucket if bucket is not None else os.getenv("ATLAS_AWS_COUNCIL_RESEARCH_BUCKET", "")).strip()
    if not resolved_bucket:
        return _base("UNCONFIGURED")
    now = now or datetime.now(timezone.utc)
    if not isinstance(now, datetime) or now.tzinfo is None:
        return _base("UNAVAILABLE")

    try:
        if s3 is None:
            # Importing boto3 is optional for installations without an AWS integration.
            import boto3
            from botocore.config import Config

            s3 = boto3.client(
                "s3",
                region_name=os.getenv("ATLAS_AWS_COUNCIL_RESEARCH_REGION", "us-east-1"),
                config=Config(connect_timeout=1, read_timeout=2, retries={"max_attempts": 1}),
            )

        result = _base("UNAVAILABLE")
        try:
            s3.head_object(Bucket=resolved_bucket, Key=INPUT_KEY)
            result["input_present"] = True
        except Exception as exc:
            if not _missing_key(exc):
                raise
            result["input_present"] = False

        latest = None
        latest_modified = None
        continuation = None
        for _ in range(MAX_LIST_PAGES):
            args = {"Bucket": resolved_bucket, "Prefix": REPORT_PREFIX, "MaxKeys": 1000}
            if continuation is not None:
                args["ContinuationToken"] = continuation
            page = s3.list_objects_v2(**args)
            for entry in page.get("Contents", []):
                key = entry.get("Key")
                modified = entry.get("LastModified")
                if not isinstance(key, str) or not key.startswith(REPORT_PREFIX) or not key.endswith(".json"):
                    continue
                if not isinstance(modified, datetime) or modified.tzinfo is None:
                    continue
                if latest is None or modified > latest_modified:
                    latest, latest_modified = key, modified
            if not page.get("IsTruncated"):
                break
            token = page.get("NextContinuationToken")
            if not isinstance(token, str) or not token or token == continuation:
                return _base("UNAVAILABLE")
            continuation = token
        else:
            # Never treat an incomplete scan as the latest report.
            return _base("UNAVAILABLE")

        if latest is None:
            result["status"] = "NO_INPUT" if result["input_present"] is False else "NO_SESSIONS"
            return result

        obj = s3.get_object(Bucket=resolved_bucket, Key=latest)
        length = obj.get("ContentLength")
        if not isinstance(length, int) or length < 0 or length > MAX_REPORT_BYTES:
            result["status"] = "INVALID_REPORT"
            return result
        raw = obj["Body"].read(MAX_REPORT_BYTES + 1)
        if len(raw) > MAX_REPORT_BYTES:
            result["status"] = "INVALID_REPORT"
            return result
        payload = json.loads(
            raw.decode("utf-8"),
            parse_constant=lambda value: (_ for _ in ()).throw(ValueError("invalid number")),
        )
        report = _validated_report(payload, now)
        if report is None:
            result["status"] = "INVALID_REPORT"
            return result
        result.update(report)
        result["status"] = "STALE_REPORT" if report["stale"] else report["last_session_status"]
        return result
    except (Exception):
        # Credentials, access details and S3 keys must never reach the browser.
        return _base("UNAVAILABLE")
