import { describe, expect, it } from "vitest";
import { positionView, totalValue } from "@/lib/portfolio";

const pos = { ticker: "AAPL", quantity: 10, avg_cost: 100, current_price: 110 };

describe("portfolio math", () => {
  it("computes unrealized P&L relative to avg cost", () => {
    const v = positionView(pos);
    expect(v.pnl).toBeCloseTo(100);
    expect(v.pnl_percent).toBeCloseTo(10);
    expect(v.market_value).toBeCloseTo(1100);
  });

  it("handles a loss", () => {
    const v = positionView({ ...pos, current_price: 90 });
    expect(v.pnl).toBeCloseTo(-100);
    expect(v.pnl_percent).toBeCloseTo(-10);
  });

  it("total value is cash plus positions", () => {
    expect(totalValue(500, [pos, { ...pos, ticker: "MSFT", quantity: 1, current_price: 50 }])).toBeCloseTo(1650);
    expect(totalValue(10000, [])).toBe(10000);
  });
});
