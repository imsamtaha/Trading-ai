import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from app.execution.live_gate import (
    ACCOUNT_TRADE_MODE_CONTEST,
    ACCOUNT_TRADE_MODE_DEMO,
    ACCOUNT_TRADE_MODE_REAL,
    LiveAuthorizationError,
    authorize_live_order,
    consume_live_order_confirmation,
    issue_live_order_confirmation,
)


class LiveGateTests(unittest.TestCase):
    def setUp(self):
        self.account = SimpleNamespace(login=12345, server="ATLAS-Test", trade_mode=ACCOUNT_TRADE_MODE_REAL, trade_allowed=True)
        self.order = {"symbol": "EURUSD", "direction": "BUY", "volume": 0.1,
                      "stop_loss": 1.05, "take_profit": 1.08, "expected_entry": 1.06}
        self.temp = tempfile.TemporaryDirectory()
        self.env = {
            "ATLAS_OWNER_EXECUTION_TOKEN": "secret",
            "ATLAS_OWNER_MT5_LOGIN": "12345",
            "ATLAS_OWNER_MT5_SERVER": "ATLAS-Test",
            "ATLAS_LIVE_TRADING": "true",
            "ATLAS_LIVE_CONFIRMATION_ENABLED": "true",
            "ATLAS_LIVE_CONFIRMATION_DB": str(Path(self.temp.name) / "confirm.sqlite3"),
        }
        self.patch = patch.dict(os.environ, self.env)
        self.patch.start()

    def tearDown(self):
        self.patch.stop()
        self.temp.cleanup()

    def issue(self, order=None):
        return issue_live_order_confirmation(
            authorization="Bearer secret", account=self.account, order=order or self.order
        )

    def test_owner_approved_real_account(self):
        authorize_live_order(authorization="Bearer secret", confirmed=True, account=self.account)

    def test_rejects_missing_or_invalid_token(self):
        for header in (None, "Bearer wrong", "secret", "Bearer "):
            with self.subTest(header=header), self.assertRaises(LiveAuthorizationError):
                authorize_live_order(authorization=header, confirmed=True, account=self.account)

    def test_rejects_unconfirmed_order(self):
        with self.assertRaises(LiveAuthorizationError):
            authorize_live_order(authorization="Bearer secret", confirmed=False, account=self.account)

    def test_rejects_wrong_account_and_non_real_accounts(self):
        accounts = [
            SimpleNamespace(login=999, server="ATLAS-Test", trade_mode=ACCOUNT_TRADE_MODE_REAL, trade_allowed=True),
            SimpleNamespace(login=12345, server="ATLAS-Test", trade_mode=ACCOUNT_TRADE_MODE_DEMO, trade_allowed=True),
            SimpleNamespace(login=12345, server="ATLAS-Test", trade_mode=ACCOUNT_TRADE_MODE_CONTEST, trade_allowed=True),
            SimpleNamespace(login=12345, server="ATLAS-Test", trade_mode=ACCOUNT_TRADE_MODE_REAL, trade_allowed=False),
        ]
        for account in accounts:
            with self.subTest(account=account), self.assertRaises(LiveAuthorizationError):
                issue_live_order_confirmation(
                    authorization="Bearer secret", account=account, order=self.order
                )

    def test_confirmation_is_bound_to_exact_order_and_account(self):
        challenge = self.issue()
        changed = {**self.order, "volume": 0.2}
        with self.assertRaises(LiveAuthorizationError):
            consume_live_order_confirmation(
                authorization="Bearer secret", account=self.account, order=changed,
                confirmation_id=challenge["confirmation_id"],
            )

    def test_confirmation_is_one_time(self):
        challenge = self.issue()
        args = dict(authorization="Bearer secret", account=self.account, order=self.order,
                    confirmation_id=challenge["confirmation_id"])
        consume_live_order_confirmation(**args)
        with self.assertRaises(LiveAuthorizationError):
            consume_live_order_confirmation(**args)

    def test_confirmation_expires(self):
        challenge = issue_live_order_confirmation(
            authorization="Bearer secret", account=self.account, order=self.order, ttl_seconds=1
        )
        with patch("app.execution.live_gate.time.time", return_value=challenge["expires_at"] + 1):
            with self.assertRaises(LiveAuthorizationError):
                consume_live_order_confirmation(
                    authorization="Bearer secret", account=self.account, order=self.order,
                    confirmation_id=challenge["confirmation_id"],
                )

    def test_rejected_confirmation_releases_sqlite_file_handle(self):
        challenge = self.issue()
        with patch("app.execution.live_gate.time.time", return_value=challenge["expires_at"] + 1):
            with self.assertRaises(LiveAuthorizationError):
                consume_live_order_confirmation(
                    authorization="Bearer secret", account=self.account, order=self.order,
                    confirmation_id=challenge["confirmation_id"],
                )
        database = Path(self.env["ATLAS_LIVE_CONFIRMATION_DB"])
        moved = database.with_suffix(".released.sqlite3")
        database.rename(moved)
        self.assertTrue(moved.is_file())

    def test_live_kill_switch_and_confirmation_feature_flag_are_required(self):
        for key, value in (("ATLAS_LIVE_TRADING", "false"),
                           ("ATLAS_LIVE_CONFIRMATION_ENABLED", "false")):
            with patch.dict(os.environ, {key: value}):
                with self.subTest(key=key), self.assertRaises(LiveAuthorizationError):
                    self.issue()

    def test_missing_owner_configuration_fails_closed(self):
        with patch.dict(os.environ, {"ATLAS_OWNER_EXECUTION_TOKEN": "", "ATLAS_OWNER_MT5_LOGIN": ""}):
            with self.assertRaises(LiveAuthorizationError):
                issue_live_order_confirmation(
                    authorization="Bearer secret", account=self.account, order=self.order
                )


if __name__ == "__main__":
    unittest.main()
