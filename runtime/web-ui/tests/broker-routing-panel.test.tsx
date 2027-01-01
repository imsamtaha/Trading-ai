import { afterEach, expect, it, vi } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import { BrokerRoutingPanel } from "@/features/execution/broker-routing-panel";

afterEach(() => vi.unstubAllGlobals());

it("shows public provider state without account or execution choices", async () => {
  const fetch = vi.fn().mockResolvedValue(new Response(JSON.stringify({
    brokers: {
      binance: { label: "Binance public markets", products: ["SPOT", "USDT_M_FUTURES"], public_market_data: { enabled: true, credential_free: true }, execution: "DISABLED" },
      fxpro_mt5: { label: "FxPro MT5", products: ["MT5"], public_market_data: { enabled: false, status: "NOT_CONNECTED" }, execution: "DISABLED" },
    },
    selected_mode: "read_only", market_data_only: true,
    demo_order_execution_enabled: false, live_order_execution_enabled: false, live_activation_allowed: false,
    reason: "Read-only public market data only.",
  }), { status: 200 }));
  vi.stubGlobal("fetch", fetch);
  render(<BrokerRoutingPanel language="en" />);
  expect(await screen.findByText("Public data available")).toBeInTheDocument();
  expect(screen.getByText("Not connected")).toBeInTheDocument();
  expect(screen.getByText("Order execution is disabled.")).toBeInTheDocument();
  expect(screen.queryByLabelText("Broker")).toBeNull();
  expect(screen.queryByLabelText("Execution mode")).toBeNull();
  expect(screen.queryByRole("button")).toBeNull();
  await waitFor(() => expect(fetch).toHaveBeenCalledTimes(1));
  expect(fetch.mock.calls[0][0]).toContain("/backend/dashboard/broker-modes");
  expect(fetch.mock.calls[0][1].method).toBeUndefined();
});
