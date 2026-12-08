import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { expect, test, vi } from "vitest";
import Home from "@/app/page";
import { api } from "@/lib/api";

vi.mock("@/lib/usePrices", () => ({
  usePrices: () => ({ prices: {}, history: {}, status: "connected", marketClosed: false }),
}));
vi.mock("@/lib/api", () => ({
  api: {
    watchlist: async () => [],
    portfolio: async () => ({ cash_balance: 10000, total_value: 10000, positions: [] }),
    history: async () => [],
    chatHistory: vi.fn(async () => []),
    reset: vi.fn(async () => ({})),
  },
}));
vi.stubGlobal(
  "ResizeObserver",
  class {
    observe() {}
    unobserve() {}
    disconnect() {}
  },
);

test("the dashboard container is a two-column grid at lg", async () => {
  render(<Home />);
  await screen.findByRole("heading", { name: "Positions" });
  expect(screen.getByRole("main")).toHaveClass("lg:grid-cols-[minmax(320px,380px)_1fr]");
});

test("panels follow the stacking order in DOM order, trade bar last", async () => {
  render(<Home />);
  await screen.findByRole("heading", { name: "Positions" });
  const titles = screen.getAllByRole("heading", { level: 2 }).map((h) => h.textContent);
  expect(titles).toEqual([
    "Watchlist",
    "Chart - AAPL",
    "Portfolio heatmap",
    "Portfolio value",
    "Positions",
    "AI assistant",
  ]);
  const positions = screen.getByRole("heading", { name: "Positions" });
  const tradeBar = screen.getByLabelText("trade ticker");
  expect(positions.compareDocumentPosition(tradeBar) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
});

test("reset changes resetKey and reloads chat history", async () => {
  render(<Home />);
  await screen.findByRole("heading", { name: "Positions" });
  await waitFor(() => expect(api.chatHistory).toHaveBeenCalledTimes(1));
  fireEvent.click(screen.getByRole("button", { name: "Reset portfolio" }));
  await waitFor(() => expect(api.chatHistory).toHaveBeenCalledTimes(2));
  expect(api.reset).toHaveBeenCalledTimes(1);
});
