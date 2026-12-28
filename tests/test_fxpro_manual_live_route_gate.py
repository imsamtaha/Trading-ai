import os
import unittest
from unittest.mock import patch

from app.main import _require_fxpro_manual_route
from app.execution.live_gate import LiveAuthorizationError


class FxProManualLiveRouteGateTests(unittest.TestCase):
    def setUp(self):
        self.account = {"login": 123456, "server": "FxPro-MT5"}

    def test_all_manual_gates_are_required(self):
        cases = [
            {"ATLAS_LIVE_TRADING": "false",
             "ATLAS_LIVE_CONFIRMATION_ENABLED": "true",
             "ATLAS_FXPRO_MT5_MANUAL_READY": "true"},
            {"ATLAS_LIVE_TRADING": "true",
             "ATLAS_LIVE_CONFIRMATION_ENABLED": "false",
             "ATLAS_FXPRO_MT5_MANUAL_READY": "true"},
            {"ATLAS_LIVE_TRADING": "true",
             "ATLAS_LIVE_CONFIRMATION_ENABLED": "true",
             "ATLAS_FXPRO_MT5_MANUAL_READY": "false"},
        ]
        for flags in cases:
            with self.subTest(flags=flags), patch.dict(os.environ, flags, clear=False):
                with self.assertRaises(LiveAuthorizationError):
                    _require_fxpro_manual_route(self.account)

    def test_all_manual_gates_allow_route_preflight(self):
        with patch.dict(os.environ, {
            "ATLAS_LIVE_TRADING": "true",
            "ATLAS_LIVE_CONFIRMATION_ENABLED": "true",
            "ATLAS_FXPRO_MT5_MANUAL_READY": "true",
        }, clear=False):
            _require_fxpro_manual_route(self.account)


if __name__ == "__main__":
    unittest.main()
