import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, expect, test, vi } from "vitest";
import Home from "@/app/page";

const api = vi.hoisted(() => ({
  watchlist: vi.fn(),
  portfolio: vi.fn(),
  history: vi.fn(),
  reset: vi.fn(),
  addTicker: vi.fn(),
  chatHistory: vi.fn(),
}));

vi.mock("@/lib/usePrices", () => ({
  usePrices: () => ({ prices: {}, history: {}, status: "connected", marketClosed: false }),
}));
vi.mock("@/lib/api", () => ({ api }));
vi.stubGlobal(
  "ResizeObserver",
  class {
    observe() {}
    unobserve() {}
    disconnect() {}
  },
);

const LOAD_COPY = "Could not load your portfolio.";
const RESET_COPY = "Could not reset your portfolio.";
const EMPTY_PORTFOLIO = { cash_balance: 10000, total_value: 10000, unrealized_pnl: 0, positions: [] };

beforeEach(() => {
  api.watchlist.mockReset().mockResolvedValue([]);
  api.portfolio.mockReset().mockResolvedValue(EMPTY_PORTFOLIO);
  api.history.mockReset().mockResolvedValue([]);
  api.reset.mockReset().mockResolvedValue({});
  api.addTicker.mockReset().mockResolvedValue({});
  api.chatHistory.mockReset().mockResolvedValue([]);
});

async function renderLoaded() {
  render(<Home />);
  await screen.findByRole("heading", { name: "Positions" });
  await waitFor(() => expect(api.portfolio).toHaveBeenCalled());
}

const clickReset = () => fireEvent.click(screen.getByRole("button", { name: "Reset portfolio" }));

test("a rejected watchlist request shows the load banner and Retry reloads it", async () => {
  api.watchlist.mockRejectedValueOnce(new Error("down"));
  render(<Home />);
  await screen.findByText(LOAD_COPY);
  fireEvent.click(screen.getByRole("button", { name: "Retry" }));
  await waitFor(() => expect(screen.queryByText(LOAD_COPY)).toBeNull());
  expect(api.watchlist).toHaveBeenCalledTimes(2);
});

test("a rejected portfolio request shows the load banner and Retry does not reset", async () => {
  api.portfolio.mockRejectedValueOnce(new Error("down"));
  render(<Home />);
  await screen.findByText(LOAD_COPY);
  fireEvent.click(screen.getByRole("button", { name: "Retry" }));
  await waitFor(() => expect(screen.queryByText(LOAD_COPY)).toBeNull());
  expect(api.reset).not.toHaveBeenCalled();
});

test("a failed reset shows the reset message, not the load message", async () => {
  await renderLoaded();
  api.reset.mockRejectedValueOnce(new Error("down"));
  clickReset();
  await screen.findByText(RESET_COPY);
  expect(screen.queryByText(LOAD_COPY)).toBeNull();
});

test("Retry on the reset message repeats the reset and clears the banner", async () => {
  await renderLoaded();
  api.reset.mockRejectedValueOnce(new Error("down"));
  clickReset();
  await screen.findByText(RESET_COPY);
  fireEvent.click(screen.getByRole("button", { name: "Retry" }));
  await waitFor(() => expect(screen.queryByText(RESET_COPY)).toBeNull());
  expect(api.reset).toHaveBeenCalledTimes(2);
  expect(screen.queryByText(LOAD_COPY)).toBeNull();
});

test("a successful reset shows no banner", async () => {
  await renderLoaded();
  clickReset();
  await waitFor(() => {
    expect(api.reset).toHaveBeenCalledTimes(1);
    expect(api.watchlist).toHaveBeenCalledTimes(2);
  });
  expect(screen.queryByText(LOAD_COPY)).toBeNull();
  expect(screen.queryByText(RESET_COPY)).toBeNull();
});

test("a second Reset click while a reset is in flight is ignored", async () => {
  await renderLoaded();
  api.reset.mockReturnValueOnce(new Promise(() => {}));
  clickReset();
  await waitFor(() =>
    expect((screen.getByRole("button", { name: "Reset portfolio" }) as HTMLButtonElement).disabled).toBe(true),
  );
  clickReset();
  expect(api.reset).toHaveBeenCalledTimes(1);
});

test("a successful action after a failed reset clears the reset message", async () => {
  await renderLoaded();
  api.reset.mockRejectedValueOnce(new Error("down"));
  clickReset();
  await screen.findByText(RESET_COPY);
  fireEvent.change(screen.getByLabelText("add ticker"), { target: { value: "PYPL" } });
  fireEvent.click(screen.getByRole("button", { name: "Add" }));
  await waitFor(() => expect(api.addTicker).toHaveBeenCalledWith("PYPL"));
  await waitFor(() => expect(screen.queryByText(RESET_COPY)).toBeNull());
});

test("the banner is an alert and Retry is a plain button", async () => {
  api.watchlist.mockRejectedValueOnce(new Error("down"));
  render(<Home />);
  const alert = await screen.findByRole("alert");
  expect(alert.textContent).toContain(LOAD_COPY);
  expect(screen.getByRole("button", { name: "Retry" }).getAttribute("type")).toBe("button");
});
