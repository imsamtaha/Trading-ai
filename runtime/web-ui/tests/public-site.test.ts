import { describe, expect, it } from "vitest";
import { siteOrigin } from "@/lib/public-site";

describe("public site metadata origin", () => {
  it("always exposes a valid canonical HTTPS origin", () => {
    const parsed = new URL(siteOrigin);
    expect(parsed.protocol).toBe("https:");
    expect(parsed.origin).toBe(siteOrigin);
  });
});
