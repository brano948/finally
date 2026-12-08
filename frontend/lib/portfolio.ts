import type { Position } from "./types";

export interface PositionView extends Position {
  pnl_percent: number;
}

/** Position valued at the live price when given, else the REST current_price. */
export function positionView(position: Position, livePrice: number | undefined): PositionView {
  const price = typeof livePrice === "number" ? livePrice : position.current_price;
  return {
    ...position,
    current_price: price,
    market_value: position.quantity * price,
    unrealized_pnl: position.quantity * (price - position.avg_cost),
    pnl_percent: (price / position.avg_cost - 1) * 100,
  };
}

/** Each view's share of the total market value, in input order. */
export function weights(views: { market_value: number }[]): number[] {
  const total = views.reduce((sum, v) => sum + v.market_value, 0);
  return views.map((v) => v.market_value / total);
}

/** Heatmap fill: green for P&L at or above zero, red below; opacity grows with |P&L|. */
export function pnlFill(pnlPercent: number): string {
  const strength = Math.min(Math.abs(pnlPercent) / 10, 1);
  const alpha = Math.round((0.2 + 0.4 * strength) * 100) / 100;
  return pnlPercent >= 0
    ? `rgba(63,185,80,${alpha})`
    : `rgba(248,81,73,${alpha})`;
}
