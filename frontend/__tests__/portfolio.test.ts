import { expect, test } from "vitest";
import { liveTotal } from "@/lib/format";
import { pnlFill, positionView, weights } from "@/lib/portfolio";
import type { Position } from "@/lib/types";

const position: Position = {
  ticker: "AAPL",
  quantity: 2,
  avg_cost: 100,
  current_price: 105,
  market_value: 210,
  unrealized_pnl: 10,
  pnl_percent: 5,
  pct_change: 0.05,
};

test("positionView uses the live price when given", () => {
  const v = positionView(position, 110);
  expect(v.current_price).toBe(110);
  expect(v.market_value).toBe(220);
  expect(v.unrealized_pnl).toBe(20);
});

test("positionView falls back to current_price when the live price is undefined", () => {
  const v = positionView(position, undefined);
  expect(v.current_price).toBe(105);
  expect(v.market_value).toBe(210);
});

test("positionView pnl_percent is (price / avg_cost - 1) * 100", () => {
  expect(positionView(position, 110).pnl_percent).toBeCloseTo(10, 9);
});

test("weights are market value over total, in input order", () => {
  expect(weights([{ market_value: 300 }, { market_value: 100 }])).toEqual([0.75, 0.25]);
});

test("weights sum to 1 within 1e-9", () => {
  const w = weights([{ market_value: 1 }, { market_value: 2 }, { market_value: 3.3 }]);
  expect(Math.abs(w.reduce((a, b) => a + b, 0) - 1)).toBeLessThan(1e-9);
});

test("weights of no positions is an empty array", () => {
  expect(weights([])).toEqual([]);
});

test("pnlFill at exactly 0 is green at alpha 0.2", () => {
  expect(pnlFill(0)).toBe("rgba(63,185,80,0.2)");
});

test("pnlFill at minus 10 percent is red at alpha 0.6", () => {
  expect(pnlFill(-10)).toBe("rgba(248,81,73,0.6)");
});

test("pnlFill alpha is capped at 0.6", () => {
  expect(pnlFill(25)).toBe("rgba(63,185,80,0.6)");
});

test("live total is cash plus positions at streamed prices", () => {
  const positions = [{ ticker: "AAPL", quantity: 2, current_price: 100 }];
  expect(liveTotal(1000, positions, { AAPL: { price: 110 } })).toBe(1220);
  expect(liveTotal(1000, positions, {})).toBe(1200);
});
