import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { PrivateLogin } from "@/features/auth/private-login";

const auth = vi.hoisted(() => ({
  getSession: vi.fn(),
  onAuthStateChange: vi.fn(),
  signInWithOAuth: vi.fn(),
  signInWithOtp: vi.fn(),
  signOut: vi.fn(),
}));
vi.mock("@/utils/supabase/client", () => ({
  createClient: () => ({ auth }),
}));

beforeEach(() => {
  auth.getSession.mockResolvedValue({ data: { session: null }, error: null });
  auth.onAuthStateChange.mockReturnValue({ data: { subscription: { unsubscribe: vi.fn() } } });
  auth.signInWithOAuth.mockResolvedValue({ data: { url: "https://example.supabase.co/auth/v1/authorize" }, error: null });
  auth.signInWithOtp.mockResolvedValue({ error: null });
  auth.signOut.mockResolvedValue({ error: null });
  vi.stubEnv("NEXT_PUBLIC_SUPABASE_URL", "https://example.supabase.co");
});
afterEach(() => {
  vi.unstubAllGlobals();
  vi.unstubAllEnvs();
  window.history.replaceState({}, "", "/login");
});

it("offers Google and email sign-in when the browser client is configured", async () => {
  render(<PrivateLogin />);
  await waitFor(() => expect(screen.getByRole("button", { name: "Continue with Google" })).toBeEnabled());
  expect(screen.getByRole("button", { name: "Email link" })).toBeEnabled();
  expect(screen.getByRole("status")).toHaveTextContent("Sign in with Google");
});

it("exchanges a restored SSR callback session for the private ATLAS backend cookie", async () => {
  window.history.replaceState({}, "", "/login?auth=callback&returnTo=%2Fdashboard");
  auth.getSession.mockResolvedValue({ data: { session: { access_token: "returned-token" } }, error: null });
  const fetcher = vi.fn().mockResolvedValue(new Response(JSON.stringify({ status: "ok" }), { status: 200 }));
  vi.stubGlobal("fetch", fetcher);
  render(<PrivateLogin />);
  await waitFor(() => expect(fetcher).toHaveBeenCalledWith("/backend/auth/session", expect.objectContaining({
    method: "POST", credentials: "same-origin", body: JSON.stringify({ access_token: "returned-token" }),
  })));
});

it("starts Google OAuth with the PKCE server callback URL", async () => {
  render(<PrivateLogin />);
  const google = screen.getByRole("button", { name: "Continue with Google" });
  await waitFor(() => expect(google).toBeEnabled());
  fireEvent.click(google);
  await waitFor(() => expect(auth.signInWithOAuth).toHaveBeenCalledWith({
    provider: "google",
    options: { redirectTo: "http://localhost:3000/auth/callback?returnTo=%2Fbackend%2Fapi%2Fme", skipBrowserRedirect: true },
  }));
});

it("sanitizes failed OAuth callback details from the address bar", async () => {
  window.history.replaceState({}, "", "/login?error=auth_callback_failed&returnTo=%2Fdashboard");
  render(<PrivateLogin />);
  await waitFor(() => expect(screen.getByRole("status")).toHaveTextContent("Sign-in could not be completed"));
  expect(window.location.search).not.toContain("error");
  expect(window.location.search).toContain("returnTo=%2Fdashboard");
});
