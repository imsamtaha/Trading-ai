# ATLAS Supabase SSR authentication setup

The Next.js frontend uses `@supabase/ssr` with the Supabase PKCE flow. The App Router callback exchanges the authorization code for a cookie-backed session, and `middleware.ts` refreshes that session. The existing FastAPI authentication boundary remains in place: the frontend sends the current access token to `/backend/auth/session`, and the API issues its own HttpOnly `atlas_session` cookie.

## Production hosting and environment

The AWS Amplify build configuration in the repository uses `appRoot: runtime/web-ui`. Configure the environment variables on that Amplify app before connecting or publishing the branch:

```env
NEXT_PUBLIC_SUPABASE_URL=https://dursjyqvrquapwwtkhoc.supabase.co
NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY=sb_publishable_REPLACE_WITH_PROJECT_PUBLISHABLE_KEY
ATLAS_BACKEND_ORIGIN=https://YOUR_VERIFIED_ATLAS_API_ORIGIN
ATLAS_AWS_OWNER_API_VERIFIED=true
```

Replace the publishable-key placeholder with the project's actual publishable key, and replace the API origin with the verified HTTPS API origin (origin only: no path, credentials, query, or fragment). The Amplify pre-build guard deliberately refuses to publish unless `ATLAS_BACKEND_ORIGIN` is a safe HTTPS origin and `ATLAS_AWS_OWNER_API_VERIFIED=true` is set. Set that attestation only after checking owner-only runtime/training access and confirming broker-order denial on the target API. Do not set it merely to make the build pass.

The root `vercel.json` deploys the static `web/` directory; it is not the deployment configuration for this Next.js SSR app. The repository's root Cloud Run Dockerfile also builds the Python service, not `runtime/web-ui`. Do not assume a deployment of either target publishes this Next.js application.

## Supabase Auth URL configuration

In Supabase Dashboard → Authentication → URL Configuration:

- Set the Site URL to `https://justai-atlas.online` (the origin, without a path).
- Add `https://justai-atlas.online/auth/callback` to the allowed redirect URLs.
- Add `http://localhost:3000/auth/callback` for local development.
- Add preview/staging callback URLs individually when those environments are enabled; avoid broad wildcards in production.

Google OAuth and email magic-link providers are currently enabled on the project. Keep the correct Google OAuth client ID and Supabase provider callback configured in Authentication → Sign In / Providers → Google.

## Backend environment

The FastAPI service that handles `/backend/auth/session` must also have these server-side variables in its own hosting environment:

```env
SUPABASE_URL=https://dursjyqvrquapwwtkhoc.supabase.co
SUPABASE_PUBLISHABLE_KEY=sb_publishable_REPLACE_WITH_PROJECT_PUBLISHABLE_KEY
```

For local development only, these values may be placed in `runtime/private-api/.env`. That file is Git-ignored and is not copied to AWS Amplify, Cloud Run, or any other deployment automatically. Never put a Supabase secret or `service_role` key in a `NEXT_PUBLIC_*` variable or commit local environment files.

## Session behavior

1. Google OAuth and email magic links return to `/auth/callback`.
2. The Route Handler exchanges the PKCE authorization code and stores the Supabase session in cookies.
3. Middleware refreshes the Supabase session cookie when one is present.
4. The login component syncs the latest access token to the existing FastAPI session endpoint on initial restore and token refresh.
5. Signing out ends the current Supabase session and clears the FastAPI HttpOnly cookie.

This integration creates no database tables, applies no migrations, changes no RLS policies, adds no broker credentials, and does not enable live execution. ATLAS remains paper-first.
