import { afterEach, expect, it, vi } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import { PublicMarketPanel } from "@/features/market/public-market-panel";

vi.mock("@/features/chart/trading-chart", () => ({
  TradingChart: () => <div data-testid="public-market-chart" />,
}));
afterEach(() => vi.unstubAllGlobals());

it("renders public Futures reference metrics without exposing account or order actions", async () => {
  const response = {
    provider: "Binance USDⓈ-M Futures public REST",
    data_scope: "PUBLIC_MARKET_REFERENCE_ONLY",
    symbol: "BTCUSDT",
    interval: "15m",
    quote: {
      last_price: 43000.5,
      price_change_percent_24h: 1.25,
      high_price_24h: 43500,
      low_price_24h: 42100,
      base_volume_24h: 1500,
      quote_volume_24h: 64000000,
      open_time: 1700000000000,
      close_time: 1700086400000,
    },
    candles: [{ time: 1700000000, open: 42000, high: 43000, low: 41000, close: 42500 }],
    candles_count: 120,
    as_of: "2027-01-01T00:00:00Z",
    account_access: "NOT_AVAILABLE",
    order_execution: "DISABLED",
    disclaimer: "Public reference data only.",
  };
  const fetch = vi.fn().mockResolvedValue(new Response(JSON.stringify(response), { status: 200 }));
  vi.stubGlobal("fetch", fetch);
  render(<PublicMarketPanel language="en" />);
  expect(await screen.findByText("Futures market reference")).toBeInTheDocument();
  expect(await screen.findByText("43,000.5")).toBeInTheDocument();
  expect(screen.getByTestId("public-market-chart")).toBeInTheDocument();
  expect(screen.getByLabelText("Symbol")).toBeInTheDocument();
  expect(screen.getByLabelText("Interval")).toBeInTheDocument();
  expect(screen.queryByRole("button", { name: /buy|sell|close|order/i })).toBeNull();
  await waitFor(() => expect(fetch).toHaveBeenCalledTimes(1));
  expect(fetch.mock.calls[0][0]).toContain("/backend/dashboard/binance-futures-public");
});
