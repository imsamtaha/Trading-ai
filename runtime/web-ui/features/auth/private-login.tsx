"use client";

import { useEffect, useRef, useState, type FormEvent } from "react";
import { createBackendSession, safeReturnTo, startGoogleOAuth } from "./session";
import { createClient } from "@/utils/supabase/client";
import type { AuthChangeEvent, Session, SupabaseClient } from "@supabase/supabase-js";

function currentReturnTo() {
  return safeReturnTo(new URLSearchParams(window.location.search).get("returnTo"));
}

export function PrivateLogin() {
  const [clientReady, setClientReady] = useState(false);
  const [status, setStatus] = useState("Checking secure sign-in…");
  const [signedIn, setSignedIn] = useState(false);
  const [busy, setBusy] = useState(false);
  const clientRef = useRef<SupabaseClient | null>(null);
  const failedReturn = useRef(false);

  useEffect(() => {
    let active = true;
    const returnedUrl = new URL(window.location.href);
    const fragment = new URLSearchParams(returnedUrl.hash.slice(1));
    failedReturn.current = returnedUrl.searchParams.has("error") || fragment.has("error");

    if (failedReturn.current) {
      for (const key of ["error", "error_code", "error_description", "code"]) {
        returnedUrl.searchParams.delete(key);
      }
      window.history.replaceState({}, "", returnedUrl.pathname + returnedUrl.search);
      setStatus("Sign-in could not be completed. Use the email link or contact ATLAS support.");
    }

    let client: SupabaseClient;
    try {
      client = createClient();
    } catch {
      setStatus("Authentication is not configured.");
      return () => { active = false; };
    }

    clientRef.current = client;
    setClientReady(true);

    const { data: { subscription } } = client.auth.onAuthStateChange((event: AuthChangeEvent, session: Session | null) => {
      if ((event === "TOKEN_REFRESHED" || event === "SIGNED_IN") && session?.access_token) {
        void createBackendSession(session.access_token).catch(() => {
          if (active) setStatus("Your private ATLAS session could not be refreshed. Please sign in again.");
        });
      }
    });

    void client.auth.getSession().then(async ({ data, error }) => {
      if (!active || failedReturn.current) return;
      if (error) {
        setStatus("Unable to restore the previous sign-in.");
        return;
      }

      const token = data.session?.access_token;
      if (!token) {
        setStatus("Sign in with Google or use an email link.");
        return;
      }

      try {
        // Re-issue the backend HttpOnly session on page load, and after Supabase refreshes.
        await createBackendSession(token);
        if (!active) return;
        if (new URLSearchParams(window.location.search).get("auth") === "callback") {
          window.location.assign(currentReturnTo());
          return;
        }
        setSignedIn(true);
        setStatus("Signed in. Continue to your account.");
      } catch {
        if (active) setStatus("Sign-in could not be completed. Please try again.");
      }
    }).catch(() => {
      if (active) setStatus("Unable to restore the previous sign-in.");
    });

    return () => {
      active = false;
      subscription.unsubscribe();
    };
  }, []);

  async function googleOAuth() {
    const client = clientRef.current;
    const supabaseUrl = process.env.NEXT_PUBLIC_SUPABASE_URL;
    if (!client || !supabaseUrl || busy) {
      if (!busy) setStatus("Secure sign-in is still loading. Try again in a moment.");
      return;
    }
    setBusy(true);
    setStatus("Opening Google sign-in…");
    try {
      const url = await startGoogleOAuth(client.auth, window.location.origin, supabaseUrl, currentReturnTo());
      window.location.assign(url);
    } catch {
      setBusy(false);
      setStatus("Google sign-in is unavailable right now. You can use the email link instead.");
    }
  }

  async function emailLogin(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const client = clientRef.current;
    if (!client || busy) {
      if (!busy) setStatus("Secure sign-in is still loading. Try again in a moment.");
      return;
    }

    const email = String(new FormData(event.currentTarget).get("email") || "").trim();
    if (!email) return;

    setBusy(true);
    setStatus("Sending your secure sign-in link…");
    try {
      const callback = new URL("/auth/callback", window.location.origin);
      callback.searchParams.set("returnTo", currentReturnTo());
      const result = await client.auth.signInWithOtp({ email, options: { emailRedirectTo: callback.href } });
      setStatus(result.error?.message ?? "Check your email for the secure sign-in link.");
    } catch {
      setStatus("Email sign-in is temporarily unavailable.");
    } finally {
      setBusy(false);
    }
  }

  async function signOut() {
    setBusy(true);
    try {
      await clientRef.current?.auth.signOut({ scope: "local" });
      await fetch("/backend/logout", { method: "POST", credentials: "same-origin" });
      setSignedIn(false);
      setStatus("Signed out.");
    } catch {
      setStatus("Unable to complete sign out. Please retry.");
    } finally {
      setBusy(false);
    }
  }

  return <div className="atlas-auth-stack">
    <button className="atlas-primary-button atlas-google-oauth" type="button" onClick={googleOAuth} disabled={!clientReady || busy}>
      <span className="atlas-google-mark" aria-hidden="true">G</span>
      <span>{busy ? "Please wait…" : "Continue with Google"}</span>
    </button>

    <div id="googleLogin" className="atlas-google-login" aria-hidden="true" />

    <div className="atlas-auth-divider"><span>or</span></div>

    <form className="atlas-email-login" onSubmit={emailLogin}>
      <label htmlFor="atlas-email">Email</label>
      <div className="atlas-email-row">
        <input id="atlas-email" name="email" type="email" autoComplete="email" placeholder="you@example.com" required />
        <button className="atlas-secondary-button" type="submit" disabled={!clientReady || busy}>Email link</button>
      </div>
    </form>

    {signedIn && <div className="atlas-signed-in-actions">
      <a className="atlas-primary-button" href={currentReturnTo()}>Continue to account</a>
      <button className="atlas-secondary-button" type="button" onClick={signOut} disabled={busy}>Sign out</button>
    </div>}

    <p id="account-status" className="atlas-auth-status" role="status" aria-live="polite">{status}</p>
  </div>;
}
