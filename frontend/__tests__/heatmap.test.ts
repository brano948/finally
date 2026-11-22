import { expect, test } from "vitest";
import { toHeatCells } from "@/lib/heatmap";
import { positionView } from "@/lib/portfolio";
import type { Position } from "@/lib/types";

const base: Position = {
  ticker: "AAPL",
  quantity: 1,
  avg_cost: 100,
  current_price: 100,
  market_value: 100,
  unrealized_pnl: 0,
  pnl_percent: 0,
  pct_change: 0,
};

const view = (ticker: string, price: number, avgCost = 100) =>
  positionView({ ...base, ticker, avg_cost: avgCost }, price);

test("a single position fills the whole treemap", () => {
  const cells = toHeatCells([view("AAPL", 100)]);
  expect(cells).toHaveLength(1);
  expect(cells[0].weight).toBe(100.0);
});

test("weights round to one decimal and keep server order", () => {
  const cells = toHeatCells([view("MSFT", 100), view("AAPL", 100)]);
  expect(cells.map((c) => c.name)).toEqual(["MSFT", "AAPL"]);
  expect(cells.map((c) => c.weight)).toEqual([50.0, 50.0]);
  const thirds = toHeatCells([view("A", 100), view("B", 100), view("C", 100)]);
  expect(thirds.map((c) => c.weight)).toEqual([33.3, 33.3, 33.3]);
});

test("a position with zero market value keeps size 0.01", () => {
  const cells = toHeatCells([view("AAPL", 100), view("DEAD", 0)]);
  expect(cells[1].size).toBe(0.01);
  expect(cells[1].pnl).toBe(-100);
});

test("fill follows the pnl sign", () => {
  const [up, down] = toHeatCells([view("UP", 110), view("DOWN", 90)]);
  expect(up.fill).toMatch(/^rgba\(63,185,80,/);
  expect(down.fill).toMatch(/^rgba\(248,81,73,/);
});
