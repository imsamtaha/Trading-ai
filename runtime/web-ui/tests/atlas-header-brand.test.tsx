import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { AtlasHeaderBrand } from "@/components/brand/atlas-header-brand";

describe("ATLAS header brand", () => {
  it("shows ATLAS INTELLIGENCE with by JUST AI directly underneath", () => {
    render(<AtlasHeaderBrand />);
    expect(screen.getByRole("heading", { name: "ATLAS INTELLIGENCE" })).toBeInTheDocument();
    expect(screen.getByText("by JUST AI")).toBeInTheDocument();
    expect(screen.getByRole("img", { name: "ATLAS Jaguar Shield" })).toBeInTheDocument();
  });
});
