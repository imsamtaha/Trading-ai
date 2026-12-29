import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { MarketIndicatorsPanel } from "@/features/market/market-indicators-panel";

const market = {
  symbol: "BTCUSDT",
  price: 67250,
  interval: "1m",
  technical: {
    trend: "bullish",
    momentum: "bullish",
    macd_signal: "bullish",
    volume_state: "high",
    indicators: {
      ema_20: 67100,
      ema_50: 66800,
      rsi_14: 61.5,
      macd: { macd: 120, signal: 95, histogram: 25 },
      atr_14: 145,
    },
    levels: { support: 66000, resistance: 68000 },
  },
  structure: { structure: "bullish" },
  smc: { bias: "BULLISH", break_of_structure: "BULLISH", liquidity_sweeps: [], fair_value_gaps: [], evidence: ["Bullish break of structure"] },
  higher_timeframe_bias: "BULLISH",
  higher_timeframe_alignment: true,
  setup_status: "WATCH",
  as_of: "2026-12-30T00:00:00Z",
  execution: "disabled" as const,
};

describe("MarketIndicatorsPanel", () => {
  it("renders the v4.2 research indicators and a non-executable directional watch", () => {
    render(<MarketIndicatorsPanel market={market} language="en" status="ready" />);
    expect(screen.getByText("RSI (14)")).toBeInTheDocument();
    expect(screen.getByText("61.5")).toBeInTheDocument();
    expect(screen.getByText("MACD histogram")).toBeInTheDocument();
    expect(screen.getByText("25")).toBeInTheDocument();
    expect(screen.getByText("BULLISH WATCH")).toBeInTheDocument();
    expect(screen.getByText(/research only/i)).toBeInTheDocument();
    expect(screen.queryByText(/^BUY$/i)).not.toBeInTheDocument();
    expect(screen.queryByText(/^SELL$/i)).not.toBeInTheDocument();
  });

  it("shows unavailable values instead of inventing indicator readings", () => {
    render(<MarketIndicatorsPanel market={null} language="en" status="unavailable" />);
    expect(screen.getByText(/market data unavailable/i)).toBeInTheDocument();
    expect(screen.queryByText("BTCUSDT")).not.toBeInTheDocument();
  });
});
