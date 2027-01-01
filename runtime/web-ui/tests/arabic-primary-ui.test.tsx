import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { AccountConnection } from "@/features/trades/account-connection";

describe("Arabic-primary ATLAS provider view", () => {
  it("renders read-only data source status in Arabic", () => {
    render(<AccountConnection language="ar" />);
    expect(screen.getByRole("heading", { name: "مصادر البيانات" })).toBeInTheDocument();
    expect(screen.getByText("قراءة فقط")).toBeInTheDocument();
    expect(screen.queryByLabelText(/كلمة المرور/)).toBeNull();
  });
});
