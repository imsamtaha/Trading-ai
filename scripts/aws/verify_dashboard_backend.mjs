#!/usr/bin/env node
// Fail closed before publishing owner-only ATLAS dashboard on AWS Amplify.
const origin = process.env.ATLAS_BACKEND_ORIGIN || "";
let url;
try {
  url = new URL(origin);
} catch {
  throw new Error("ATLAS_BACKEND_ORIGIN must be configured with the deployed HTTPS API origin.");
}
const forbidden = new Set(["localhost", "127.0.0.1", "::1", "[::1]", "0.0.0.0"]);
if (url.protocol !== "https:" || !url.hostname || forbidden.has(url.hostname.toLowerCase())
    || url.username || url.password || url.pathname !== "/" || url.search || url.hash) {
  throw new Error("Unsafe backend origin: use an authenticated HTTPS API origin, with no path or credentials.");
}
if (process.env.ATLAS_AWS_OWNER_API_VERIFIED !== "true") {
  throw new Error("ATLAS_AWS_OWNER_API_VERIFIED=true is required after verifying owner-only /api/runtime/training and broker-order denial.");
}
process.stdout.write("ATLAS AWS dashboard configuration preflight: PASS (operator attestation; verify actual network/auth separately).\n");
