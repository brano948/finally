import { act, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { Watchlist } from "@/components/Watchlist";
import { flashClass } from "@/lib/useFlash";
import type { PriceUpdate } from "@/lib/types";

const upd = (price: number): PriceUpdate => ({
  ticker: "AAPL", price, previous_price: price, baseline: 100, timestamp: 0,
  change: 0, change_percent: 0, daily_change_percent: 1, direction: "flat",
});

describe("flashClass", () => {
  it("returns direction class only on change", () => {
    expect(flashClass(undefined, 5)).toBe("");
    expect(flashClass(5, 5)).toBe("");
    expect(flashClass(5, 6)).toBe("flash-up");
    expect(flashClass(6, 5)).toBe("flash-down");
  });
});

describe("Watchlist price flash", () => {
  const props = { tickers: ["AAPL"], history: {}, selected: "AAPL", onSelect: () => {} };

  it("flashes green on uptick, red on downtick, then clears", () => {
    vi.useFakeTimers();
    const { rerender } = render(<Watchlist {...props} onChanged={() => {}} prices={{ AAPL: upd(100) }} />);
    const cell = screen.getByTestId("price-AAPL");
    expect(cell).not.toHaveClass("flash-up");

    rerender(<Watchlist {...props} onChanged={() => {}} prices={{ AAPL: upd(101) }} />);
    expect(cell).toHaveClass("flash-up");
    act(() => { vi.advanceTimersByTime(200); });
    expect(cell).not.toHaveClass("flash-up");

    rerender(<Watchlist {...props} onChanged={() => {}} prices={{ AAPL: upd(99) }} />);
    expect(cell).toHaveClass("flash-down");
    vi.useRealTimers();
  });
});
