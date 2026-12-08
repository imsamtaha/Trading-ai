"""Run the ATLAS OHLCV study offline and emit review metrics. No runtime writes."""
from __future__ import annotations

import argparse
import hashlib
from io import BytesIO
import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.dummy import DummyClassifier, DummyRegressor
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier, RandomForestRegressor
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.metrics import (
    accuracy_score, f1_score, mean_absolute_error, precision_score, r2_score,
    recall_score, roc_auc_score, root_mean_squared_error,
)
from sklearn.model_selection import TimeSeriesSplit
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

SYMBOLS = ("XAUUSD", "XAGUSD", "NATGAS", "EURUSD", "XRPUSD", "SOLUSD")
PRICES = ("open", "high", "low", "close")
NUMERIC_COLUMNS = [*PRICES, "volume"]


def load_candles(raw: bytes) -> pd.DataFrame:
    """Validate a consolidated H1 export with normalized instrument names."""
    candles = pd.read_csv(BytesIO(raw))
    required = {"symbol", "time", *NUMERIC_COLUMNS}
    if missing := required - set(candles):
        raise ValueError(f"Missing CSV columns: {', '.join(sorted(missing))}")
    candles = candles.loc[:, ["symbol", "time", *NUMERIC_COLUMNS]].copy()
    candles["symbol"] = candles["symbol"].astype("string").str.strip().str.upper()
    if candles["symbol"].isna().any() or set(candles["symbol"]) != set(SYMBOLS):
        raise ValueError(f"Expected exactly these instruments: {', '.join(SYMBOLS)}")
    candles["time"] = pd.to_datetime(candles["time"], utc=True, errors="raise", format="mixed")
    if candles["time"].isna().any() or not candles["time"].eq(candles["time"].dt.floor("h")).all():
        raise ValueError("Use UTC timestamps aligned to the hour")
    if candles.duplicated(["symbol", "time"]).any():
        raise ValueError("Duplicate instrument timestamps")

    candles[NUMERIC_COLUMNS] = candles[NUMERIC_COLUMNS].apply(pd.to_numeric, errors="raise")
    if not np.isfinite(candles[NUMERIC_COLUMNS].to_numpy()).all():
        raise ValueError("OHLCV values must be finite")
    if (candles[list(PRICES)] <= 0).any().any() or (candles["volume"] < 0).any():
        raise ValueError("Prices must be positive and volume must be nonnegative")
    if ((candles["high"] < candles[["open", "close", "low"]].max(axis=1)) |
            (candles["low"] > candles[["open", "close", "high"]].min(axis=1))).any():
        raise ValueError("OHLC consistency check failed")
    return candles.sort_values("time")


def make_features(bars: pd.DataFrame, horizon_hours: int) -> pd.DataFrame:
    close, volume = bars["close"], bars["volume"]
    change = close.diff()
    gains = change.clip(lower=0).rolling(14).mean()
    losses = (-change.clip(upper=0)).rolling(14).mean()
    rsi = 100 * gains / (gains + losses)
    rsi = rsi.mask((gains + losses).eq(0), 50)
    volume_window = volume.rolling(30)
    volume_sd = volume_window.std()
    volume_z = ((volume - volume_window.mean()) / volume_sd).mask(volume_sd.eq(0), 0)
    sma_10 = close.rolling(10).mean()
    sma_30 = close.rolling(30).mean()
    ema_12 = close.ewm(span=12, adjust=False).mean()
    ema_26 = close.ewm(span=26, adjust=False).mean()
    returns = close.pct_change()
    label_time = bars["time"].shift(-horizon_hours)
    consecutive = label_time.eq(bars["time"] + pd.Timedelta(hours=horizon_hours))
    features = pd.DataFrame({
        "symbol": bars["symbol"], "time": bars["time"],
        "ret_1": returns, "ret_3": close.pct_change(3), "ret_6": close.pct_change(6),
        "sma_10": sma_10, "sma_30": sma_30, "sma_ratio": sma_10 / sma_30,
        "ema_12": ema_12, "ema_26": ema_26, "macd": ema_12 - ema_26,
        "rsi_14": rsi, "vol_10": returns.rolling(10).std(), "vol_30": returns.rolling(30).std(),
        "range": (bars["high"] - bars["low"]) / close, "volume_z": volume_z,
        "momentum_10": close.pct_change(10), "label_time": label_time.where(consecutive),
        "forward_return": (close.shift(-horizon_hours) / close - 1).where(consecutive),
    })
    return features.replace([np.inf, -np.inf], np.nan).dropna()


def split_windows(samples: pd.DataFrame):
    """Use shared cutoffs across instruments and purge labels at each cutoff."""
    timestamps = pd.Index(samples["time"].unique()).sort_values()
    boundary = int(len(timestamps) * 0.8)
    if len(timestamps) < 150:
        raise ValueError("Need at least 150 eligible hourly timestamps")
    development = timestamps[:boundary]
    for train, test in TimeSeriesSplit(n_splits=5).split(development):
        yield ("walk_forward", samples.loc[samples["label_time"] < development[test[0]]],
               samples.loc[samples["time"].isin(development[test]) &
                           (samples["label_time"] < timestamps[test[-1] + 1])])
    cutoff = timestamps[boundary]
    yield ("holdout", samples.loc[samples["label_time"] < cutoff],
           samples.loc[samples["time"] >= cutoff])


def score_window(train: pd.DataFrame, test: pd.DataFrame, inputs: pd.DataFrame) -> dict:
    minimum = 5
    if any(frame.groupby("symbol").size().reindex(SYMBOLS, fill_value=0).min() < minimum
           for frame in (train, test)):
        raise ValueError(f"Every split needs at least {minimum} rows per instrument")
    x_train, x_test = inputs.loc[train.index], inputs.loc[test.index]
    train_up = train["forward_return"] > 0
    test_up = test["forward_return"] > 0
    if train_up.nunique() != 2 or test_up.nunique() != 2:
        raise ValueError("Every split needs both direction classes")

    classifiers = {
        "majority_baseline": DummyClassifier(strategy="most_frequent"),
        "LogisticRegression": make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000)),
        "RandomForestClassifier": RandomForestClassifier(n_estimators=100, random_state=42),
        "GradientBoostingClassifier": GradientBoostingClassifier(random_state=42),
    }
    regressors = {
        "mean_baseline": DummyRegressor(),
        "Ridge": make_pipeline(StandardScaler(), Ridge()),
        "RandomForestRegressor": RandomForestRegressor(n_estimators=100, random_state=42),
    }
    classification = {}
    for name, model in classifiers.items():
        model.fit(x_train, train_up)
        predicted = model.predict(x_test)
        by_symbol = test.assign(correct=predicted == test_up.to_numpy()).groupby("symbol")["correct"].mean()
        classification[name] = {
            "accuracy": accuracy_score(test_up, predicted),
            "precision": precision_score(test_up, predicted, zero_division=0),
            "recall": recall_score(test_up, predicted, zero_division=0),
            "f1": f1_score(test_up, predicted, zero_division=0),
            "roc_auc": roc_auc_score(test_up, model.predict_proba(x_test)[:, 1]),
            "instrument_accuracy": by_symbol.to_dict(),
        }
    regression = {}
    for name, model in regressors.items():
        model.fit(x_train, train["forward_return"])
        actual = test["forward_return"]
        predicted = model.predict(x_test)
        regression[name] = {
            "rmse": root_mean_squared_error(actual, predicted),
            "mae": mean_absolute_error(actual, predicted),
            "r2": r2_score(actual, predicted, force_finite=False) if actual.nunique() > 1 else None,
        }
    return {
        "training_rows": len(train), "test_rows": len(test),
        "training_last_label_time": train["label_time"].max().isoformat(),
        "test_start_time": test["time"].min().isoformat(),
        "test_end_time": test["time"].max().isoformat(),
        "classification": classification, "regression": regression,
    }


def evaluate(raw: bytes, horizon_hours: int, source: str) -> dict:
    candles = load_candles(raw)
    samples = pd.concat([make_features(group, horizon_hours) for _, group in candles.groupby("symbol")])
    samples = samples.sort_values("time").reset_index(drop=True)
    inputs = pd.get_dummies(samples.drop(columns=["time", "label_time", "forward_return"]), dtype=float)
    folds = []
    for kind, train, test in split_windows(samples):
        scores = score_window(train, test, inputs)
        if kind == "walk_forward":
            folds.append(scores)
        else:
            holdout = scores
    return {
        "schema_version": 1,
        "source_kind": source,
        "source_sha256": hashlib.sha256(raw).hexdigest(),
        "mode": "PAPER_RESEARCH_ONLY",
        "reviewers": ["STC-04", "STC-09"],
        "horizon_hours": horizon_hours,
        "input_rows": len(candles),
        "usable_rows": len(samples),
        "walk_forward": folds,
        "holdout": holdout,
        "broker_execution_allowed": False,
        "live_trading_enabled": False,
        "automatic_promotion_allowed": False,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", type=Path, required=True, help="Private consolidated hourly OHLCV export")
    parser.add_argument("--source", choices=("MT5_DEMO_OPERATOR_EXPORT", "SYNTHETIC_OHLCV"), required=True)
    parser.add_argument("--horizon-hours", type=int, choices=(1, 4, 24), default=1)
    args = parser.parse_args()
    try:
        report = evaluate(args.csv.read_bytes(), args.horizon_hours, args.source)
        output = json.dumps(report, indent=2, allow_nan=False)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(output)


if __name__ == "__main__":
    main()
