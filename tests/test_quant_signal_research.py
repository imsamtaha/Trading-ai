import json

import pytest

pd = pytest.importorskip("pandas")
pytest.importorskip("sklearn")

import numpy as np

from atlas_training.quant_signal_research import SYMBOLS, evaluate, load_candles, make_features, split_windows


@pytest.fixture(scope="module")
def candles():
    rng = np.random.default_rng(42)
    start = pd.Timestamp("2025-01-01", tz="UTC")
    frames = []
    for index, symbol in enumerate(SYMBOLS):
        time = pd.date_range(start + pd.Timedelta(hours=index), periods=250, freq="h")
        close = (100 + index) * np.exp(rng.normal(0, 0.01, len(time)).cumsum())
        frames.append(pd.DataFrame({
            "symbol": symbol, "time": time, "open": close, "high": close * 1.01,
            "low": close * 0.99, "close": close, "volume": 10,
        }))
    return pd.concat(frames, ignore_index=True)


def test_walk_forward_uses_shared_cutoffs_and_purges_forward_labels(candles):
    samples = pd.concat([make_features(frame, 4) for _, frame in candles.groupby("symbol")])
    windows = list(split_windows(samples))
    assert [kind for kind, _, _ in windows] == ["walk_forward"] * 5 + ["holdout"]
    for _, train, test in windows:
        assert train["label_time"].max() < test["time"].min()
        assert set(train["symbol"]) == set(test["symbol"]) == set(SYMBOLS)
    assert windows[-2][2]["label_time"].max() < windows[-1][2]["time"].min()


def test_target_does_not_cross_a_missing_hour(candles):
    bars = candles[candles["symbol"] == SYMBOLS[0]].reset_index(drop=True)
    samples = make_features(bars.drop(150), 4)
    assert 145 in samples.index
    assert not samples.index.isin([146, 147, 148, 149, 150]).any()
    assert samples.loc[151, "label_time"] == bars.loc[155, "time"]


def test_duplicate_candle_rejected(candles):
    raw = pd.concat([candles, candles.iloc[[0]]]).to_csv(index=False).encode()
    with pytest.raises(ValueError, match="Duplicate instrument timestamps"):
        load_candles(raw)


def test_synthetic_evaluation_emits_all_models_and_never_promotes(candles):
    report = evaluate(candles.to_csv(index=False).encode(), 1, "SYNTHETIC_OHLCV")
    json.dumps(report, allow_nan=False)
    assert len(report["walk_forward"]) == 5
    assert set(report["holdout"]["classification"]) == {
        "majority_baseline", "LogisticRegression", "RandomForestClassifier", "GradientBoostingClassifier",
    }
    assert set(report["holdout"]["regression"]) == {"mean_baseline", "Ridge", "RandomForestRegressor"}
    assert report["broker_execution_allowed"] is False
    assert report["live_trading_enabled"] is False
    assert report["automatic_promotion_allowed"] is False
