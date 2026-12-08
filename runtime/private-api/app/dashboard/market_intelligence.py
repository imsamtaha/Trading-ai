"""Resilient Wall Street market board and financial-news feed for ATLAS.

The feed is intentionally server-side: provider credentials are never sent to
the browser. Data freshness is labelled from configuration because a market-data
vendor plan can be delayed and must not be represented as real-time otherwise.
"""
from __future__ import annotations

import json
import math
import os
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from typing import Any, Callable


class MarketDataProviderError(RuntimeError):
    """Raised when the configured external provider cannot return usable data."""


WALL_STREET_INSTRUMENTS: tuple[dict[str, str], ...] = (
    {"symbol": "SPY", "label": "S&P 500 ETF proxy", "group": "US Equity ETF"},
    {"symbol": "QQQ", "label": "Nasdaq-100 ETF proxy", "group": "US Equity ETF"},
    {"symbol": "DIA", "label": "Dow Jones ETF proxy", "group": "US Equity ETF"},
    {"symbol": "IWM", "label": "Russell 2000 ETF proxy", "group": "US Equity ETF"},
)


class MarketIntelligenceFeed:
    """Fetch and cache a compact market board without blocking MT5 telemetry."""

    def __init__(
        self,
        *,
        api_key: str | None = None,
        http_get: Callable[..., Any] | None = None,
        cache_seconds: int | None = None,
        now: Callable[[], float] | None = None,
    ) -> None:
        self.api_key = (api_key if api_key is not None else os.getenv("ATLAS_FINNHUB_API_KEY", "")).strip()
        self._http_get = http_get or urllib.request.urlopen
        raw_ttl = cache_seconds if cache_seconds is not None else os.getenv("ATLAS_MARKET_CACHE_SECONDS", "60")
        try:
            configured_ttl = int(raw_ttl)
        except (ValueError, TypeError, OverflowError):
            configured_ttl = 60
        self.cache_seconds = min(3600, max(30, configured_ttl))
        self._now = now or time.time
        self._cached_at = 0.0
        self._cached_snapshot: dict[str, Any] | None = None
        self._lock = threading.Lock()

    @property
    def is_configured(self) -> bool:
        return bool(self.api_key)

    def snapshot(self) -> dict[str, Any]:
        """Return a cached provider snapshot or a non-fatal configuration state."""
        if not self.is_configured:
            return self._not_configured()

        with self._lock:
            current = self._now()
            if self._cached_snapshot and current - self._cached_at < self.cache_seconds:
                return {**self._cached_snapshot, "cached": True}

            snapshot = self._fetch_snapshot()
            self._cached_snapshot = snapshot
            self._cached_at = current
            return snapshot

    def _not_configured(self) -> dict[str, Any]:
        return {
            "status": "NOT_CONFIGURED",
            "source": "Finnhub",
            "data_label": "Provider connection required",
            "delayed": True,
            "cached": False,
            "generated_at": _iso_now(),
            "markets": [],
            "news": [],
            "message": "Set ATLAS_FINNHUB_API_KEY to activate the Wall Street board and financial news.",
        }

    def _fetch_snapshot(self) -> dict[str, Any]:
        markets: list[dict[str, Any]] = []
        errors: list[str] = []

        for instrument in WALL_STREET_INSTRUMENTS:
            try:
                quote = self._fetch_json("/quote", {"symbol": instrument["symbol"]})
                if not isinstance(quote, dict):
                    raise MarketDataProviderError("invalid quote format")
                last = _number(quote.get("c"))
                timestamp = _epoch_to_iso(quote.get("t"))
                if last is None or last <= 0 or timestamp is None:
                    raise MarketDataProviderError("missing or invalid quote price/timestamp")
                try:
                    quote_age = max(0, int(self._now() - int(quote["t"])))
                except (TypeError, ValueError, OverflowError):
                    raise MarketDataProviderError("invalid quote timestamp") from None
                markets.append(
                    {
                        **instrument,
                        "last": last,
                        "change": _number(quote.get("d")),
                        "change_percent": _number(quote.get("dp")),
                        "as_of": timestamp,
                        "stale": quote_age > 900,
                        "age_seconds": quote_age,
                    }
                )
            except MarketDataProviderError as exc:
                errors.append(f"{instrument['symbol']}: {exc}")

        news: list[dict[str, Any]] = []
        try:
            raw_news = self._fetch_json("/news", {"category": "general"})
            if not isinstance(raw_news, list):
                raise MarketDataProviderError("provider returned invalid news data")
            news = [
                {
                    "headline": str(item.get("headline", "")).strip(),
                    "source": str(item.get("source", "Market news")).strip(),
                    "url": _safe_news_url(item.get("url")),
                    "summary": str(item.get("summary", "")).strip(),
                    "published_at": _epoch_to_iso(item.get("datetime")),
                }
                for item in raw_news
                if isinstance(item, dict) and str(item.get("headline", "")).strip()
            ][:6]
        except MarketDataProviderError as exc:
            errors.append(f"news: {exc}")

        if not markets:
            return {
                "status": "DEGRADED",
                "source": "Finnhub",
                "data_label": self._data_label(),
                "delayed": self._is_delayed(),
                "cached": False,
                "generated_at": _iso_now(),
                "markets": [],
                "news": news,
                "message": "Market data provider is unavailable. MT5 telemetry remains independent.",
                "errors": errors,
            }

        stale_count = sum(bool(market["stale"]) for market in markets)
        # "LIVE" here denotes available provider data, never real-time exchange prices.
        is_degraded = bool(errors) or stale_count > 0
        message = (
            "Some quotes are older than 15 minutes; check their timestamps and market hours."
            if stale_count else
            "Some provider data could not be refreshed." if errors else None
        )
        return {
            "status": "DEGRADED" if is_degraded else "LIVE",
            "source": "Finnhub",
            "data_label": self._data_label(),
            "delayed": self._is_delayed(),
            "cached": False,
            "generated_at": _iso_now(),
            "markets": markets,
            "news": news,
            "stale_quotes": stale_count,
            "message": message,
            "errors": errors,
        }

    def _fetch_json(self, endpoint: str, params: dict[str, str]) -> Any:
        query = urllib.parse.urlencode({**params, "token": self.api_key})
        request = urllib.request.Request(
            f"https://finnhub.io/api/v1{endpoint}?{query}",
            headers={"Accept": "application/json", "User-Agent": "ATLAS/1.2"},
        )
        try:
            with self._http_get(request, timeout=10) as response:
                raw = response.read(1_000_001)
            if len(raw) > 1_000_000:
                raise MarketDataProviderError("provider response too large")
            data = json.loads(raw.decode("utf-8"))
        except urllib.error.HTTPError as exc:
            # HTTPError includes a URL containing the token; never return its repr.
            raise MarketDataProviderError(f"provider HTTP {exc.code}") from None
        except (urllib.error.URLError, TimeoutError, OSError):
            raise MarketDataProviderError("provider network unavailable") from None
        except (UnicodeDecodeError, json.JSONDecodeError):
            raise MarketDataProviderError("provider returned invalid JSON") from None

        if isinstance(data, dict) and data.get("error"):
            # Provider error bodies may echo account keys. Never forward their text.
            raise MarketDataProviderError("provider rejected request")
        return data

    def _is_delayed(self) -> bool:
        return os.getenv("ATLAS_MARKET_DATA_DELAYED", "true").lower() == "true"

    def _data_label(self) -> str:
        return "Delayed provider data" if self._is_delayed() else "Provider timing unverified"


def _number(value: object) -> float | None:
    if isinstance(value, bool):
        return None
    try:
        numeric = float(value)
        return round(numeric, 6) if math.isfinite(numeric) else None
    except (TypeError, ValueError, OverflowError):
        return None


def _epoch_to_iso(value: object) -> str | None:
    try:
        timestamp = int(value)
        if isinstance(value, bool) or timestamp <= 0:
            return None
        return datetime.fromtimestamp(timestamp, tz=timezone.utc).isoformat()
    except (TypeError, ValueError, OSError, OverflowError):
        return None


def _safe_news_url(value: object) -> str:
    if not isinstance(value, str):
        return ""
    url = value.strip()
    if len(url) > 2048:
        return ""
    try:
        parsed = urllib.parse.urlsplit(url)
        if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password:
            return ""
    except ValueError:
        return ""
    return url


def _iso_now() -> str:
    return datetime.now(timezone.utc).isoformat()
