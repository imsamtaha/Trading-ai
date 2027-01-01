import { describe, expect, it, vi } from "vitest";
import AtlasPage from "@/app/page";

const { redirect } = vi.hoisted(() => ({ redirect: vi.fn() }));
vi.mock("next/navigation", async (importOriginal) => ({
  ...await importOriginal<typeof import("next/navigation")>(),
  redirect,
}));

describe("ATLAS service entry", () => {
  it("opens the ATLAS dashboard by default", () => {
    AtlasPage();
    expect(redirect).toHaveBeenCalledWith("/dashboard");
  });
});
