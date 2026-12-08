import { pnlFill, weights, type PositionView } from "./portfolio";

/** A type alias, not an interface, so it satisfies Recharts' indexable treemap data type. */
export type HeatCell = {
  name: string;
  size: number;
  pnl: number;
  fill: string;
  /** Percent of total positions value, one decimal. */
  weight: number;
};

/** Smallest size a cell may have, so a worthless position still appears. */
const MIN_SIZE = 0.01;

/** One treemap cell per position, in input order. */
export function toHeatCells(views: PositionView[]): HeatCell[] {
  const shares = weights(views);
  return views.map((v, i) => ({
    name: v.ticker,
    size: Math.max(v.market_value, MIN_SIZE),
    pnl: v.pnl_percent,
    fill: pnlFill(v.pnl_percent),
    weight: Number((shares[i] * 100).toFixed(1)),
  }));
}
