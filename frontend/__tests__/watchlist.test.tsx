import { act, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, expect, test, vi } from "vitest";
import { Watchlist } from "@/components/Watchlist";
import { liveTotal } from "@/lib/format";
import { pnlFill } from "@/components/Heatmap";
import { appendPoint, MAX_POINTS } from "@/lib/usePrices";
import type { Price } from "@/lib/types";

const price = (p: number): Price => ({
  ticker: "AAPL", price: p, previous_price: p, baseline: 100, daily_change_percent: 1, direction: "flat",
});

function view(p: number) {
  return (
    <Watchlist tickers={["AAPL"]} prices={{ AAPL: price(p) }} history={{}} selected="AAPL"
      onSelect={() => {}} onAdd={async () => {}} onRemove={() => {}} />
  );
}

beforeEach(() => vi.useFakeTimers());
afterEach(() => vi.useRealTimers());

test("price cell flashes green on uptick, red on downtick, then clears", () => {
  const { rerender } = render(view(100));
  const cell = () => screen.getByText(/^\$\d+\.00$/).closest("td")!;
  rerender(view(101));
  expect(cell()).toHaveClass("flash-up");
  act(() => { vi.advanceTimersByTime(100); });
  expect(cell()).not.toHaveClass("flash-up");
  rerender(view(99));
  expect(cell()).toHaveClass("flash-down");
});

test("live total is cash plus positions at streamed prices", () => {
  const positions = [{ ticker: "AAPL", quantity: 2, current_price: 100 }];
  expect(liveTotal(1000, positions, { AAPL: { price: 110 } })).toBe(1220);
  expect(liveTotal(1000, positions, {})).toBe(1200);
});

test("heatmap colour is green for profit and red for loss", () => {
  expect(pnlFill(5)).toContain("63,185,80");
  expect(pnlFill(-5)).toContain("248,81,73");
});

test("sparkline history is capped at 120 points", () => {
  let s: number[] | undefined;
  for (let i = 0; i < 150; i++) s = appendPoint(s, i);
  expect(s).toHaveLength(MAX_POINTS);
  expect(s![MAX_POINTS - 1]).toBe(149);
});
