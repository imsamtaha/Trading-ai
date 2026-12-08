# ATLAS AWS — owner dashboard + private Council training sessions

**Prepared infrastructure, not deployed.** This AWS CDK module creates a
private, versioned S3 research bucket and one scheduled AWS Lambda for
**settled PAPER-only Council challenger research**. It has no broker, MT5,
FxPro, execution, active-profile or public API access. The Next.js dashboard
is a **separate** Amplify hosting component; nothing in this CDK stack deploys
or activates the site's private FastAPI backend.

## AWS inventory / deployment prerequisites

At the 3 Dec 2026 read-only inspection the linked account matched the
previously supplied AWS account and no EC2/ECS/Amplify ATLAS deployment was
visible in the accessible regions. No region has been selected for this new
stack. Confirm the AWS region, billable resource scope and owner-only
authentication before deployment. Do not use CloudShell as a 24/7 host.

### Build, synth and review — NO AWS resource creation

From the GitHub clone root on Ubuntu/CloudShell:

```bash
cd ops/aws/council-training
python3 prepare_asset.py
npm install
npm run build
npx cdk synth
npx cdk diff
```

**The code does not initialize a fresh Traceability CDK repository inside
the existing non-empty ATLAS Git checkout.** This is an isolated CDK project
using the existing repository and its canonical Python trainer.

After choosing a region, inspecting the IAM diff, checking account/role
permissions and explicitly approving the billable change, bootstrap CDK if
not already bootstrapped, then deploy the named stack:

```bash
export AWS_REGION=<approved-aws-region>
aws sts get-caller-identity
npx cdk bootstrap aws://<approved-account-id>/$AWS_REGION
npx cdk deploy AtlasCouncilResearchSessions --require-approval broadening
```

CDK bootstrap itself creates AWS resources. Nothing above has been executed
against the connected AWS account from this change request.

### Private data / training lifecycle

1. Export **only** the settled PAPER journal
   `atlas_council_training.jsonl` from the owner host; validate each record
   contains PAPER provenance and no broker orders. Never upload login
   credentials, trade passwords, access tokens or the complete private
   runtime environment.
2. Upload through a secure AWS role to the generated bucket's
   `paper/atlas_council_training.jsonl` object; enable encryption in transit.
   This is a private owner operation; no public S3 access is provided.
3. The EventBridge rule triggers a **daily** Lambda session. It validates
   file size, each explicit PAPER record and UTC timestamps, deduplicates
   snapshots, and refuses conflicting outcomes. There must be at least
   **100 unique settled examples** before it computes a challenger profile.
4. The worker writes a versioned report to
   `research/council-training/sessions/YYYY/MM/DD/`; never to an active
   Council profile path. No deployment or UI action promotes the model.
5. The existing **owner-authenticated** `/api/runtime/training`
   endpoint now supports an optional **sanitized, read-only** AWS status
   through `ATLAS_AWS_COUNCIL_RESEARCH_BUCKET` and
   `ATLAS_AWS_COUNCIL_RESEARCH_REGION` on the backend host only.
   Assign least-privilege read access to the private API role; no raw S3
   objects, bucket identifiers, secrets or challenger weights reach browsers.
   This read integration does not deploy an authenticated HTTPS backend.

This challenger training sample floor is **not** the review gate:
>=100 *paired forward* outcomes across >=5 days are required for initial
human review, and historical holdout cases are counted in descriptive
Council totals **only**, not as forward evidence. All report data is PAPER.

## Quantitative signal evidence

The [scikit-learn study](../../../docs/council/INDEX.md#quantitative-signal-study)
and its synthetic research record are stored under
`research/quant/scikit-learn/2026-12-05/` in the private research bucket.
Use this prefix for the dated PDF and its JSON evidence manifest. The daily
worker reads the settled PAPER journal, so archived synthetic OHLCV evidence
does not count toward its sample floor or model review.

### AWS dashboard hosting readiness

The repo now has a root `amplify.yml` for the existing Next.js 15
`runtime/web-ui` application. The build will fail closed until both of
the following server-side environment settings exist in the Amplify branch:

- `ATLAS_BACKEND_ORIGIN`: a reachable HTTPS URL for the owner-authenticated
  private FastAPI backend (NOT localhost and not the Windows/MT5 worker);
- `ATLAS_AWS_OWNER_API_VERIFIED=true`: operator attestation **only after**
  testing signed-out 401, signed-in non-owner 403, owner 200 on
  `/api/runtime/training`, and broker-order denial on external requests.

**The backend must be deployed securely FIRST.** The existing API includes
other routes besides the training overview; simply exposing it on the public
internet without route review and strong authentication would be unsafe.
No IAM credentials, Supabase service keys, MT5 tokens or passwords belong in
`NEXT_PUBLIC_*` / `VITE_*`, GitHub or browser state. Use a private
server-side secrets service and proper domain/TLS/cookie settings.

Amplify creates billable hosting resources. GitHub repository access must be
connected by the account owner in the AWS console, and the first release
should be a protected preview. A public production rollout needs a separate
review and approval; a compiled app alone does not prove authenticated
training dashboard availability.

### Scope limits

- No FxPro DEMO/LIVE execution or order APIs
- No remote Windows monitor or second PAPER worker
- No changes to the active Council weights
- No database required: avoid creating Prisma Postgres, RDS, DynamoDB
  or a duplicate AppDeploy site without a concrete persistence requirement
- S3 and Lambda will incur usage-dependent charges after deployment
- AWS resource names and public URLs are determined **only** by successful
  deployment output, never guessed
