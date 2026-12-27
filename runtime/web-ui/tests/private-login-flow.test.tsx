import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { PrivateLogin } from "@/features/auth/private-login";

const { createClientMock } = vi.hoisted(() => ({ createClientMock: vi.fn() }));
vi.mock("@/utils/supabase/client", () => ({ createClient: createClientMock }));

afterEach(() => {
  vi.unstubAllGlobals();
  vi.unstubAllEnvs();
  vi.clearAllMocks();
  window.history.replaceState({}, "", "/login");
});

function configureSupabase(session: { access_token?: string } | null = null, signInWithOAuth = vi.fn()) {
  vi.stubEnv("NEXT_PUBLIC_SUPABASE_URL", "https://example.supabase.co");
  createClientMock.mockReturnValue({
    auth: {
      getSession: async () => ({ data: { session } }),
      signInWithOAuth,
      signInWithOtp: vi.fn().mockResolvedValue({}),
      signOut: vi.fn().mockResolvedValue({}),
    },
  });
  return signInWithOAuth;
}

it("offers Supabase Google OAuth when direct Google client ID is absent", async () => {
  configureSupabase();
  render(<PrivateLogin />);
  await waitFor(() => expect(screen.getByRole("button", { name: "Continue with Google" })).toBeEnabled());
  expect(screen.getByRole("status")).toHaveTextContent("Sign in with Google");
});

it("exchanges the returned OAuth session for the backend cookie", async () => {
  window.history.replaceState({}, "", "/login?code=oauth-code");
  configureSupabase({ access_token: "returned-token" });
  const fetcher = vi.fn().mockResolvedValue(new Response(JSON.stringify({ status: "ok" }), { status: 200 }));
  vi.stubGlobal("fetch", fetcher);
  render(<PrivateLogin />);
  await waitFor(() => expect(fetcher).toHaveBeenCalledWith("/backend/auth/session", expect.objectContaining({
    method: "POST", credentials: "same-origin", body: JSON.stringify({ access_token: "returned-token" }),
  })));
  expect(screen.getByRole("status")).toHaveTextContent("Finishing sign-in…");
});

it("enables Google for a signed-out user and invokes OAuth when pressed", async () => {
  window.history.replaceState({}, "", "/login?returnTo=%2Fdashboard%23ai");
  const oauth = vi.fn().mockResolvedValue({ data: {}, error: { message: "test provider response" } });
  configureSupabase(null, oauth);
  render(<PrivateLogin />);
  const google = screen.getByRole("button", { name: "Continue with Google" });
  await waitFor(() => expect(google).toBeEnabled());
  fireEvent.click(google);
  await waitFor(() => expect(oauth).toHaveBeenCalledWith({ provider: "google", options: { redirectTo: "http://localhost:3000/login?auth=callback&returnTo=%2Fbackend%2Fapi%2Fme", skipBrowserRedirect: true } }));
  await waitFor(() => expect(screen.getByRole("status")).toHaveTextContent("Google sign-in is unavailable"));
  expect(google).toBeEnabled();
});

it("reports a failed OAuth callback and removes provider error data from the URL", async () => {
  window.history.replaceState({}, "", "/login?auth=callback&error=server_error&error_code=unexpected_failure&error_description=private-provider-detail&returnTo=%2Fdashboard#error=server_error");
  configureSupabase();
  render(<PrivateLogin />);
  await waitFor(() => expect(screen.getByRole("status")).toHaveTextContent("Google sign-in could not be completed"));
  expect(screen.queryByText("private-provider-detail")).not.toBeInTheDocument();
  expect(window.location.search).not.toContain("error");
  expect(window.location.hash).toBe("");
  expect(window.location.search).toContain("returnTo=%2Fdashboard");
  await waitFor(() => expect(screen.getByRole("button", { name: "Email link" })).toBeEnabled());
});
