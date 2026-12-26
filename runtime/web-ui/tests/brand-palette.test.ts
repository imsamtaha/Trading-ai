import { describe, expect, it } from "vitest";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";

const globalsCss = readFileSync(resolve(process.cwd(), "app/globals.css"), "utf8");

describe("ATLAS × Aurora dashboard palette", () => {
  it("uses the Aurora dark navy surfaces while preserving ATLAS orange branding", () => {
    expect(globalsCss).toContain("--atlas-bg: #070b12");
    expect(globalsCss).toContain("--atlas-surface: #0f172a");
    expect(globalsCss).toContain("--atlas-surface-2: #1e293b");
    expect(globalsCss).toContain("--atlas-orange: #ff7417");
  });

  it("exposes Aurora semantic accent colors for market and AI states", () => {
    expect(globalsCss).toContain("--atlas-green: #00e676");
    expect(globalsCss).toContain("--atlas-cyan: #00e5ff");
    expect(globalsCss).toContain("--atlas-gold: #ffd700");
    expect(globalsCss).toContain("--atlas-red: #ff5252");
  });
});
