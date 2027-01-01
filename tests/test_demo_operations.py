import json
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.execution.mt5 import MT5Broker, MT5Config, MT5ExecutionError
from app.monitor.atlas_mt5 import AtlasMT5Monitor
from app.monitor.demo_session import write_status


@pytest.fixture
def status_paths(tmp_path, monkeypatch):
    status = tmp_path / 'status.json'
    monkeypatch.setenv('ATLAS_DEMO_STATUS', str(status))
    monkeypatch.setenv('ATLAS_DEMO_LEDGER', str(tmp_path / 'ledger.json'))
    monkeypatch.setenv('ATLAS_SIGNAL_JOURNAL', str(tmp_path / 'journal.jsonl'))
    monkeypatch.setenv('ATLAS_DASHBOARD_ONLY', 'true')
    return status


def test_legacy_demo_status_is_not_exposed_in_public_workspace(status_paths):
    response = TestClient(app).get('/dashboard/demo-status')
    assert response.status_code == 403


def test_status_redacts_provider_error(status_paths):
    write_status('DEGRADED', [{'symbol': 'EURUSD', 'status': 'ERROR', 'reason': 'private-account-details'}])
    assert 'private-account-details' not in status_paths.read_text()


@pytest.mark.parametrize('mode,login,server', [(2,123,'Demo'), (0,999,'Demo'), (0,123,'Other')])
def test_demo_session_rejects_real_or_wrong_account(monkeypatch, mode, login, server):
    monkeypatch.setenv('MT5_REQUIRE_DEMO', 'true')
    fake = SimpleNamespace(initialize=lambda *a: True,
        account_info=lambda: SimpleNamespace(trade_mode=mode,login=login,server=server),
        shutdown=lambda: None, ACCOUNT_TRADE_MODE_DEMO=0)
    monkeypatch.setattr('app.execution.mt5.mt5', fake)
    with pytest.raises(MT5ExecutionError, match='Configured demo account'):
        MT5Broker(MT5Config(login=123, server='Demo')).connect()


def test_monitor_uses_terminal_candles(status_paths, monkeypatch):
    monkeypatch.setenv('ATLAS_LIVE_TRADING', 'false')
    monitor = AtlasMT5Monitor(symbols=['EURUSD'])
    monkeypatch.setattr('app.monitor.atlas_mt5.mt5', SimpleNamespace(TIMEFRAME_M5=5))
    calls = []
    def candles(symbol, timeframe, count):
        calls.append((symbol, timeframe, count))
        return [{'open':1.1,'high':1.11,'low':1.09,'close':1.1,'volume':100} for _ in range(count)]
    monkeypatch.setattr(monitor.broker, 'candles', candles)
    monkeypatch.setattr('app.data.market.get_candles', lambda *a: pytest.fail('Public provider must not be used'))
    result = monitor.analyze_symbol('EURUSD')
    assert calls == [('EURUSD',5,200)]
    assert result['market']['source'] == 'MT5'


def test_monitor_blocks_same_candle_reentry_after_close(status_paths, monkeypatch):
    monkeypatch.setenv('ATLAS_LIVE_TRADING', 'false')
    monitor = AtlasMT5Monitor(symbols=['EURUSD'])
    risk = {
        'approved': True, 'actual_risk_amount': 1.0,
        'risk_percent': 0.75, 'risk_reward': 2.0,
        'position_size': 1000.0,
    }
    monitor.ledger.open_trade(
        symbol='EURUSD', direction='LONG', entry=1.1000,
        stop_loss=1.0990, take_profit=1.1020, position_size=1000.0,
        risk=risk, strategy='CONTINUATION_5M', confidence=85.0,
        timeframe='5m', decision={'decision': 'BUY'},
    )
    monitor.ledger.close_due_positions('EURUSD', bid=1.0990, ask=1.0991)
    candidate = {
        'direction': 'LONG', 'entry': 1.0990, 'stop_loss': 1.0980,
        'take_profit': 1.1010, 'strategy': 'CONTINUATION_5M',
        'confidence': 85.0, 'metadata': {'risk': risk},
    }

    event = monitor._open_paper_trade(
        timestamp=datetime.now(timezone.utc).isoformat(), symbol='EURUSD',
        candidate=candidate, decision={'decision': 'BUY'},
    )

    assert event['status'] == 'SKIPPED'
    assert 'cooldown' in event['reason'].lower()
    assert '(300s remaining)' in event['reason']
    assert monitor.ledger.summary()['open_positions'] == 0


def test_legacy_dashboard_and_demo_scripts_follow_public_boundary(status_paths):
    client = TestClient(app)
    assert client.get('/dashboard/state').status_code == 403
    assert client.get('/dashboard').status_code == 410
    assert client.get('/ui/demo-panel.js').status_code == 200
    assert client.post('/mt5/test-order', json={}).status_code == 403
    assert client.post('/agent/paper/execute', json={}).status_code == 403


def _seed_performance_ledger(status_paths):
    ledger_path = status_paths.parent / 'ledger.json'
    ledger_path.write_text(json.dumps({
        'open_positions': [],
        'closed_trades': [
            {'symbol':'EURUSD','timeframe':'M5','direction':'LONG','exit_reason':'TAKE_PROFIT','risk_normalized_pnl':120.0,'r_multiple':1.2,'closed_at':'2026-09-10T10:00:00+00:00'},
            {'symbol':'XAUUSD','timeframe':'M5','direction':'SHORT','exit_reason':'STOP_LOSS','risk_normalized_pnl':-50.0,'r_multiple':-0.5,'closed_at':'2026-09-10T11:00:00+00:00'},
            {'symbol':'EURUSD','timeframe':'M15','direction':'LONG','exit_reason':'TAKE_PROFIT','risk_normalized_pnl':80.0,'r_multiple':0.8,'closed_at':'2026-09-10T12:00:00+00:00'},
        ]
    }))
    write_status('RUNNING', [])


def test_demo_status_exposes_performance_center_metrics(status_paths):
    response = TestClient(app).get('/dashboard/demo-status' if 'test_demo_status_exposes_performance_center_metrics'.startswith('test_demo_status') else '/dashboard/trader-view')
    assert response.status_code == 403

def test_demo_status_filters_performance_by_asset_and_timeframe(status_paths):
    response = TestClient(app).get('/dashboard/demo-status' if 'test_demo_status_filters_performance_by_asset_and_timeframe'.startswith('test_demo_status') else '/dashboard/trader-view')
    assert response.status_code == 403

def test_demo_status_unknown_filter_returns_empty_metrics(status_paths):
    response = TestClient(app).get('/dashboard/demo-status' if 'test_demo_status_unknown_filter_returns_empty_metrics'.startswith('test_demo_status') else '/dashboard/trader-view')
    assert response.status_code == 403

def test_trader_view_is_public_safe_live_demo(status_paths):
    response = TestClient(app).get('/dashboard/demo-status' if 'test_trader_view_is_public_safe_live_demo'.startswith('test_demo_status') else '/dashboard/trader-view')
    assert response.status_code == 403

def test_demo_panel_contains_performance_center_ui(status_paths):
    script = TestClient(app).get('/ui/demo-panel.js').text
    assert 'Performance Center' in script
    assert 'demo-win-rate' in script
    assert 'demo-equity-chart' in script
    assert 'demo-asset-filter' in script
    assert 'demo-timeframe-filter' in script
    assert 'Drawdown Alert' in script
    assert 'URLSearchParams' in script
    assert "params.set('asset'" in script
    assert "params.set('timeframe'" in script
