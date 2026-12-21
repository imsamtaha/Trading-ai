# ATLAS — Binance Fast API partner-readiness package

**Status:** Prepared for partner application; not submitted or approved.  
**Target UX:** A user taps **Connect Binance**, authorizes ATLAS on Binance, and returns to ATLAS without manually creating or copying API keys.  
**Business email:** info@justai-atlas.online  
**Primary Binance/account contact:** business.samirtaha@gmail.com  
**Additional project contacts:** imsamtaha.ai@gmail.com; Iam.samtahs@gmail.com  
**Main domain:** https://justai-atlas.online

> The email addresses above are project contact details only. They do not establish ownership of a Binance account, prove a legal entity, or authorize access to anyone's exchange account.

## 1. Required Binance onboarding

Binance Fast API is an approval-gated integration. According to Binance's current developer documentation, ATLAS must:

1. Sign in to Binance Developer Center using a verified enterprise/entity account.
2. Apply for **Entity KYB** and **OAuth Security KYB**.
3. After Binance approves both reviews, create the OAuth client, upload a 60×60 application logo, and register exact callback/redirect URLs.
4. Request only the OAuth scopes needed for the approved product set.
5. Integrate the Binance Fast API SDK/OAuth flow and Fast API endpoints.
6. Complete Binance's security review and end-to-end authorization testing before enabling user connections.

Binance documentation says review stages are Binance-controlled; this repository cannot submit or approve them on ATLAS's behalf. Binance also notes that a Binance account can connect to only one link platform through Fast API. Users must be warned before they authorize ATLAS.

Official references:
- Fast API overview: https://developers.binance.info/en/docs/products/oms/Fast-API/overview
- OMS integration guide: https://developers.binance.info/en/docs/products/oms/integration-guide
- Fast API FAQ: https://www.binance.com/en/support/faq/detail/6aa7e2253c544d91b60746bfd03fd75d
- Fast API announcement: https://www.binance.com/en/support/announcement/detail/2869ef5bfb81420691ebed1bcca272f7

## 2. ATLAS application profile — fields to complete

| Binance application field | Prepared value / action |
|---|---|
| Product name | ATLAS Trading Intelligence |
| Applicant legal entity | **Required — provide registered legal entity name** |
| Entity registration country | **Required — provide country of incorporation** |
| Entity registration number | **Required — complete privately in Binance KYB portal** |
| Business email | info@justai-atlas.online |\n| Primary Binance/account contact | business.samirtaha@gmail.com |\n| Main domain | https://justai-atlas.online (owner-provided; DNS and HTTPS not verified) |
| Additional contacts | imsamtaha.ai@gmail.com; Iam.samtahs@gmail.com |
| Product purpose | User-authorized market intelligence, portfolio monitoring and automated trading execution on each user's own Binance account |
| Requested product families | Spot and USDⓈ-M Futures; request only the products ATLAS is ready to support and has legal approval to offer |
| App logo | **Required — prepare final 60×60 PNG/SVG source and upload through Developer Center** |
| Production website | https://justai-atlas.online (**owner-provided; deployment, DNS and HTTPS verification still required**) |
| Privacy policy URL | **Required — publish and provide final URL** |
| Terms of service URL | **Required — publish and provide final URL** |
| OAuth callback URL | **Required — exact HTTPS callback on deployed ATLAS domain** |
| Security contact | info@justai-atlas.online (owner-designated; confirm monitored and publish incident process) |
| Data retention/deletion policy | **Required — document and publish** |

Do not invent or submit placeholder entity, domain, callback, policy, or security details. Complete the outstanding fields in the Binance Developer Center only after the production domain and legal entity are verified.

## 3. OAuth scopes and permissions

Binance's Fast API overview lists these minimum scopes:
- `account:status`
- `create:apikey` for Spot/Margin and Futures trading permissions (or other product-specific scopes only if separately needed)
- `user:openId`

Request the minimum scope set Binance approves for ATLAS. Do not request margin loans, repayment, transfer, withdrawals, or unrelated wallet permissions. The application must never ask users for Binance passwords, 2FA codes, passkeys, or seed phrases.

**Important:** Fast API key creation can grant trading permissions. It is not equivalent to read-only OAuth login. User consent must clearly explain the exact products and trading permissions requested.

## 4. Proposed user experience

1. User creates an ATLAS account and completes ATLAS identity/eligibility checks.
2. User opens **Settings → Exchanges → Connect Binance**.
3. ATLAS explains the requested Spot and/or Futures trading permissions and that ATLAS strategies can place trades only within the user's approved settings.
4. User selects **Continue to Binance**.
5. Binance-hosted authorization/SDK dialog authenticates the user and collects consent.
6. Binance redirects to the registered ATLAS HTTPS callback with an authorization result.
7. ATLAS validates state, nonce, issuer, redirect and authorization response; exchanges/handles tokens strictly according to Binance's current protocol.
8. ATLAS completes Fast API key creation/status checks server-side, stores credentials encrypted in a secrets vault, and associates the exchange connection with the authenticated ATLAS user.
9. ATLAS shows **Connected** and starts in Demo/Paper mode. Live execution remains disabled until separately released and explicitly enabled by the user.

Never accept an authorization callback without state/CSRF validation and server-side verification. Never expose OAuth client secrets, access tokens, API secrets, or private credentials to the browser, logs, analytics, or support staff.

## 5. Required backend controls before launch

- Per-user exchange connection records with immutable ownership binding.
- Encrypted secret storage using a managed vault/KMS; envelope encryption and key rotation.
- Secrets redacted from API responses, logs, traces, error reports and admin screens.
- Strict tenant isolation for balances, orders, positions, fills, history and risk settings.
- Separate Demo and Live consent states; no implicit promotion from Demo to Live.
- No withdrawal, transfer, deposit-address, or wallet movement permissions.
- Per-user risk limits, order notional caps, leverage caps, symbol allowlists and daily loss limits.
- Idempotent order submission, exchange acknowledgement handling, fill reconciliation and duplicate-order protection.
- User-level disconnect/revocation and immediate stop of new order submissions.
- Platform kill switch, audit trail, incident response and credential deletion/rotation workflows.
- Re-authentication/consent renewal when required by Binance.
- Clear disclosure that users retain custody of assets in their own Binance accounts and that trading can lose money.

## 6. Launch gates

| Gate | Required evidence | Current status |
|---|---|---|
| Legal entity/KYB | Verified enterprise account and passed Entity KYB | Pending |
| OAuth security | Passed OAuth Security KYB | Pending |
| Client registration | Client ID, secret, logo, callback configured by Binance | Pending |
| Scopes | Binance-approved scope set for Spot and/or Futures | Pending |
| Integration | Server-side OAuth/Fast API implementation against approved docs/SDK | Not implemented |
| Security | Threat model, penetration/security review, secrets and tenant-isolation tests | Pending |
| Demo validation | Per-user demo/paper tests, reconciliation and kill-switch evidence | Pending |
| Production release | Binance approval, legal review, operational sign-off and explicit live authorization | Disabled |

## 7. ATLAS current implementation boundary

The existing broker-mode registry is a configuration/status surface only. It does not perform Binance OAuth, Fast API key creation, account linking, multi-tenant credential storage, or live order routing. Do not label an account as connected merely because environment variables are present.

The first engineering milestone after Binance provides the approved client credentials and scopes is the OAuth callback + server-side Fast API connection service. The next milestone is per-user account isolation and paper/demo execution. Live order execution remains hard-disabled until a separately reviewed release.

## 8. Information ATLAS needs before the application can be submitted

The project owner must provide/confirm through a secure business workflow:
- Registered legal entity name and incorporation country.
- Whether the applicant already has a verified Binance enterprise/entity account.
- Production ATLAS HTTPS domain.
- Final callback URL on that domain.
- Public privacy policy and terms URLs.
- Final 60×60 logo.
- Which products are genuinely required at launch: Spot only, or Spot + USDⓈ-M Futures.
- A monitored security/incident contact.

Do not send company registration numbers, identity documents, Binance credentials, or API secrets in this repository or chat. Enter sensitive KYB information directly in Binance's official portal.
