import { NextRequest, NextResponse } from "next/server";
import { safeReturnTo } from "@/features/auth/session";
import { createClient } from "@/utils/supabase/server";

export async function GET(request: NextRequest) {
  const requestUrl = new URL(request.url);
  const code = requestUrl.searchParams.get("code");
  const returnTo = safeReturnTo(
    requestUrl.searchParams.get("returnTo") ?? requestUrl.searchParams.get("next"),
  );

  if (code) {
    try {
      const supabase = await createClient();
      const { error } = await supabase.auth.exchangeCodeForSession(code);

      if (!error) {
        const destination = new URL("/login", requestUrl.origin);
        destination.searchParams.set("auth", "callback");
        destination.searchParams.set("returnTo", returnTo);
        const response = NextResponse.redirect(destination);
        response.headers.set("Cache-Control", "private, no-store");
        return response;
      }
    } catch {
      // Fall through to a sanitized sign-in error without exposing provider details.
    }
  }

  const destination = new URL("/login", requestUrl.origin);
  destination.searchParams.set("error", "auth_callback_failed");
  destination.searchParams.set("returnTo", returnTo);
  const response = NextResponse.redirect(destination);
  response.headers.set("Cache-Control", "private, no-store");
  return response;
}
