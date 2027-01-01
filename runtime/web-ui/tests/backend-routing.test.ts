import { describe, expect, it } from "vitest";
import config from "@/next.config";

describe("public ATLAS backend routing", () => {
  it("proxies only public market data, private profile, and authentication paths", async () => {
    const routes = await config.rewrites!();
    const afterFiles = Array.isArray(routes) ? routes : routes.afterFiles ?? [];
    const sources = afterFiles.map((route: { source: string }) => route.source);
    for (const source of [
      "/backend/dashboard/broker-modes",
      "/backend/dashboard/binance-futures-public",
      "/backend/api/user/dashboard",
      "/backend/api/me",
      "/backend/auth/config",
      "/backend/auth/session",
    ]) {
      expect(sources).toContain(source);
    }
    for (const source of [
      "/backend/api/mt5-demo/connect",
      "/backend/api/mt5-demo/connect-real",
      "/backend/api/mt5-demo/state",
      "/backend/api/mt5-demo/order",
      "/backend/brokers/preview",
      "/backend/api/execution-guard/status",
    ]) {
      expect(sources).not.toContain(source);
    }
  });
});
