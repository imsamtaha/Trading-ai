import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, expect, it, vi } from "vitest";
import { BrokerAccountProfiles } from "@/features/execution/broker-account-profiles";

const { from } = vi.hoisted(() => ({ from: vi.fn() }));
vi.mock("@/utils/supabase/client", () => ({ createClient: () => ({ from }) }));

beforeEach(() => {
  from.mockReset();
  from.mockReturnValue({
    select: () => ({ order: async () => ({ data: [], error: null }) }),
    insert: (row: unknown) => ({ select: () => ({ single: async () => ({ data: { id: "profile-1", ...(row as object) }, error: null }) }) }),
  });
});

it("saves multiple broker account labels and lets the user select a saved profile", async () => {
  render(<BrokerAccountProfiles language="en" />);
  await screen.findByLabelText("Broker account profile");
  fireEvent.change(screen.getByLabelText("Broker"), { target: { value: "binance_usdm_futures" } });
  fireEvent.change(screen.getByLabelText("Profile name"), { target: { value: "Binance Main" } });
  fireEvent.change(screen.getByLabelText("Account username or ID"), { target: { value: "sam-binance-01" } });
  fireEvent.click(screen.getByRole("button", { name: "Save profile" }));
  await waitFor(() => expect(from).toHaveBeenCalledWith("atlas_user_broker_profiles"));
  expect(await screen.findByText("Profile saved — broker not connected.")).toBeInTheDocument();
  expect(screen.getByText(/saved profile — not connected/i)).toBeInTheDocument();
});
