# ATLAS Supabase SSR authentication setup

The Next.js frontend uses `@supabase/ssr` with the Supabase PKCE flow. The App Router callback exchanges the authorization code for a cookie-backed session, and `middleware.ts` refreshes that session on requests. The existing FastAPI authentication boundary remains in place: the frontend sends the current access token to `/backend/auth/session`, and the API issues its own HttpOnly `atlas_session` cookie.

## Environment

Set these variables for the Next.js application:

```env
NEXT_PUBLIC_SUPABASE_URL=https://YOUR_PROJECT_REF.supabase.co
NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY=sb_publishable_REPLACE_WITH_PROJECT_PUBLISHABLE_KEY
```

Set these server-side variables for the FastAPI service:

```env
SUPABASE_URL=https://YOUR_PROJECT_REF.supabase.co
SUPABASE_PUBLISHABLE_KEY=sb_publishable_REPLACE_WITH_PROJECT_PUBLISHABLE_KEY
```

The local frontend values belong in `.env.local`; the local API values belong in `runtime/private-api/.env`. Both files are ignored by Git. Never put a Supabase secret or `service_role` key in a `NEXT_PUBLIC_*` variable or commit local environment files.

## Supabase Auth URL configuration

In Supabase Dashboard → Authentication → URL Configuration:

- Set the Site URL to the canonical ATLAS production origin.
- Add `https://justai-atlas.online/auth/callback` to the allowed redirect URLs when that is the active production origin.
- Add `http://localhost:3000/auth/callback` for local development.
- Add any preview/staging callback origins individually; do not use a broad wildcard for production.

Google OAuth must remain enabled in Supabase Authentication → Providers, with the correct Google client credentials and callback URL configured there.

## Session behavior

1. Google OAuth and email magic links return to `/auth/callback`.
2. The Route Handler exchanges the PKCE authorization code and stores the Supabase session in cookies.
3. Middleware refreshes the Supabase session cookie when one is present.
4. The login component syncs the latest access token to the existing FastAPI session endpoint on initial restore and token refresh.
5. Signing out ends the current Supabase session and clears the FastAPI HttpOnly cookie.

This integration does not create trading tables, change database policies, grant broker permissions, or enable live execution. ATLAS remains paper-first.
