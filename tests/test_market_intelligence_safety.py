"""Offline regressions: Finnhub quote freshness and provider-secret boundaries."""
from __future__ import annotations

import json
from pathlib import Path
from urllib.error import HTTPError

import pytest

from app.dashboard.market_intelligence import (
    MarketIntelligenceFeed, _epoch_to_iso, _number, _safe_news_url,
)

ROOT = Path(__file__).resolve().parents[1]
NOW = 1_700_000_010
KEY = "should-never-appear-in-api-response-ATLAS"


class Response:
    def __init__(self, obj):
        self.raw = json.dumps(obj).encode("utf-8")

    def read(self, size=-1):
        return self.raw[:size]

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False


def feed_with_responses(*responses, cache_seconds=30, now=NOW):
    pending = iter(responses)
    return MarketIntelligenceFeed(
        api_key=KEY,
        http_get=lambda *_args, **_kwargs: Response(next(pending)),
        cache_seconds=cache_seconds,
        now=lambda: now,
    )


def test_http_error_does_not_expose_key_in_errors():
    def rejects(request, **_kwargs):
        raise HTTPError(
            request.full_url, 403, "authentication failed: " + KEY, hdrs=None, fp=None,
        )
    feed = MarketIntelligenceFeed(api_key=KEY, http_get=rejects, now=lambda: NOW)
    result = feed.snapshot()
    assert result["status"] == "DEGRADED"
    assert KEY not in json.dumps(result)
    assert all(error.endswith("provider HTTP 403") for error in result["errors"])


def test_provider_error_body_does_not_expose_key():
    feed = feed_with_responses(
        *([{"error": f"invalid key: {KEY}"}] * 5)
    )
    result = feed.snapshot()
    assert result["status"] == "DEGRADED"
    assert KEY not in json.dumps(result)
    assert all("provider rejected request" in error for error in result["errors"])


def test_malformed_prices_and_quote_shapes_degrade_without_crash():
    feed = feed_with_responses(
        [],  # The provider sometimes sends an unexpected object type.
        {"c": "NaN", "t": NOW},
        {"c": 100.0, "t": 0},
        {"c": 101.2, "t": NOW, "dp": "Infinity"},
        [{"headline": "Safe", "url": "javascript:alert(1)", "datetime": NOW}],
    )
    result = feed.snapshot()
    assert result["status"] == "DEGRADED"
    assert len(result["markets"]) == 1
    assert result["markets"][0]["change_percent"] is None
    assert result["news"][0]["url"] == ""


def test_quotes_disclose_staleness_and_etf_proxy():
    old = NOW - 3600
    feed = feed_with_responses(
        *([{"c": 100.0, "dp": 0.5, "t": old}] * 4),
        [{"headline": "News", "url": "https://news.example.com/story", "datetime": NOW}],
    )
    state = feed.snapshot()
    assert state["status"] == "DEGRADED"
    assert state["stale_quotes"] == 4
    assert all(row["stale"] and row["age_seconds"] == 3600 for row in state["markets"])
    assert all("ETF proxy" in row["label"] for row in state["markets"])
    assert state["news"][0]["url"] == "https://news.example.com/story"


def test_fresh_market_data_is_available_but_never_claims_verified_realtime(monkeypatch):
    monkeypatch.setenv("ATLAS_MARKET_DATA_DELAYED", "false")
    feed = feed_with_responses(
        *([{"c": 100.0, "dp": 0.5, "t": NOW}] * 4), [],
    )
    state = feed.snapshot()
    assert state["status"] == "LIVE"  # Provider available, not real-time guarantee.
    assert state["stale_quotes"] == 0
    assert state["data_label"] == "Provider timing unverified"


def test_invalid_config_and_invalid_numbers_are_safe(monkeypatch):
    monkeypatch.setenv("ATLAS_MARKET_CACHE_SECONDS", "oops")
    assert MarketIntelligenceFeed(api_key="").cache_seconds == 60
    assert _number(float("nan")) is None
    assert _number(float("inf")) is None
    assert _number(True) is None
    assert _epoch_to_iso(10**100) is None
    assert _safe_news_url("javascript:alert(1)") == ""
    assert _safe_news_url("https://[unmatched") == ""


def test_source_and_deployed_runtime_are_synchronized():
    first = (ROOT / "app/dashboard/market_intelligence.py").read_bytes()
    second = (ROOT / "runtime/private-api/app/dashboard/market_intelligence.py").read_bytes()
    assert first == second
