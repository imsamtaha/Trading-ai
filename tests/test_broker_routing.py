import os
import unittest
from unittest.mock import patch

from app.execution.broker_routing import (
    BrokerRouteError,
    available_brokers,
    resolve_broker_route,
)


class BrokerRoutingTests(unittest.TestCase):
    def test_registry_exposes_multiple_brokers_without_claiming_unready_execution(self):
        brokers = {item["id"]: item for item in available_brokers()}
        self.assertEqual(
            set(brokers),
            {"binance_usdm_futures", "fxpro_mt5", "ctrader"},
        )
        self.assertFalse(brokers["binance_usdm_futures"]["order_submission_ready"])
        self.assertFalse(brokers["ctrader"]["order_submission_ready"])

    def test_signal_only_route_is_always_read_only(self):
        route = resolve_broker_route(
            broker_id="binance_usdm_futures",
            account_id="binance-main",
            mode="signals_only",
        )
        self.assertEqual(route.mode, "signals_only")
        self.assertFalse(route.may_submit_orders)

    def test_fxpro_manual_route_requires_live_switch_and_confirmation(self):
        route = resolve_broker_route(
            broker_id="fxpro_mt5",
            account_id="fxpro-live",
            mode="manual",
        )
        self.assertFalse(route.may_submit_orders)
        with patch.dict(os.environ, {
            "ATLAS_LIVE_TRADING": "true",
            "ATLAS_LIVE_CONFIRMATION_ENABLED": "true",
            "ATLAS_FXPRO_MT5_MANUAL_READY": "true",
        }):
            route = resolve_broker_route(
                broker_id="fxpro_mt5",
                account_id="fxpro-live",
                mode="manual",
            )
        self.assertTrue(route.may_submit_orders)
        self.assertTrue(route.requires_one_time_confirmation)

    def test_auto_mode_is_independently_disabled_by_default_for_each_broker(self):
        for broker_id in ("binance_usdm_futures", "fxpro_mt5", "ctrader"):
            with self.subTest(broker_id=broker_id):
                route = resolve_broker_route(
                    broker_id=broker_id,
                    account_id="account-1",
                    mode="automatic",
                )
                self.assertFalse(route.may_submit_orders)

    def test_auto_mode_requires_global_and_broker_specific_operator_flags(self):
        with patch.dict(os.environ, {
            "ATLAS_LIVE_TRADING": "true",
            "ATLAS_AUTO_EXECUTION_ENABLED": "true",
            "ATLAS_BINANCE_USDM_FUTURES_AUTO_READY": "true",
        }):
            route = resolve_broker_route(
                broker_id="binance_usdm_futures",
                account_id="binance-main",
                mode="automatic",
            )
        self.assertTrue(route.may_submit_orders)
        self.assertFalse(route.requires_one_time_confirmation)

    def test_unknown_broker_mode_and_empty_account_are_rejected(self):
        cases = [
            {"broker_id": "unknown", "account_id": "a", "mode": "manual"},
            {"broker_id": "fxpro_mt5", "account_id": "", "mode": "manual"},
            {"broker_id": "fxpro_mt5", "account_id": "a", "mode": "handsfree"},
        ]
        for args in cases:
            with self.subTest(args=args), self.assertRaises(BrokerRouteError):
                resolve_broker_route(**args)

    def test_auto_route_does_not_become_enabled_from_broker_flag_alone(self):
        with patch.dict(os.environ, {
            "ATLAS_LIVE_TRADING": "true",
            "ATLAS_BINANCE_USDM_FUTURES_AUTO_READY": "true",
        }):
            route = resolve_broker_route(
                broker_id="binance_usdm_futures",
                account_id="binance-main",
                mode="automatic",
            )
        self.assertFalse(route.may_submit_orders)


if __name__ == "__main__":
    unittest.main()
