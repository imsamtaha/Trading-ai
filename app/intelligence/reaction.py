from datetime import datetime, timezone
from math import isfinite


class MarketReactionEngine:

    HORIZONS = {
        "15m": 15 * 60,
        "1h": 60 * 60,
        "4h": 4 * 60 * 60,
        "24h": 24 * 60 * 60,
    }

    @staticmethod
    def timestamp_seconds(value, *, milliseconds=False):
        """Parse Unix seconds (or explicit milliseconds) and ISO-8601 UTC instants."""
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            result = value / 1000 if milliseconds else float(value)
        else:
            text = str(value)
            dt = datetime.fromisoformat(text[:-1] + "+00:00" if text.endswith("Z") else text)
            result = dt.replace(tzinfo=dt.tzinfo or timezone.utc).timestamp()
        if not isfinite(result):
            raise ValueError("Timestamp must be finite")
        return result

    def analyze(self, event_timestamp, candles, *, as_of=None):
        """Measure event reactions, optionally using only closes observable by as_of.

        Point-in-time evaluation requires close_time (numeric milliseconds) or
        timestamp (numeric seconds). Open times alone do not establish that a
        candle close was available. Legacy callers can still supply open_time.
        """
        if not candles:
            return {"status": "NO_DATA"}

        event = self.timestamp_seconds(event_timestamp)
        cutoff = self.timestamp_seconds(as_of) if as_of is not None else None
        if cutoff is not None and event > cutoff:
            return {"status": "EVENT_AFTER_SNAPSHOT"}

        observations = []
        time_fields = ("open_time", "close_time", "timestamp") if cutoff is None else ("close_time", "timestamp")
        for index, candle in enumerate(candles):
            for field in time_fields:
                value = candle.get(field)
                if value is None:
                    continue
                recorded = self.timestamp_seconds(value, milliseconds=field != "timestamp")
                if cutoff is None or recorded <= cutoff:
                    price = float(candle["close"])
                    if isfinite(price):
                        observations.append((recorded, index, price))
                break
        observations.sort()

        if cutoff is None:
            baseline = min(observations, key=lambda bar: (abs(bar[0] - event), bar[1]), default=None)
        else:
            baseline = next((bar for bar in reversed(observations) if bar[0] <= event), None)
        if baseline is None:
            return {"status": "EVENT_NOT_FOUND"}

        baseline_time, baseline_index, event_price = baseline
        horizon_start = event if cutoff is not None else baseline_time
        reactions = {}
        for name, seconds in self.HORIZONS.items():
            target = horizon_start + seconds
            close = next((bar for bar in observations if bar[0] >= target), None)
            price = close[2] if close else None
            reactions[name] = {
                "price": price,
                "return_percent": (
                    round((price - event_price) / event_price * 100, 4)
                    if price is not None and event_price != 0 else None
                ),
            }
            if cutoff is not None:
                reactions[name]["observed_at_unix"] = close[0] if close else None

        return {
            "status": "OK",
            "event_timestamp": event_timestamp,
            "event_candle_index": baseline_index,
            "event_price": event_price,
            "reactions": reactions,
        }


def classify_reaction(
    return_percent,
    threshold=0.25,
):
    """
    Classify market reaction.

    threshold is percentage movement.
    """

    if return_percent is None:
        return "UNKNOWN"

    if return_percent >= threshold:
        return "BULLISH"

    if return_percent <= -threshold:
        return "BEARISH"

    return "NEUTRAL"


if __name__ == "__main__":

    candles = []

    base_time = (
        1750000000000
    )

    base_price = 100000.0

    for i in range(30):

        candles.append({
            "open_time": (
                base_time
                + i * 60 * 60 * 1000
            ),
            "open": base_price,
            "high": base_price + 100,
            "low": base_price - 100,
            "close": base_price,
            "volume": 1.0,
        })

        base_price += 100

    event_time = (
        datetime.fromtimestamp(
            base_time / 1000,
            tz=timezone.utc,
        ).isoformat()
    )

    engine = MarketReactionEngine()

    result = engine.analyze(
        event_timestamp=event_time,
        candles=candles,
    )

    print()
    print(
        "MARKET REACTION TEST"
    )
    print("=" * 40)
    print(result)

    print()
    print(
        "1H CLASSIFICATION:"
    )

    one_hour = result[
        "reactions"
    ]["1h"]["return_percent"]

    print(
        classify_reaction(one_hour)
    )
