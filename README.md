# ATLAS Trading Intelligence

**AI-assisted market intelligence · Multi-agent Council · Deterministic risk · Paper-first research**

[![Python](https://img.shields.io/badge/Python-3.x-blue?logo=python)](https://www.python.org/)
[![Mode](https://img.shields.io/badge/Execution-PAPER_ONLY-orange)](#safety-boundary)
[![Claude](https://img.shields.io/badge/AI-Claude%20%2F%20Anthropic-d97757)](https://claude.me)

ATLAS is a market-intelligence and decision-support platform. It combines specialist analysis, an ATLAS Council, deterministic Senior Risk controls, an Executive layer, Paper simulation, and outcome-based Council calibration.

> **Safety boundary:** this repository's canonical Council flow produces PAPER intents only. It does not provide a live broker-order route.

## Visual architecture

```mermaid
flowchart LR
  A[Market data] --> B[Specialist analysis]
  B --> C[ATLAS Council]
  C --> D[Senior Risk]
  D --> E[Executive decision]
  E --> F[Paper TradeIntent]
  F --> G[Paper journal]
  G --> H[Council calibration]
  H -. shadow review only .-> C
```

The Council and Executive layers do not own a broker adapter and do not send MT5 orders.

## Core capabilities

- **Market intelligence:** normalized market inputs and deterministic technical/structure analysis.
- **Multi-agent reasoning:** specialist opinions are aggregated by the ATLAS Council.
- **Risk governance:** Senior Risk validates evidence and fails closed when inputs are missing, stale, malformed, non-finite, low-quality, or materially conflicting.
- **Paper simulation:** simulated positions and outcomes are recorded separately from broker execution.
- **Council learning:** settled Paper outcomes support bounded candidate-weight analysis; learned profiles remain in shadow review until explicitly approved.
- **Operational tooling:** API, dashboard compatibility routes, monitoring, deployment documentation, and regression tests.

## Demo setup profiles

Credential-free setup templates and step-by-step instructions are available in [`demo-setups/`](demo-setups/README.md): MT5 forward-paper monitoring, cTrader demo status (read-only), and local paper-only research. These templates do not enable broker order placement.

## Claude and Anthropic

ATLAS includes an Anthropic/Claude integration path in the isolated Council pilot under `runtime/council-pilot/`. The pilot uses Claude structured outputs for scoped Market Structure and Macro/News evidence seats; a deterministic Chair requires agreement, and a deterministic Risk Manager independently checks the result.

- Claude product: [Claude.me](https://claude.me)
- API provider: [Anthropic](https://www.anthropic.com/)
- Pilot setup: configure `ANTHROPIC_API_KEY` and `CLAUDE_MODEL` as server-side Worker secrets/variables, following the pilot README.
- Never put API keys in source code, browser bundles, README files, or client-side environment variables.

The pilot is separately deployed and configured. Its Claude seats do not grant trading or broker-write permissions.

## Safety boundary

Default runtime flags:

```env
ATLAS_LIVE_TRADING=false
ATLAS_DASHBOARD_ONLY=true
ATLAS_AGENT_PAPER_EXECUTION_ENABLED=false
```

- Missing or unreliable evidence fails closed to HOLD.
- Executive output remains PAPER and `broker_execution_allowed` is false.
- Council training accepts settled Paper outcomes only.
- Old trades without Council opinion metadata are excluded from learning.
- Active Council decisions use baseline weights; learned profiles and sizing proposals are shadow-review artifacts.
- No public or subscriber surface may silently gain broker execution permissions.

## Repository map

| Path | Responsibility |
|---|---|
| `app/analysis` | Deterministic technical and structure analysis |
| `app/agent` | Assistant APIs and safe tools |
| `app/data` | Market-data providers and normalization |
| `app/database` | Local Paper account and trade persistence |
| `app/intelligence` | Council, Executive, scoring, adapters, journal, training |
| `app/paper_trading` | Simulated Paper position engine and ledgers |
| `app/risk` | Deterministic Senior Risk controls |
| `app/strategies` | Signal and trade-candidate logic |
| `runtime/council-pilot` | Isolated Cloudflare/Claude research pilot |
| `scripts/` | Validation, build, runtime, and training utilities |
| `tests/` | Python and Node regression and safety tests |
| `docs/` | Architecture, deployment, and operations documentation |

## Local API

Create a Python environment, install the repository requirements, and start Uvicorn with live trading disabled and dashboard-only enabled.

- Recommended local API port: `8012`
- Health check: `GET /health`
- Private broker telemetry and broker-write permissions must never be exposed through the public API.

## Validation

```bash
python -m pytest -q
python -m pytest -q tests/test_atlas_executive_paper_architecture.py tests/test_atlas_council_training.py tests/test_atlas_council_adapters.py
node --test tests/test_google_auth.mjs
node --test tests/test_demo_model.cjs
```

## Related projects

- [ATLAS Command Center](https://github.com/imsamtaha/atlas-trading-ai) — private bilingual Paper operations dashboard and Council tracker.
- [ATLAS Council pilot](runtime/council-pilot/README.md) — isolated Claude-powered evidence-seat research pilot.
- [Project portfolio](https://github.com/imsamtaha/Imsamtaha.ai)

## Product boundary

ATLAS provides market intelligence, risk controls, Paper simulation, monitoring, and decision-support context. It does not guarantee outcomes. Synthetic research, historical evaluations, and simulated results must remain clearly labeled and must not be presented as live performance.

ATLAS Council v3 research implementation and activation requirements: [documentation](docs/council/ATLAS_V3_RESEARCH_IMPLEMENTATION.md).

## Tiger Shield frontend audit

The Next.js app at `runtime/web-ui` serves `/robots.txt` and `/sitemap.xml`. By default, `robots.txt` tells crawlers that honor it to skip all paths, and the sitemap is empty. Publicly reachable URLs can still appear in search results if discovered elsewhere. To keep a deployment private, restrict access at the deployment level and require application authentication for protected pages.

For a publicly accessible Next.js deployment, set `ATLAS_PUBLIC_SITE_URL` at build time to its canonical HTTPS origin, with no path. This allows crawling of exactly `/login` and `/subscribe` and lists only those paths in the sitemap.

## Repository hygiene

Do not commit secrets, `.env` files, local databases, runtime data, logs, caches, generated build output, or backup/temp artifacts. Preserve Supabase migration history.
