# ATLAS Council documentation and activation

Reviewed on 21 October 2026. Current authority is the repository README and implemented PAPER path. Original source: https://github.com/imsamtaha/Trading-ai .

## Runtime and research are separate

The existing Windows monitor supports Council -> Senior Risk -> Executive -> PAPER -> settled-outcome journal -> bounded agent calibration. The demo launcher now enables that existing learning path by default. It still forces ATLAS_LIVE_TRADING=false and ATLAS_ENVIRONMENT=paper. Use -NoCouncilTraining to opt out. This setting applies when the launcher runs; committing it does not restart an already running worker.

The forward-demo launcher also forces dashboard-only mode, disables agent paper execution, and requires an MT5 demo account. The direct Python worker checks the same flags before creating the monitor. Active Council decisions use baseline weights while generated profiles and sizing proposals remain advisory. Any future review that gates promotion requires at least 30 resolved out-of-sample or forward-demo trades and Sam's recorded decision. The five-example profile setting only controls when advisory calibration estimates appear.

The uploaded classifier is installed as atlas_training/train_agent.py. It runs offline walk-forward evaluation with a one-bar embargo and registers an MLflow challenger. --council-report emits atomic evidence for STC-04 (Quant Validator) and STC-09 (Evaluator). A registry champion alias never installs Council weights or an inference adapter. Features and models remain illustrative.

## Document register

| Document | Purpose | Authority |
| --- | --- | --- |
| ../../README.md | Current runtime and repository layout | Implemented architecture |
| ../ATLAS_STRUCTURE.md | Council and runtime boundaries | Current repository reference |
| ../ATLAS_DECISION_MATRIX.md | Deterministic decision rules | Repository reference |
| ../ATLAS_GIC_EVOLUTION_ENGINE.md | Evolution and evaluation design | Design and reference |
| ../ATLAS_NEWS_ROUTING.md | News routing and event context | Repository reference |
| ../ATLAS_VERIFIED_NEWS.md | Source validation and freshness | Repository reference |
| ../DEMO_OPERATIONS.md | Paper worker operations | Operations reference |
| ../../README_MT5.md | Windows terminal boundary | Operations reference |
| ../../ATLAS_LAUNCH.md | Launcher and installation | Operations reference |
| ../MT5_SUBMISSION_SAFETY.md | Broker isolation | Safety reference |
| ../GOOGLE_CLOUD_DEPLOY.md | Original application deployment | Deployment instructions only |
| ../GOOGLE_SIGN_IN.md | Authentication configuration | Deployment reference |
| sources/ATLAS_Realtime_Agent_Council_v2.1.md | Full realtime Council specification | Historical proposed design |
| sources/ATLAS_Council_v3_Edge_First.md | Expected value and cost-aware research | Historical proposed design |
| sources/ATLAS-Paper-Quality-Training-Plan-20261013.md | Dated PAPER evaluation and training plan | Historical evidence dated 13 October |
| PAPER_QUALITY_REVIEW_20261129.md | Read-only Council density quality review and forward-evidence gate | Implemented evidence reader, no promotion |

The v2.1 and v3 documents discuss live modes and alternative architectures. They are preserved without applying their proposed permissions. Their inclusion does not activate broker execution or prove their features are installed. Old deployment status and old performance reports are dated records, not current heartbeat evidence.

Original Drive references:

- Council folder: https://drive.google.com/drive/folders/1VOMVWQM2WsP0kzPO_X8KEiKQeG4E7QEd
- Training files: https://drive.google.com/drive/folders/1qxfQbligiXeN4f-vkvOoyIzC9d60sPuI
- Upgraded role register: https://docs.google.com/spreadsheets/d/1KIX8YWjwUIIqJzKRGzQzPnwaInVLm1NsoiL6YPR8vRA/edit
- Original Council register: https://docs.google.com/spreadsheets/d/1CqveHz9MJOAy6vdm5u3vn_sWgTHWK8gj86hXM-fDxCo/edit
- v2.1 source: https://drive.google.com/file/d/1s2sTirXMavRvZSTv6D8P-yf5l2KfqWb4/view
- v3 source: https://drive.google.com/file/d/1Am7ter5bZ2fOvcC3czApnh-Cndxbu9mz/view
- Training quality plan: https://drive.google.com/file/d/1POO3L5OlltvB6bRS0V-qyB0mVPpRk1QN/view
- Council overview PDF: https://drive.google.com/file/d/1WnLDXpIUbpoS6pkQAQYw1GU7Osmevj1u/view
- Earlier design: https://drive.google.com/file/d/1MmXxR-3qkgaBwQQqhHW5-PwGSVFEBsqE/view

## Historical Council exercise

[BTC/USD, 31 August 2026](exercises/btc-2026-08-31/SESSION.md) contains the case material, nine seat assignments, response template, facilitator key, arithmetic checks and a supplemental historical JSON snapshot. The snapshot contains 34 daily price rows and 166 ETF-flow sessions, but it is revised history reviewed later—not a point-in-time archive—and its market sources have not been independently reverified here. The case is prepared and awaiting submissions; it has no settled trade outcome and is excluded from runtime calibration.

## 29 November 2026 PAPER quality evidence gate

The research branch codex/paper-quality-density-20261013 contains the historical
quality-card/density experiment writer but has diverged from main. It has NOT
been merged wholesale. The current main Council now exposes a read-only
council_quality_review aggregate on the private owner training overview when
the three private research reports exist. The owner can run
scripts/review_atlas_council_quality.py without starting another monitor.
The review is not automatic model promotion; only unique forward settled
PAPER outcomes and explicit independent review may justify future discussion.
Missing, stale or invalid reports never change weights. See
PAPER_QUALITY_REVIEW_20261129.md. The October 13 findings are historical,
not verified current operating metrics.

## Training gates

Candidate OOS accuracy must exceed max(0.525, training-fold majority baseline OOS + 0.005), improve the existing champion by at least 0.005, have OOS/train stability >= 0.80, and confidence-bin ECE <= 0.10. Invalid or non-finite metrics reject promotion. The 0.525 floor is an illustrative classification gate; it is not a statistical significance or profitability test. Costs, spread, slippage, regimes and net expectancy require separate real strategy evaluation.

The former auto-promote upload is retained only as an original attachment, not installed as the active trainer. Current promotion requires --promote, all gates, and independent review. Default behavior leaves the champion unchanged.

## Windows PAPER activation

From the original project directory with the existing venv, .env and open MT5 DEMO terminal:

```powershell
.\scripts\start_atlas_demo.ps1
```

Inspect existing worker processes first and stop the old monitor before restarting; do not start a second copy against the same ledger. Keep risk and position limits unchanged. Confirm current heartbeat, unique newly settled examples in data/atlas_council_training.jsonl, and refreshed data/atlas_council_profile.json. No Windows process has been started by this repository change.

For a signed-in FxPro MT5 demo investor session, set `MT5_LOGIN`,
`MT5_SERVER`, and `MT5_TERMINAL_PATH` privately on the host, leave
`MT5_PASSWORD` unset or empty, and run
`./scripts/start_atlas_demo.ps1 -InvestorSession`. Each worker connection
checks the configured login, server, DEMO mode, and the session's read-only
trade permission. Broker telemetry alone does not count toward Council
calibration. The Council still needs settled outcomes from the local PAPER
ledger.

## Android and Ubuntu PAPER Council

Build an offline zipapp from a checked-out GitHub revision, using Python 3.10 or newer:

```sh
python scripts/build_atlas_mobile_council.py --output ATLAS_Paper_Council.pyz
```

Download the archive to Android and use Termux with Python installed. If necessary,
run `termux-setup-storage` and grant access to Downloads.

```sh
python ~/storage/downloads/ATLAS_Paper_Council.pyz
python ~/storage/downloads/ATLAS_Paper_Council.pyz --journal ~/storage/downloads/atlas_council_training.jsonl
```

On Ubuntu, run the same commands with your actual download path. The first
command runs a synthetic self-test. The second reads a local copy of the settled
PAPER journal and prints a calibration profile. Identical duplicate snapshots
count once, and conflicting records or missing explicit PAPER markers stop
the run. On Windows, the default journal path relative to the worker checkout
is `data/atlas_council_training.jsonl`. Keep the copied journal private.

The archive contains the Council, risk-to-Executive adapter, Executive and
training modules and the nine-seat contract library. Its command-line interface
runs offline calibration. It requires only Python and leaves the Windows MT5
worker independent.

## PAPER trade memory and sizing

The Windows worker rebuilds setup history from closed records in the native
PAPER ledger. Set `ATLAS_COUNCIL_HISTORY_LEDGER` to a private archived copy of
an older ledger to include its eligible closed trades on startup. The worker
reads the archive without adding its balances, open positions, or daily P&L
to the active ledger. A matching Council snapshot, Executive PAPER intent,
Senior Risk approval, finite outcome, and valid timestamps are required.
Identical records count once. Conflicting snapshots prevent the affected
history from being used.

The shadow sizing evaluation can propose up to 10% more than a setup's usual risk budget,
within the existing strategy mode's prime risk ceiling. Quotes must be
fresh and the spread must be at most one tenth of the stop distance. The setup must pass the existing trade gates and have at least
24 comparable settled trades in the prior 180 days, matched on symbol,
strategy, timeframe and side. Both the earlier period and a later holdout
must show at least 0.15 R average after a 0.10 R stress per trade and with
gains capped at 2 R for this check. Earlier-period statistics exclude trades still open
at the start of the holdout. The worker records an eligible proposal as
`SHADOW_REVIEW` and opens the PAPER position using its usual budget. The ledger
checks portfolio limits again under its write lock.

Use the existing training command to prepare a local profile from a
journal and an optional archive. Daily rollups and public price candles
are useful for offline research, which has its own evaluation path.

```sh
python scripts/train_atlas_council.py --journal data/atlas_council_training.jsonl \
  --history-ledger data/archived_paper_ledger.json --output data/atlas_council_profile.json
```

## Offline MLflow research

Use the [repository trainer](../../atlas_training/train_agent.py) with a private CSV of historical candles. For the default five-fold walk-forward run, provide at least 110 rows for one instrument and timeframe. The CSV must have `time`, `open`, `high`, `low`, and `close` columns, unique timestamps, valid positive OHLC prices, and enough up and down closes for every training fold. Use PAPER daily summaries and training scorecards for reporting. Keep the CSV and generated reports under the Git-ignored `data/` directory.

On Ubuntu, create or activate a Python virtual environment and install the training dependencies from the repository root:

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-training.txt
mkdir -p data
```

Start a local MLflow registry in that terminal:

```sh
mlflow server --host 127.0.0.1 --port 5000 \
  --backend-store-uri sqlite:///data/atlas_training.sqlite \
  --artifacts-destination ./data/mlflow-artifacts
```

With the local registry running, activate the same environment in a second terminal and run:

```sh
python -m atlas_training.train_agent --agent trend --csv data/XAUUSD_M15.csv \
  --mlflow-uri http://127.0.0.1:5000 --no-auto-promote \
  --council-report data/council_training_review.json
```

On Windows, use the repository's virtual environment and the same MLflow settings:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-training.txt
.\.venv\Scripts\python.exe -m atlas_training.train_agent --agent trend --csv data/XAUUSD_M15.csv --mlflow-uri http://127.0.0.1:5000 --no-auto-promote --council-report data/council_training_review.json
```

The run registers a challenger and writes the Council review report for STC-04 and STC-09. The report records `SHADOW_REVIEW` or `REJECTED` based on the validation gates.

MLflow 3.17.2 is pinned to the tested release. The trainer stores the model with skops and explicitly trusts the in-process fitted `sklearn.tree._tree.Tree` type. [MLflow Model Registry documentation](https://mlflow.org/docs/latest/ml/model-registry/tutorial)

## Quantitative signal study

The [5 December 2026 scikit-learn report](research/ATLAS_scikit-learn_Report.pdf)
used 18,000 synthetic hourly candles across six instruments. The strongest
reported classifier had 51.2% holdout accuracy and 0.519 ROC-AUC. Both regressors
had negative holdout R². The [evidence record](research/scikit-learn-2026-12-05.json)
records a research-only disposition with no signal or promotion authority.

The offline evaluator implements the report's OHLCV features and five model
families with a shared chronological 80/20 cutoff, five expanding development
folds, and purging when the target crosses a split boundary. A training-fold
majority classifier and mean-return regressor provide baselines. The evaluator
reports fold and holdout metrics for STC-04 and STC-09. It uses the job's declared
source, so verify export provenance with the demo account before review.

Prepare a private CSV with `symbol,time,open,high,low,close,volume` columns and
**closed** H1 candles. Normalize broker aliases to `XAUUSD`, `XAGUSD`, `NATGAS`,
`EURUSD`, `XRPUSD`, and `SOLUSD`. Convert timestamps to UTC. After installing
`requirements-training.txt`, run from the repository root:

```sh
python -m atlas_training.quant_signal_research --csv data/mt5-demo-h1.csv \
  --source MT5_DEMO_OPERATOR_EXPORT --horizon-hours 1 > data/quant-review-h1.json
```

The `4` and `24` options measure forward returns over consecutive H1 candles
for those elapsed hours. Hours spanning gaps are excluded from targets. The
original report's scripts and dataset were unavailable when recording the
evidence, so this evaluator is a new implementation of the methodology.

## Validation

```sh
python -m pytest -q tests/test_training_harness.py tests/test_training_harness_safety.py \
  tests/test_atlas_council_training.py tests/test_atlas_council_adapters.py \
  tests/test_atlas_executive_paper_architecture.py tests/test_nine_seat_paper_council.py
```

The 24 November 2026 preflight passed 78 tests. Both available PAPER CSV exports had daily summaries and lacked the required OHLC fields. A historical-data fit requires the candle CSV. [Verified source revision](https://github.com/imsamtaha/Trading-ai/tree/703b6d23d0e1df074ce15783739022aa62c48094)

An earlier SQLite-backed integration check used generated candles. Repeat runs registered challenger versions 1 and 2, the gate rejected the synthetic candidate, and the registry had no champion. The synthetic run recorded 0.5368 out-of-sample accuracy, a majority baseline of about 0.5737, 1.0 training accuracy, 0.5368 stability, and 0.2681 calibration error.

## Connected services and remaining verification

Bigdata.com can supply advisory research through the connected ChatGPT tools. No unattended provider credential or server adapter has been established by this change. Preserve source timestamps and UNAVAILABLE status when inputs are absent. Do not turn market research into broker orders.

Sites lists an older private dashboard prototype with no custom domain attached. The original justai-atlas.online/sam deployment source remains unresolved. This change does not publish over that domain or replace it with the older prototype. Production worker heartbeat, Windows execution, live MLflow endpoint and original website deployment still require verification on the original host.

Implementation status: [v3 research measuring stick](ATLAS_V3_RESEARCH_IMPLEMENTATION.md). This is separate from historical designs and does not activate trading.


## Ubuntu on Termux quick setup

Run these commands **inside the Ubuntu distribution launched by Termux**, from the repository checkout. The mobile Council is an offline zipapp and does not need NumPy, pandas, broker libraries, API keys, or an MT5 terminal.

```sh
# In Termux, enter your Ubuntu proot first (example):
#   proot-distro login ubuntu

# Inside Ubuntu:
sudo apt update
sudo apt install -y git python3
git clone https://github.com/imsamtaha/Trading-ai.git
cd Trading-ai
bash scripts/setup_atlas_termux_ubuntu.sh
```

The setup script checks for Python 3.10+, builds `dist/ATLAS_Paper_Council.pyz`, and runs its synthetic self-test. It refuses to overwrite an existing artifact. To choose another output path:

```sh
ATLAS_COUNCIL_OUTPUT="$HOME/ATLAS_Paper_Council.pyz" bash scripts/setup_atlas_termux_ubuntu.sh
```

To evaluate a private, locally copied settled-PAPER journal after building:

```sh
python3 dist/ATLAS_Paper_Council.pyz --journal "$HOME/atlas_council_training.jsonl"
```

Keep the journal private and verify that it contains only settled PAPER records. The runner rejects records without explicit PAPER provenance, broker-execution false, valid finite outcomes, or consistent snapshot IDs. It deduplicates identical snapshots. The generated profile is advisory calibration output; it does not alter active Council weights, start a worker, connect to a broker, or place orders.

For repeatable local validation, run the repository's focused Council suite from the checkout:

```sh
python3 -m pytest -q tests/test_atlas_council_training.py tests/test_atlas_council_adapters.py tests/test_nine_seat_paper_council.py
```

This integration is independent of Android's native Termux Python environment: install and run it inside the Ubuntu proot distribution. The setup script does not install system packages automatically and does not change trading or risk flags.
