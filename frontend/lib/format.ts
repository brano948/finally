import type { TradeResult } from "./types";

export const money = (n: number) =>
  n.toLocaleString("en-US", { style: "currency", currency: "USD" });

/** Quantity with at most 4 decimals and no trailing zeros. */
export function formatQty(n: number): string {
  return n.toLocaleString("en-US", { maximumFractionDigits: 4 });
}

/** Fill line for a trade, for example "Bought 5 AAPL at $189.76.". */
export function tradeMessage(t: TradeResult): string {
  const verb = t.side === "buy" ? "Bought" : "Sold";
  return `${verb} ${formatQty(t.quantity)} ${t.ticker} at ${money(t.price)}.`;
}

export const pct = (n: number) => `${n >= 0 ? "+" : ""}${n.toFixed(2)}%`;

export const pnlColor = (n: number) => (n >= 0 ? "text-up" : "text-down");

/** Live total value: cash plus positions valued at the latest streamed prices. */
export function liveTotal(
  cash: number,
  positions: { ticker: string; quantity: number; current_price: number }[],
  prices: Record<string, { price: number }>,
): number {
  return (
    cash +
    positions.reduce(
      (sum, p) => sum + p.quantity * (prices[p.ticker]?.price ?? p.current_price),
      0,
    )
  );
}
