import { describe, expect, it } from "vitest";
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";

const globalsCss = readFileSync(
  fileURLToPath(new URL("../app/globals.css", import.meta.url)),
  "utf8",
);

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
