"""Scheduled offline ATLAS Council challenger training on settled PAPER examples.

Input is a private S3 JSONL export from the existing Council journal. This
Lambda has no MT5, FxPro, order, dashboard-user or active-profile access.
Only a versioned challenger *research* report is written to private S3.
"""
from __future__ import annotations

import hashlib
import json
import os
from datetime import datetime, timezone
from typing import Any

MAX_INPUT_BYTES = 8 * 1024 * 1024
MAX_EXAMPLES = 100_000
MIN_TRAINING_EXAMPLES = 100
INPUT_KEY = "paper/atlas_council_training.jsonl"
OUTPUT_PREFIX = "research/council-training/sessions/"


def run_session(s3: Any, bucket: str, *, now: datetime, request_id: str) -> dict[str, Any]:
    if not bucket:
        raise ValueError("ATLAS_COUNCIL_BUCKET must be configured")
    if now.tzinfo is None:
        raise ValueError("timezone-aware current time required")
    report: dict[str, Any] = {
        "schema_version": 1,
        "training_environment": "PAPER",
        "mode": "SHADOW_CHALLENGER_ONLY",
        "broker_execution_allowed": False,
        "changes_trade_decision": False,
        "automatic_promotion_allowed": False,
        "active_council_weights_changed": False,
        "generated_at": now.astimezone(timezone.utc).isoformat(),
        "status": "NO_INPUT",
        "settled_examples": 0,
        "minimum_training_examples": MIN_TRAINING_EXAMPLES,
        "model": None,
        "source_sha256": None,
    }
    try:
        obj = s3.get_object(Bucket=bucket, Key=INPUT_KEY)
    except Exception as exc:
        # Only a genuine S3 missing-object response means NO_INPUT.
        code = getattr(getattr(exc, "response", {}).get("Error", {}), "get", lambda _: None)("Code")
        if code not in ("NoSuchKey", "404"):
            raise
        obj = None
    if obj:
        length = obj.get("ContentLength")
        if not isinstance(length, int) or length < 0 or length > MAX_INPUT_BYTES:
            report["status"] = "INVALID_INPUT_SIZE"
        else:
            raw = obj["Body"].read(MAX_INPUT_BYTES + 1)
            if len(raw) > MAX_INPUT_BYTES:
                report["status"] = "INVALID_INPUT_SIZE"
            else:
                # The packaged copy comes from the canonical repository module.
                try:
                    from council_training import AtlasCouncilTrainer, PaperTrainingExample, merge_training_examples
                except ModuleNotFoundError as exc:
                    # Repository tests use the canonical package; Lambda zip uses its copied module.
                    if exc.name != "council_training":
                        raise
                    from app.intelligence.council_training import (
                        AtlasCouncilTrainer, PaperTrainingExample, merge_training_examples,
                    )
                seen = []
                try:
                    for n, line in enumerate(raw.decode("utf-8-sig").splitlines(), 1):
                        if not line.strip():
                            continue
                        if len(seen) >= MAX_EXAMPLES:
                            raise ValueError("too many examples")
                        row = json.loads(line, parse_constant=lambda value: (_ for _ in ()).throw(ValueError("nonfinite numeric")))
                        if not isinstance(row, dict) or row.get("execution_environment") != "PAPER" or row.get("broker_execution_allowed") is not False:
                            raise ValueError("PAPER-only provenance is required")
                        when = datetime.fromisoformat(str(row["timestamp"]).replace("Z", "+00:00"))
                        if when.tzinfo is None or when.astimezone(timezone.utc) > now:
                            raise ValueError("invalid or future example timestamp")
                        seen.append(PaperTrainingExample.from_dict(row))
                    unique = merge_training_examples(seen)
                    report["settled_examples"] = len(unique)
                    report["source_sha256"] = hashlib.sha256(raw).hexdigest()
                    if len(unique) < MIN_TRAINING_EXAMPLES:
                        report["status"] = "INSUFFICIENT_DATA"
                    else:
                        profile = AtlasCouncilTrainer(minimum_samples=MIN_TRAINING_EXAMPLES).fit(unique)
                        report["status"] = "CHALLENGER_RESEARCH_GENERATED"
                        report["model"] = {
                            "version": profile["version"],
                            "training_environment": profile["training_environment"],
                            "broker_execution_allowed": False,
                            "total_examples": profile["total_examples"],
                            "agents": profile["agents"],
                        }
                except (KeyError, TypeError, ValueError, UnicodeError):
                    report["status"] = "INVALID_PAPER_JOURNAL"
                    report["model"] = None
                    report["source_sha256"] = None
    # Names include time and the actual AWS request ID; never overwrite active profiles.
    safe_id = "".join(ch for ch in request_id if ch.isalnum() or ch == "-")[:80] or "unknown"
    key = OUTPUT_PREFIX + now.strftime("%Y/%m/%d/%Y%m%dT%H%M%SZ-") + safe_id + ".json"
    s3.put_object(
        Bucket=bucket, Key=key,
        Body=(json.dumps(report, sort_keys=True, allow_nan=False) + "\n").encode("utf-8"),
        ContentType="application/json", ServerSideEncryption="AES256",
    )
    return {"status": report["status"], "output_key": key, "settled_examples": report["settled_examples"], "broker_execution_allowed": False, "automatic_promotion_allowed": False}


def lambda_handler(_event: dict[str, Any], context: Any) -> dict[str, Any]:
    # Imported only on invocation: tests inject a fake S3 client, no cloud calls.
    import boto3
    return run_session(
        boto3.client("s3"),
        os.getenv("ATLAS_COUNCIL_BUCKET", ""),
        now=datetime.now(timezone.utc),
        request_id=str(getattr(context, "aws_request_id", "scheduled")),
    )
