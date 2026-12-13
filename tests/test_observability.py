from app.performance import observability as telemetry


def setup_function():
    telemetry.clear_samples()


def test_request_snapshot_reports_tail_percentiles_and_errors():
    telemetry.record_request("/health", 200, 10)
    telemetry.record_request("/health", 200, 20)
    telemetry.record_request("/health", 503, 100)
    result = telemetry.snapshot()["routes"]["/health"]
    assert result["count"] == 3
    assert result["p50_ms"] == 20
    assert result["p95_ms"] == 100
    assert result["p99_ms"] == 100
    assert result["5xx_count"] == 1


def test_request_recording_never_accepts_query_string_as_route():
    telemetry.record_request("/health?token=must-not-appear", 200, 1)
    result = telemetry.snapshot()
    assert "must-not-appear" not in str(result)
    assert "unmatched" in result["routes"]


def test_stage_measurement_is_allow_listed_and_request_scoped():
    token = telemetry.begin_request("opaque-random-id")
    try:
        with telemetry.measure_stage("llm"):
            pass
        assert telemetry.snapshot()["stages"]["llm"]["count"] == 1
        try:
            with telemetry.measure_stage("email"):
                pass
            assert False, "unsupported stage should fail"
        except ValueError:
            pass
    finally:
        telemetry.end_request(token)


def test_snapshot_does_not_expose_request_ids_or_unbounded_data():
    token = telemetry.begin_request("sensitive-id-never-exported")
    try:
        with telemetry.measure_stage("db"):
            pass
    finally:
        telemetry.end_request(token)
    assert "sensitive-id-never-exported" not in str(telemetry.snapshot())
