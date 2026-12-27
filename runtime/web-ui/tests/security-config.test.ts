import { describe, expect, it } from "vitest";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";

describe("browser-facing deployment config", () => {
  it("uses only public backend routing and publishable Supabase config in the example", () => {
    const example = readFileSync(resolve(process.cwd(), ".env.example"), "utf8");
    expect(example).toContain("ATLAS_BACKEND_ORIGIN=");
    expect(example).toContain("NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY=");
    expect(example).not.toMatch(/NEXT_PUBLIC_.*(?:SECRET|PASSWORD|TOKEN|SERVICE_ROLE)/i);
    const config = readFileSync(resolve(process.cwd(), "next.config.ts"), "utf8");
    expect(config).toContain('"/api/user/dashboard"');
  });
});
