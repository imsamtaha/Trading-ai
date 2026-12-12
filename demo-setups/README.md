# ATLAS Demo Setup Pack

This folder contains credential-free starter profiles for isolated demo and paper validation. It does not create broker accounts, authenticate providers, deploy services, or place orders.

## Choose a setup

| Profile | Purpose | Connection |
|---|---|---|
| [MT5 forward-paper](mt5-forward-paper.env.example) | Read demo-account metadata and quotes; record simulated trades in the local paper ledger | MetaTrader 5 terminal on Windows |
| [cTrader demo status](ctrader-demo-readonly.env.example) | Read-only FxPro cTrader demo account status | cTrader Open API over HTTPS/WebSocket |
| [Local paper-only](local-paper.env.example) | Run analysis and paper simulation without broker credentials | Local runtime / market-data provider |

## MT5 forward-paper

1. Install MetaTrader 5 on the Windows host and sign in manually to a broker DEMO account.
2. Copy this profile to the repository root as `.env`; merge any project-specific values rather than overwriting an existing environment file.
3. Set the terminal path, demo login, demo password, and exact broker server privately.
4. Install dependencies: `python -m pip install -r requirements.txt`.
5. Verify the active account: `python scripts/verify_mt5.py`.
6. Run one observation cycle: `python run_atlas_mt5.py --once`.
7. Start the continuous paper monitor only after the one-shot check succeeds: `python run_atlas_mt5.py`.

The runner reads account metadata and quotes. It records paper positions locally and does not submit broker orders.

## cTrader demo status (read-only)

1. Create or use an authorized cTrader Open API application and an FxPro DEMO account.
2. Request OAuth `scope=accounts` only. Do not request `scope=trading`.
3. Store client ID, client secret, demo account login, access token, and a separate service bearer token in the private runtime's secret store.
4. Use the existing read-only provider status service documented in [README_MT5.md](../README_MT5.md#fxpro-ctrader-demo-and-live-account-status-on-linux-no-mt5-terminal).
5. Verify that the endpoint returns `access=READ_ONLY` and `brokerOrders=false`.

This profile is a credential checklist, not a cTrader order adapter. The repository's cTrader status route is observational only.

## Local paper-only

1. Copy `local-paper.env.example` to a private `.env` file.
2. Install Python dependencies.
3. Run the repository's test suite: `python -m pytest -q`.
4. Start the API using the repository's documented local command and check `GET /health`.

## Binance setup

Follow [BINANCE_SETUP.md](BINANCE_SETUP.md) for Demo Trading and a separate Live read-only account profile. The templates use `business.samirtaha@gmail.com` only as an account-owner label; API credentials must be created in Binance and stored privately. The repository now includes a signed read-only account connectivity check; see BINANCE_SETUP.md for demo/live environment configuration. It does not return balances or place orders.

## Credential and safety rules

- Never commit `.env`, broker passwords, API tokens, client secrets, or private account identifiers.
- Keep all live-trading flags disabled. The supplied profiles intentionally set `ATLAS_LIVE_TRADING=false`.
- Keep `ATLAS_AGENT_PAPER_EXECUTION_ENABLED=false`; the monitor records paper observations and is not a broker execution service.
- A demo account is not a live account, and a paper-ledger result is not a broker fill.
- Do not expose local provider-status listeners directly to the public Internet; use authenticated HTTPS and server-side secrets.
