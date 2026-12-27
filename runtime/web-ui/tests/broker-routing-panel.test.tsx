import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { BrokerRoutingPanel } from "@/features/execution/broker-routing-panel";

afterEach(() => vi.unstubAllGlobals());

it("loads broker choices and previews each broker's execution mode through the backend", async () => {
  const fetch = vi.fn()
    .mockResolvedValueOnce(new Response(JSON.stringify({
      brokers: [
        { id: "binance_usdm_futures", name: "Binance USDⓈ-M Futures", order_submission_ready: false },
        { id: "fxpro_mt5", name: "FxPro MT5", order_submission_ready: true },
        { id: "ctrader", name: "cTrader", order_submission_ready: false },
      ],
      default_mode: "signals_only",
      live_execution_enabled: false,
      automatic_execution_enabled: false,
    }), { status: 200 }))
    .mockResolvedValueOnce(new Response(JSON.stringify({
      broker_id: "fxpro_mt5", mode: "manual", may_submit_orders: false,
      requires_one_time_confirmation: true, status: "locked",
    }), { status: 200 }));
  vi.stubGlobal("fetch", fetch);
  render(<BrokerRoutingPanel language="en" />);
  await screen.findByText("FxPro MT5");
  fireEvent.change(screen.getByLabelText("Broker"), { target: { value: "fxpro_mt5" } });
  fireEvent.change(screen.getByLabelText("Execution mode"), { target: { value: "manual" } });
  fireEvent.click(screen.getByRole("button", { name: "Check availability" }));
  await waitFor(() => expect(fetch).toHaveBeenCalledTimes(2));
  expect(fetch.mock.calls[1][0]).toContain("/backend/brokers/preview");
  expect(JSON.parse(fetch.mock.calls[1][1].body)).toMatchObject({ broker_id: "fxpro_mt5", mode: "manual" });
  expect(await screen.findByRole("status")).toHaveTextContent("Locked");
  expect(screen.getByText(/one-time confirmation/i)).toBeInTheDocument();
});

it("keeps unavailable broker order modes locked and explains signal-only mode", async () => {
  const fetch = vi.fn().mockResolvedValue(new Response(JSON.stringify({
    brokers: [{ id: "binance_usdm_futures", name: "Binance USDⓈ-M Futures", order_submission_ready: false }],
    default_mode: "signals_only", live_execution_enabled: false, automatic_execution_enabled: false,
  }), { status: 200 }));
  vi.stubGlobal("fetch", fetch);
  render(<BrokerRoutingPanel language="en" />);
  await screen.findByText("Binance USDⓈ-M Futures");
  expect(screen.getByText(/signals only is available/i)).toBeInTheDocument();
  expect(screen.getByRole("button", { name: "Check availability" })).toBeEnabled();
});
