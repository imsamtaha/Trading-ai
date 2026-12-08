"""ATLAS owner dashboard must only receive sanitized, fail-closed AWS PAPER research."""
from __future__ import annotations

import importlib.util
import io
import json
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "runtime/private-api/app/runtime_control/aws_council_research.py"
spec = importlib.util.spec_from_file_location("atlas_aws_council_research_readiness", SOURCE)
assert spec and spec.loader
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
NOW = datetime(2026, 12, 4, 16, 0, tzinfo=timezone.utc)
PREFIX = "research/council-training/sessions/"
KEY = PREFIX + "2026/12/04/20261204T150000Z-uuid.json"


class Missing(Exception):
    response = {"Error": {"Code": "404"}}


class FakeS3:
    def __init__(self, *, input_present=False, reports=None, fail=None, truncated=False):
        self.input_present = input_present
        self.reports = reports if reports is not None else {}
        self.fail = fail
        self.truncated = truncated

    def head_object(self, *, Bucket, Key):
        assert Bucket == "research-test-bucket"
        assert Key == "paper/atlas_council_training.jsonl"
        if self.fail:
            raise RuntimeError("secret aws account and credentials in exception")
        if not self.input_present:
            raise Missing
        return {"ContentLength": 100}

    def list_objects_v2(self, *, Bucket, Prefix, MaxKeys, **kwargs):
        assert Bucket == "research-test-bucket"
        assert Prefix == PREFIX
        assert MaxKeys <= 1000
        objects = [{"Key": key, "LastModified": NOW - timedelta(hours=1)} for key in self.reports]
        return {"Contents": objects, "IsTruncated": self.truncated, "NextContinuationToken": "next" if self.truncated else None}

    def get_object(self, *, Bucket, Key):
        assert Bucket == "research-test-bucket"
        body = json.dumps(self.reports[Key]).encode("utf-8")
        return {"ContentLength": len(body), "Body": io.BytesIO(body)}


def report(status="NO_INPUT", *, settled_examples=0, generated_at=None, model=None):
    return {
        "schema_version": 1,
        "training_environment": "PAPER",
        "mode": "SHADOW_CHALLENGER_ONLY",
        "broker_execution_allowed": False,
        "changes_trade_decision": False,
        "automatic_promotion_allowed": False,
        "active_council_weights_changed": False,
        "generated_at": (generated_at or (NOW-timedelta(hours=1))).isoformat(),
        "status": status,
        "settled_examples": settled_examples,
        "minimum_training_examples": 100,
        "model": model,
        "source_sha256": None,
    }


def read(s3, now=NOW):
    return module.aws_training_readiness(now=now, bucket="research-test-bucket", s3=s3)


def test_unconfigured_never_contacts_aws():
    with patch.dict(os.environ, {"ATLAS_AWS_COUNCIL_RESEARCH_BUCKET": ""}):
        result = module.aws_training_readiness(now=NOW)
    assert result["status"] == "UNCONFIGURED"
    assert result["input_present"] is None
    assert result["settled_examples"] is None
    assert result["broker_execution_allowed"] is False


def test_missing_input_is_not_confused_with_training_result():
    result = read(FakeS3(reports={KEY: report()}))
    assert result["status"] == "NO_INPUT"
    assert result["input_present"] is False
    assert result["settled_examples"] == 0
    assert result["last_session_status"] == "NO_INPUT"
    assert result["automatic_promotion_allowed"] is False


def test_present_input_without_any_session_reports_is_not_ready():
    result = read(FakeS3(input_present=True))
    assert result["status"] == "NO_SESSIONS"
    assert result["input_present"] is True
    assert result["settled_examples"] is None


def test_less_than_one_hundred_examples_never_claims_trained():
    result = read(FakeS3(input_present=True, reports={KEY: report("INSUFFICIENT_DATA", settled_examples=42)}))
    assert result["status"] == "INSUFFICIENT_DATA"
    assert result["settled_examples"] == 42
    assert result["minimum_training_examples"] == 100


def test_challenger_generated_does_not_promote_active_weights():
    model = {"total_examples": 100, "agents": {"technical": {"weight": 1.2, "private": "do-not-expose"}}}
    result = read(FakeS3(input_present=True, reports={KEY: report("CHALLENGER_RESEARCH_GENERATED", settled_examples=100, model=model)}))
    assert result["status"] == "CHALLENGER_RESEARCH_GENERATED"
    assert result["settled_examples"] == 100
    assert result["automatic_promotion_allowed"] is False
    assert result["broker_execution_allowed"] is False
    assert "agents" not in result
    assert "do-not-expose" not in json.dumps(result)


def test_malicious_broker_report_fails_closed_without_echo():
    evil = report("CHALLENGER_RESEARCH_GENERATED", settled_examples=100, model={"secret_key": "LEAK"})
    evil["broker_execution_allowed"] = True
    result = read(FakeS3(input_present=True, reports={KEY: evil}))
    assert result["status"] == "INVALID_REPORT"
    assert result["settled_examples"] is None
    assert "LEAK" not in json.dumps(result)


def test_old_report_is_stale_even_with_positive_challenger():
    old = NOW - timedelta(days=3)
    result = read(FakeS3(input_present=True, reports={KEY: report("CHALLENGER_RESEARCH_GENERATED", settled_examples=100, generated_at=old, model={"agents": {}})}))
    assert result["status"] == "STALE_REPORT"
    assert result["last_session_status"] == "CHALLENGER_RESEARCH_GENERATED"
    assert result["stale"] is True


def test_provider_error_is_unavailable_not_no_input():
    result = read(FakeS3(fail=True))
    assert result["status"] == "UNAVAILABLE"
    assert result["input_present"] is None
    assert "credentials" not in json.dumps(result)


def test_bounded_scan_rejects_unfinished_pagination():
    result = read(FakeS3(input_present=True, reports={KEY: report()}, truncated=True))
    assert result["status"] == "UNAVAILABLE"
