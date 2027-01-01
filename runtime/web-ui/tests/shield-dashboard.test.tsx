import { fireEvent, render, screen } from "@testing-library/react";
import { beforeEach, expect, it, vi } from "vitest";
import DashboardPage from "@/app/dashboard/page";
import { AtlasApiError } from "@/lib/api/client";
import { getDashboardState } from "@/lib/api/dashboard";

vi.mock("@/lib/api/dashboard", () => ({ getDashboardState: vi.fn() }));
beforeEach(() => { localStorage.clear(); vi.resetAllMocks(); });

it("keeps the private account behind sign-in and remembers the workspace language", async () => {
  vi.mocked(getDashboardState).mockRejectedValue(new AtlasApiError("/api/user/dashboard", 401, "Sign in"));
  render(<DashboardPage />);
  expect(screen.getByText(/PAPER MODE/)).toBeInTheDocument();
  expect(screen.getByText(/LIVE EXECUTION OFF/)).toBeInTheDocument();
  expect(screen.getByRole("heading", { name: "حماية المنصة" })).toBeInTheDocument();
  expect(screen.getByText("معطّلة")).toBeInTheDocument();
  expect(screen.getByRole("heading", { name: "مراجعة المجلس" })).toBeInTheDocument();
  expect(screen.getByText("المراجعة الورقية فقط")).toBeInTheDocument();
  expect(screen.getByText("بيانات السوق للقراءة فقط")).toBeInTheDocument();
  expect(await screen.findByRole("link", { name: "سجّل الدخول لعرض حسابك" })).toHaveAttribute("href", "/login?returnTo=/dashboard");
  fireEvent.click(screen.getByRole("button", { name: "English" }));
  expect(screen.getByRole("main")).toHaveAttribute("dir", "ltr");
  expect(localStorage.getItem("atlas-dashboard-language")).toBe("en");
  expect(screen.getByRole("link", { name: "Council training" })).toHaveAttribute("href", "https://justai-atlas.online/#training");
  expect(screen.queryByText("Open Positions")).toBeNull();
  expect(screen.queryByRole("link", { name: "Manage connection" })).toBeNull();
});

it("allows a failed account request to be retried", async () => {
  localStorage.setItem("atlas-dashboard-language", "en");
  vi.mocked(getDashboardState).mockRejectedValueOnce(new Error("Offline"))
    .mockRejectedValueOnce(new AtlasApiError("/api/user/dashboard", 401, "Sign in"));
  render(<DashboardPage />);
  fireEvent.click(await screen.findByRole("button", { name: "Retry" }));
  expect(await screen.findByRole("link", { name: "Sign in to view your account" })).toBeInTheDocument();
  expect(getDashboardState).toHaveBeenCalledTimes(2);
});

it("shows a bilingual Council review workspace without live-execution controls", async () => {
  vi.mocked(getDashboardState).mockRejectedValue(new AtlasApiError("/api/user/dashboard", 401, "Sign in"));
  render(<DashboardPage />);
  expect(screen.getByRole("heading", { name: "مراجعة المجلس" })).toBeInTheDocument();
  expect(screen.getByText("المراجعة الورقية فقط")).toBeInTheDocument();
  expect(screen.getByText("الأدلة والتحقق")).toBeInTheDocument();
  expect(screen.getByText("مراجعة المخاطر")).toBeInTheDocument();
  expect(screen.getByText("القرار في المحاكاة فقط")).toBeInTheDocument();
  expect(screen.queryByRole("button", { name: /enable live|start live|activate trading/i })).toBeNull();
  fireEvent.click(screen.getByRole("button", { name: "English" }));
  expect(screen.getByRole("heading", { name: "Council Review" })).toBeInTheDocument();
  expect(screen.getByText("Paper review only")).toBeInTheDocument();
});
