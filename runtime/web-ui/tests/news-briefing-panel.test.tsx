import { afterEach, expect, it, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import { NewsBriefingPanel } from "@/features/market/news-briefing-panel";

afterEach(() => vi.unstubAllGlobals());

it("shows no more than three publisher-origin headlines and safe source links", async () => {
  const fetcher = vi.fn().mockResolvedValue(new Response(JSON.stringify({
    headlines: [
      { title: "Central bank publishes statement", source: "Federal Reserve", url: "https://www.federalreserve.gov/a.htm" },
      { title: "ECB publishes update", source: "European Central Bank", url: "https://www.ecb.europa.eu/b.htm" },
      { title: "BBC Arabic headline", source: "BBC Arabic", url: "https://www.bbc.com/arabic/c.htm" },
      { title: "Extra row must not render", source: "Publisher", url: "https://example.org/d.htm" },
    ],
  }), { status: 200 }));
  vi.stubGlobal("fetch", fetcher);

  render(<NewsBriefingPanel language="en" />);
  expect(await screen.findByRole("heading", { name: "Verified publisher headlines" })).toBeInTheDocument();
  expect(screen.getByText("Central bank publishes statement")).toBeInTheDocument();
  expect(screen.getByText("ECB publishes update")).toBeInTheDocument();
  expect(screen.getByText("BBC Arabic headline")).toBeInTheDocument();
  expect(screen.queryByText("Extra row must not render")).toBeNull();

  const sourceLinks = screen.getAllByRole("link", { name: "Source" });
  expect(sourceLinks).toHaveLength(3);
  expect(sourceLinks[0]).toHaveAttribute("target", "_blank");
  expect(sourceLinks[0]).toHaveAttribute("rel", "noopener noreferrer");
  expect(fetcher.mock.calls[0][0]).toBe("/backend/dashboard/market-briefing");
});
