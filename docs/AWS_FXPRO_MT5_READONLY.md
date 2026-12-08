# ATLAS FxPro MT5 on AWS — investor read-only first

This is **MT5**, not cTrader. A Linux CloudShell server running the cTrader
`/status/ctrader` endpoints does **not** connect any MT5 accounts.
ATLAS uses the official MetaTrader5 Python package and requires an MT5
terminal running on Windows. The status server is GET-only, passwordless
toward MT5 (attaches to the already signed-in terminal), investor-only,
and bound to `127.0.0.1`. It does not submit orders.

## Cloud bridge status

On 5 December 2026 the `AtlasFxProMt5DemoBridge` stack in Frankfurt
(`eu-central-1`) was deployed and the authenticated demo status check
returned `METAAPI_NOT_CONFIGURED`. To use that bridge, add the correct FxPro
MT5 DEMO account in MetaApi with investor credentials and set `accountId`,
`region`, and `token` in the existing `atlas/metaapi/mt5-demo` Secrets
Manager entry. The bridge verifies the returned platform, account, server
and demo mode. Use the existing authenticated status route before marking
the connection active.

Council calibration is independent. The AWS Council research worker reads
settled PAPER outcomes from the private `paper/atlas_council_training.jsonl`
object. The validated Windows investor session described below can supply
market data for a local PAPER worker.

## 1. Inspect your AWS account from Android/CloudShell

```bash
aws sts get-caller-identity --query Account --output text
aws configure list
aws ec2 describe-instances --filters 'Name=platform,Values=windows' \
  --query 'Reservations[].Instances[].[InstanceId,State.Name,PrivateIpAddress]' --output table
aws ssm describe-instance-information \
  --query 'InstanceInformationList[].[InstanceId,PingStatus,PlatformName]' --output table
```

These commands are read-only. Redact account/instance identifiers before
sharing screenshots.

## 2. Provision a Windows EC2 host for MT5 DEMO

From the AWS EC2 console in the intended Region, choose a supported
**Windows Server 2022 or 2025** AMI and an appropriately sized instance
(for example, 2 vCPU/4 GiB RAM as a starting test size; verify current
regional availability, Windows licensing, disk costs and pricing).
Use EBS encryption and IMDSv2. Assign an EC2 IAM instance role with
`AmazonSSMManagedInstanceCore` so SSM Agent can register.

For the initial test, configure a security group with **no inbound
rules** (particularly no 3389 or 8766 public access). The instance still
needs **outbound** connectivity to AWS Systems Manager and the selected
FxPro MT5 server: use a controlled NAT/Internet egress path, or the
relevant VPC endpoints for SSM services plus broker connectivity.
For a no-public-IP deployment, private subnet network plumbing has cost.

Use AWS **Systems Manager → Fleet Manager → select managed Windows EC2
node → Node actions → Connect with Remote Desktop**. SSM and the instance
role/network prerequisites must be satisfied; the instance must appear
`Online`. Fleet Manager can show a Windows desktop in the browser without
opening inbound RDP to the Internet. Smartphone browser support and
keyboard controls can be limited; use desktop mode if needed.

## 3. Install MT5 and log in with the investor password

In the Windows remote desktop:

1. Download MT5 only from FxPro's official web site and install it.
2. Find the exact **FxPro MT5 Demo** login number and server name in your
   FxPro account; do not invent server names.
3. In the MT5 terminal: File → Login to Trade Account. Use the **investor
   (read-only) password**, **not** the master trading password. Create or
   reset investor access through the broker/MT5 supported workflow if needed.
4. Disable Algo Trading / external Python automated trading in MT5 terminal
   settings as defense-in-depth. Do not install EAs or trading scripts.
5. Keep this Demo terminal separate from any Live terminal.
6. Do not send passwords, AWS secret values, investor login numbers, keys,
   screenshots containing credentials, or private account balances to chat.

MT5 account_info().trade_allowed must be explicitly **False** for the status
service to accept the connection. This test fails closed on missing fields
or a trading-capable terminal. A false value alone is not proof of which
password was used: log in using investor credentials in the GUI.

## 4. Install ATLAS's read-only status worker on the same Windows host

Install **64-bit Python 3.12** and Git on the Windows EC2 host (or make the
project available through an approved source deployment). In a normal
PowerShell window running as the same Windows user as MT5:

```powershell
git clone https://github.com/imsamtaha/Trading-ai.git C:\atlas-tiger-shield
Set-Location C:\atlas-tiger-shield
powershell -NoProfile -File .\ops\aws\setup-mt5-readonly.ps1
```

If cloned already, use `git pull --ff-only` instead of cloning. If the
repo is private, use your authorized GitHub authentication.

Fill in only the nonpassword instance-specific values:

```powershell
$env:MT5_LOGIN = Read-Host "Demo MT5 numeric account login"
$env:MT5_SERVER = Read-Host "Exact FxPro MT5 server"
$env:MT5_TERMINAL_PATH = Read-Host "Full path to terminal64.exe"
Remove-Item Env:\MT5_PASSWORD -ErrorAction SilentlyContinue
```

Create a **random 32-byte bearer token** privately and store it in AWS
Secrets Manager as a JSON secret named `atlas/fxpro/mt5-demo-status`, field
`ATLAS_PROVIDER_STATUS_TOKEN`. Grant the Windows EC2 role only
`secretsmanager:GetSecretValue` to this secret, and restrict KMS decrypt
permissions if applicable. Do not grant broad Secrets Manager access.
Retrieve it to the process environment without printing it:

```powershell
$raw = aws secretsmanager get-secret-value --secret-id "atlas/fxpro/mt5-demo-status" --query SecretString --output text
if ($LASTEXITCODE -ne 0) { throw "AWS secret retrieval failed." }
$env:ATLAS_PROVIDER_STATUS_TOKEN = ($raw | ConvertFrom-Json).ATLAS_PROVIDER_STATUS_TOKEN
Remove-Variable raw
```

The secret must already exist; this command does not create it. Do not
paste the bearer token into GitHub, CloudShell logs or chat.

Run the status service:

```powershell
.\ops\aws\start-mt5-readonly.ps1 -AccountType DEMO
```

It validates investor-only access when the status endpoint is queried and
serves only on `127.0.0.1:8766`. From a **second PowerShell window on the
same EC2 Windows host**, load the same bearer token from Secrets Manager
again and run:

```powershell
.\ops\aws\check-mt5-readonly.ps1
```

Expected: `DEMO: CONNECTED / READ_ONLY / NO BROKER ORDERS`.
Without a valid token, `/status/mt5` returns HTTP 401 or 503.

## 5. Configure MT5 LIVE read-only on a DIFFERENT Windows EC2 instance

Repeat the steps with a separate terminal installation, Windows instance,
IAM role and Secrets Manager secret named `atlas/fxpro/mt5-live-status`.
Use the **Live investor password**, not the master password. The server name,
MT5 login, and account trade_mode must match the live account exactly.
Run:

```powershell
.\ops\aws\start-mt5-readonly.ps1 -AccountType REAL
```

The REAL setting means **Live account status** only. It never enables
real-money order execution. Both status instances must keep
`ATLAS_LIVE_TRADING=false` and all automated/broker order flags false.
Never reuse the Demo account's bearer token or provide the Live instance
access to Demo credentials.

## 6. What remains separate

- **CloudShell** is for AWS control-plane work; its Linux process cannot use
  the official MT5 Windows terminal integration and is not permanent hosting.
- **Tiger Shield Site** needs a separate, authenticated private HTTPS bridge
  to reach each EC2 loopback status endpoint. That bridge is not implemented
  by this read-only Windows setup. Never expose ports 8766 or 3389 publicly.
- **PAPER Council training** uses settled simulated records, not MT5 account
  balances. Live investor credentials are not used by the strategy engine.
- **Windows desktop session**: do not assume a foreground PowerShell process
  will survive EC2 reboot, Windows logoff or future terminal updates.
  Design an explicitly reviewed dedicated interactive worker lifecycle for
  unattended operation after verifying a safe manual session.

References:
- README_MT5.md
- https://www.metatrader5.com/en/terminal/help/startworking/authorization
- https://docs.aws.amazon.com/systems-manager/latest/userguide/fleet-manager-remote-desktop-connections.html
- https://docs.aws.amazon.com/systems-manager/latest/userguide/setup-instance-permissions.html
