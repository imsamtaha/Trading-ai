"""Offline tests for AWS Council scheduled challenger research; no boto3 calls."""
from __future__ import annotations

import importlib.util
import io
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "ops/aws/council-training/handler.py"
spec = importlib.util.spec_from_file_location("atlas_aws_council_training_handler", SOURCE)
assert spec is not None and spec.loader is not None
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
NOW = datetime(2026, 12, 3, 0, 0, tzinfo=timezone.utc)


class MissingInput(Exception):
    response = {"Error": {"Code": "NoSuchKey"}}


class FakeS3:
    def __init__(self, payload=None):
        self.payload = payload
        self.written = []

    def get_object(self, **args):
        assert args["Key"] == "paper/atlas_council_training.jsonl"
        if self.payload is None:
            raise MissingInput
        return {"ContentLength": len(self.payload), "Body": io.BytesIO(self.payload)}

    def put_object(self, **args):
        self.written.append(args)


def example(n, *, timestamp=None, broker_execution_allowed=False):
    return {
        "timestamp": (timestamp or NOW-timedelta(hours=1)).isoformat(),
        "snapshot_id": f"paper-snapshot-{n}",
        "realized_direction": "BUY" if n % 2 == 0 else "SELL",
        "opinions": [{"agent": "technical", "decision": "BUY", "confidence": 0.68}],
        "execution_environment": "PAPER",
        "broker_execution_allowed": broker_execution_allowed,
    }


def payload(*rows):
    return ("\n".join(json.dumps(row) for row in rows) + "\n").encode("utf-8")


def report_written(client):
    assert len(client.written) == 1
    put = client.written[0]
    assert put["ServerSideEncryption"] == "AES256"
    assert put["Key"].startswith("research/council-training/sessions/")
    return json.loads(put["Body"])


def test_missing_s3_input_stays_safe_without_fake_examples():
    s3 = FakeS3()
    response = module.run_session(s3, "private-research-bucket", now=NOW, request_id="test-1")
    report = report_written(s3)
    assert response["status"] == "NO_INPUT"
    assert report["model"] is None
    assert report["settled_examples"] == 0
    assert report["automatic_promotion_allowed"] is False
    assert response["broker_execution_allowed"] is False


def test_below_training_floor_does_not_create_model():
    s3 = FakeS3(payload(*[example(n) for n in range(20)]))
    response = module.run_session(s3, "private-research-bucket", now=NOW, request_id="test-2")
    report = report_written(s3)
    assert response["status"] == "INSUFFICIENT_DATA"
    assert report["settled_examples"] == 20
    assert report["model"] is None


def test_minimum_settled_paper_examples_generate_isolated_challenger():
    s3 = FakeS3(payload(*[example(n) for n in range(100)]))
    response = module.run_session(s3, "private-research-bucket", now=NOW, request_id="abc123")
    report = report_written(s3)
    assert response["status"] == "CHALLENGER_RESEARCH_GENERATED"
    assert report["model"]["total_examples"] == 100
    assert report["model"]["agents"]["technical"]["samples"] == 100
    assert report["mode"] == "SHADOW_CHALLENGER_ONLY"
    assert report["active_council_weights_changed"] is False
    assert report["changes_trade_decision"] is False
    assert not any(x.startswith("paper-snapshot-") for x in json.loads(s3.written[0]["Body"]).keys())


def test_broker_outcome_or_future_timestamp_rejects_entire_batch():
    for invalid in [example(1, broker_execution_allowed=True), example(1, timestamp=NOW + timedelta(minutes=1))]:
        s3 = FakeS3(payload(example(0), invalid))
        response = module.run_session(s3, "private-research-bucket", now=NOW, request_id="invalid")
        report = report_written(s3)
        assert response["status"] == "INVALID_PAPER_JOURNAL"
        assert report["model"] is None


def test_conflicting_duplicate_snapshot_is_rejected():
    a = example(1)
    b = {**a, "realized_direction": "BUY"}
    s3 = FakeS3(payload(a, b))
    response = module.run_session(s3, "private-research-bucket", now=NOW, request_id="duplicate")
    assert response["status"] == "INVALID_PAPER_JOURNAL"


def test_invalid_size_rejected_before_read():
    s3 = FakeS3(b"x" * (module.MAX_INPUT_BYTES + 1))
    response = module.run_session(s3, "private-research-bucket", now=NOW, request_id="oversize")
    assert response["status"] == "INVALID_INPUT_SIZE"
    assert report_written(s3)["model"] is None


def test_no_secret_or_broker_import_in_runner():
    source = SOURCE.read_text()
    assert "MetaTrader5" not in source
    assert "MT5_PASSWORD" not in source
    assert "order_send" not in source
    assert "broker_execution_allowed" in source
