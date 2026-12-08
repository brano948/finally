import { expect, test } from "vitest";
import { formatQty } from "@/lib/format";
import { positionView } from "@/lib/portfolio";
import { toPositionRows } from "@/lib/positions";
import type { Position } from "@/lib/types";

const base: Position = {
  ticker: "AAPL",
  quantity: 2,
  avg_cost: 100,
  current_price: 100,
  market_value: 200,
  unrealized_pnl: 0,
  pct_change: 0,
};

const view = (ticker: string, price: number, quantity = 2) =>
  positionView({ ...base, ticker, quantity }, price);

test("rows keep input order and tone follows the sign", () => {
  const rows = toPositionRows([view("MSFT", 110), view("AAPL", 90)]);
  expect(rows.map((r) => r.ticker)).toEqual(["MSFT", "AAPL"]);
  expect(rows.map((r) => r.tone)).toEqual(["up", "down"]);
  expect(rows.map((r) => r.pnl)).toEqual(["+$20.00", "-$20.00"]);
  expect(rows.map((r) => r.pctText)).toEqual(["+10.00%", "-10.00%"]);
});

test("a zero P&L row is flat", () => {
  const [row] = toPositionRows([view("AAPL", 100)]);
  expect(row.tone).toBe("flat");
});

test("quantity uses formatQty", () => {
  const [row] = toPositionRows([view("AAPL", 100, 1.23456)]);
  expect(row.qty).toBe(formatQty(1.23456));
  expect(row.qty).toBe("1.2346");
});
