import unittest

from app.execution.live_readiness import evaluate_live_readiness


class LiveReadinessTests(unittest.TestCase):
    def test_missing_checks_are_not_ready(self):
        result = evaluate_live_readiness(environ={})
        self.assertEqual(result.status, "NOT_READY")
        self.assertFalse(result.live_trading_enabled)
        self.assertIn("live_execution_disabled_by_safety_policy", result.blockers)

    def test_all_checks_pass_but_live_stays_disabled(self):
        checks = {
            "market_data_fresh": True,
            "market_data_complete": True,
            "risk_controls_valid": True,
            "council_consensus_valid": True,
            "audit_logging_available": True,
            "operator_review_complete": True,
        }
        result = evaluate_live_readiness(
            checks=checks,
            environ={
                "ATLAS_LIVE_TRADING": "true",
                "ATLAS_DASHBOARD_ONLY": "false",
                "ATLAS_AGENT_PAPER_EXECUTION_ENABLED": "true",
            },
        )
        self.assertEqual(result.status, "READY_FOR_REVIEW")
        self.assertFalse(result.live_trading_enabled)
        self.assertIn("live_execution_disabled_by_safety_policy", result.blockers)

    def test_false_prerequisite_blocks_readiness(self):
        result = evaluate_live_readiness(
            checks={"market_data_fresh": True},
            environ={},
        )
        self.assertEqual(result.status, "NOT_READY")
        self.assertIn("market_data_complete", result.blockers)


if __name__ == "__main__":
    unittest.main()
