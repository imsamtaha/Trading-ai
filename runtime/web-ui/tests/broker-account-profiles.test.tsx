import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { beforeEach, expect, it, vi } from "vitest";
import { BrokerAccountProfiles } from "@/features/execution/broker-account-profiles";

const { from } = vi.hoisted(() => ({ from: vi.fn() }));
vi.mock("@/utils/supabase/client", () => ({ createClient: () => ({ from }) }));

beforeEach(() => {
  let inserted = 0;
  from.mockReset();
  from.mockReturnValue({
    select: () => ({ order: async () => ({ data: [], error: null }) }),
    insert: (row: unknown) => ({ select: () => ({ single: async () => ({ data: { id: `profile-${++inserted}`, ...(row as object) }, error: null }) }) }),
  });
});

it("saves separate Binance and FxPro profiles and lets the user switch between them", async () => {
  render(<BrokerAccountProfiles language="en" />);
  const selector = await screen.findByLabelText("Broker account profile");

  fireEvent.change(screen.getByLabelText("Broker"), { target: { value: "binance_usdm_futures" } });
  fireEvent.change(screen.getByLabelText("Profile name"), { target: { value: "Binance Main" } });
  fireEvent.change(screen.getByLabelText("Account username or ID"), { target: { value: "sam-binance-01" } });
  fireEvent.click(screen.getByRole("button", { name: "Save profile" }));
  expect(await screen.findByText("Profile saved — broker not connected.")).toBeInTheDocument();

  fireEvent.change(screen.getByLabelText("Broker"), { target: { value: "fxpro_mt5" } });
  fireEvent.change(screen.getByLabelText("Profile name"), { target: { value: "FxPro Demo" } });
  fireEvent.change(screen.getByLabelText("Account username or ID"), { target: { value: "592031391" } });
  fireEvent.change(screen.getByLabelText("Server (optional)"), { target: { value: "FxPro-MT5 Demo" } });
  fireEvent.click(screen.getByRole("button", { name: "Save profile" }));

  await waitFor(() => expect(within(selector).getAllByRole("option")).toHaveLength(2));
  fireEvent.change(selector, { target: { value: "profile-1" } });
  expect(screen.getByText("sam-binance-01")).toBeInTheDocument();
  expect(screen.getByText(/saved profile — not connected/i)).toBeInTheDocument();
  expect(from).toHaveBeenCalledWith("atlas_user_broker_profiles");
});
