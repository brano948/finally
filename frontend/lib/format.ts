export const money = (n: number) =>
  n.toLocaleString("en-US", { style: "currency", currency: "USD" });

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
