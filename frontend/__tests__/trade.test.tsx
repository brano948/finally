import { act, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, expect, test, vi } from "vitest";
import { TradeBar } from "@/components/TradeBar";
import { formatQty, tradeMessage } from "@/lib/format";
import type { TradeResult } from "@/lib/types";

const fill = (over: Partial<TradeResult> = {}): TradeResult => ({
  id: "t1", ticker: "AAPL", side: "buy", quantity: 5, price: 189.76, executed_at: "", ...over,
});

const message = () => screen.getByTestId("trade-message");
const qty = () => screen.getByLabelText("trade quantity") as HTMLInputElement;
const click = (name: string) => fireEvent.click(screen.getByRole("button", { name }));
const flush = () => act(async () => {});

beforeEach(() => vi.useFakeTimers());
afterEach(() => vi.useRealTimers());

function setup(onTrade: (t: string, q: number, s: "buy" | "sell") => Promise<TradeResult | string>) {
  render(<TradeBar selected="TSLA" onTrade={onTrade} />);
  fireEvent.change(qty(), { target: { value: "5" } });
}

test("formatQty trims to four decimals", () => {
  expect(formatQty(5)).toBe("5");
  expect(formatQty(0.5)).toBe("0.5");
  expect(formatQty(1.23456)).toBe("1.2346");
});

test("tradeMessage formats a buy and a sell", () => {
  expect(tradeMessage(fill())).toBe("Bought 5 AAPL at $189.76.");
  expect(tradeMessage(fill({ side: "sell", quantity: 0.5, ticker: "TSLA", price: 250 }))).toBe(
    "Sold 0.5 TSLA at $250.00.",
  );
});

test("a success shows the fill message for four seconds and clears the quantity", async () => {
  setup(async () => fill());
  click("Buy");
  await flush();
  expect(message().textContent).toBe("Bought 5 AAPL at $189.76.");
  expect(qty().value).toBe("");
  act(() => vi.advanceTimersByTime(4000));
  expect(message().textContent).toBe("");
});

test("a failure keeps the detail until the next submit", async () => {
  let resolve: (v: string) => void = () => {};
  const onTrade = vi
    .fn()
    .mockResolvedValueOnce("Not enough cash for this trade")
    .mockImplementationOnce(() => new Promise<string>((r) => (resolve = r)));
  setup(onTrade);
  click("Buy");
  await flush();
  act(() => vi.advanceTimersByTime(5000));
  expect(message().textContent).toBe("Not enough cash for this trade");
  click("Buy");
  expect(message().textContent).toBe("");
  resolve("later");
  await flush();
});

test("buttons are disabled while a trade is in flight", () => {
  const onTrade = vi.fn(() => new Promise<string>(() => {}));
  setup(onTrade);
  click("Buy");
  expect((screen.getByRole("button", { name: "Buy" }) as HTMLButtonElement).disabled).toBe(true);
  expect((screen.getByRole("button", { name: "Sell" }) as HTMLButtonElement).disabled).toBe(true);
  click("Buy");
  expect(onTrade).toHaveBeenCalledTimes(1);
});

test("a blank ticker trades the selected ticker", async () => {
  const onTrade = vi.fn(async () => fill());
  setup(onTrade);
  click("Sell");
  await flush();
  expect(onTrade).toHaveBeenCalledWith("TSLA", 5, "sell");
});

test("the message is a polite live region", () => {
  setup(async () => fill());
  expect(message().getAttribute("role")).toBe("status");
  expect(message().getAttribute("aria-live")).toBe("polite");
});
