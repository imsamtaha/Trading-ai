from pathlib import Path
import json
import subprocess
import sys
import tempfile
import unittest

from app.intelligence.council_snapshot import evaluate_council_snapshot
from app.intelligence.decision.engine import DecisionInput, UnifiedDecisionEngine
from app.intelligence.reaction import MarketReactionEngine


def snapshot(direction="LONG", trend=0.9):
    return {
        "execution_environment": "PAPER",
        "broker_execution_allowed": False,
        "symbol": "XAUUSD",
        "snapshot_id": "test-snapshot",
        "as_of": "2026-11-29T14:00:00Z",
        "data_quality": 1.0,
        "signal": {"direction": direction, "confidence": 0.85},
        "senior_risk": {"approved": True},
        "market_state": {
            "trend_score": trend, "momentum_score": trend, "volume_score": 0.5,
            "risk_sentiment_score": 0, "event_risk_score": 0, "volatility_score": 0.1,
        },
    }


class CouncilSnapshotTest(unittest.TestCase):
    def test_snapshot_flows_through_regime_decision_and_council(self):
        for direction, trend, regime, expected in (
            ("LONG", 0.9, "BULL_TREND", "BUY"),
            ("SHORT", -0.9, "BEAR_TREND", "SELL"),
            ("WAIT", 0.0, "RANGE", "WAIT"),
        ):
            with self.subTest(regime=regime):
                report = evaluate_council_snapshot(snapshot(direction, trend))
                self.assertEqual(report["market_regime"]["primary_regime"], regime)
                self.assertEqual(report["decision"], expected)
                self.assertEqual(report["risk_level"], "LOW")
                self.assertEqual(report["execution_environment"], "PAPER")
                self.assertIs(report["broker_execution_allowed"], False)

    def test_risk_veto_and_high_volatility_override_direction(self):
        data = snapshot()
        data["senior_risk"]["approved"] = False
        report = evaluate_council_snapshot(data)
        self.assertEqual(report["decision_engine"]["decision"], "BUY")
        self.assertEqual((report["decision"], report["reason"]), ("WAIT", "SENIOR_RISK_VETO"))

        data["senior_risk"]["approved"] = True
        data["market_state"]["volatility_score"] = 0.9
        report = evaluate_council_snapshot(data)
        self.assertEqual((report["decision"], report["reason"]), ("WAIT", "HIGH_VOLATILITY"))

        data["market_state"]["event_risk_score"] = 0.95
        data["event_state"] = {"market_bias": "BEARISH", "confidence": 0.85}
        report = evaluate_council_snapshot(data)
        self.assertEqual((report["decision"], report["reason"]), ("WAIT", "EVENT_DRIVEN"))
        self.assertEqual(report["risk_level"], "EXTREME")

    def test_reaction_horizons_use_observed_closes_and_normalize_time(self):
        data = snapshot()
        event = MarketReactionEngine.timestamp_seconds("2026-11-29T12:00:00Z")
        data["reaction_event"] = {
            "timestamp": "2026-11-29T14:00:00+02:00",
            "candles": [
                {"timestamp": "2026-11-29T16:00:00Z", "close": 120},
                {"timestamp": "2026-11-29T13:00:00Z", "close": 103},
                {"close_time": (event - 60) * 1000, "close": 100},
                {"open_time": (event - 1) * 1000, "close": 999},
                {"timestamp": event + 900, "close": 101},
                {"timestamp": event + 86400, "close": 130},
            ],
        }
        report = evaluate_council_snapshot(data)
        reaction = report["market_reaction"]
        self.assertEqual(reaction["event_price"], 100)
        self.assertEqual(
            {key: value["return_percent"] for key, value in reaction["reactions"].items()},
            {"15m": 1.0, "1h": 3.0, "4h": None, "24h": None},
        )
        data["as_of"] = event + 86400
        later = evaluate_council_snapshot(data)["market_reaction"]
        self.assertEqual(later["reactions"]["4h"]["return_percent"], 20.0)
        self.assertEqual(later["reactions"]["24h"]["return_percent"], 30.0)

        data["as_of"] = "2026-11-29T14:00:00Z"
        data["reaction_event"]["timestamp"] = "2026-11-29T15:00:00Z"
        self.assertEqual(evaluate_council_snapshot(data)["market_reaction"]["status"], "EVENT_AFTER_SNAPSHOT")

    def test_rejects_missing_paper_safeguard_and_nonfinite_scores(self):
        data = snapshot()
        data["broker_execution_allowed"] = True
        with self.assertRaisesRegex(ValueError, "PAPER provenance"):
            evaluate_council_snapshot(data)
        data["broker_execution_allowed"] = False
        data["market_state"]["trend_score"] = float("nan")
        with self.assertRaisesRegex(ValueError, "trend_score"):
            evaluate_council_snapshot(data)

    def test_normalized_score_zero_is_a_sell(self):
        # A custom regime score can saturate the full normalized decision range.
        class MaxBearEngine(UnifiedDecisionEngine):
            def regime_score(self, regime):
                return -1.0

        data = DecisionInput(-1, -1, -1, -1, -1, -1, "BEAR_TREND", 0, 0, 0)
        bottom = MaxBearEngine().analyze(data)
        self.assertEqual((bottom["score"], bottom["decision"]), (0.0, "SELL"))

    def test_mobile_zipapp_evaluates_snapshot(self):
        root = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as directory:
            archive = Path(directory) / "council.pyz"
            data = Path(directory) / "snapshot.json"
            data.write_text(json.dumps(snapshot()), encoding="utf-8")
            subprocess.run(
                [sys.executable, str(root / "scripts/build_atlas_mobile_council.py"),
                 "--output", str(archive)], cwd=directory, check=True, capture_output=True,
            )
            result = subprocess.check_output(
                [sys.executable, str(archive), "--snapshot", str(data)], cwd=directory,
            )
        self.assertEqual(json.loads(result)["decision"], "BUY")
