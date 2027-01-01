import os
import unittest
from unittest.mock import patch

from app.main import _require_fxpro_manual_route
from app.execution.live_gate import LiveAuthorizationError


class FxProManualLiveRouteGateTests(unittest.TestCase):
    def test_manual_live_preflight_is_always_disabled(self):
        account = {"login": 123456, "server": "FxPro-MT5"}
        with patch.dict(os.environ, {
            "ATLAS_LIVE_TRADING": "true",
            "ATLAS_LIVE_CONFIRMATION_ENABLED": "true",
            "ATLAS_FXPRO_MT5_MANUAL_READY": "true",
        }, clear=False):
            with self.assertRaises(LiveAuthorizationError):
                _require_fxpro_manual_route(account)


if __name__ == "__main__":
    unittest.main()
