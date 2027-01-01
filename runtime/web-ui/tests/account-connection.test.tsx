import { expect, it } from "vitest";
import { render, screen } from "@testing-library/react";
import { AccountConnection } from "@/features/trades/account-connection";

it("does not render broker credentials or account-type controls", () => {
  render(<AccountConnection language="en" />);
  expect(screen.queryByLabelText(/MT5 login/i)).toBeNull();
  expect(screen.queryByLabelText(/MT5 password/i)).toBeNull();
  expect(screen.queryByLabelText(/account type/i)).toBeNull();
  expect(screen.getByRole("heading", { name: "Data sources" })).toBeInTheDocument();
});
