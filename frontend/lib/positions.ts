import { formatQty, money, pct } from "./format";
import type { PositionView } from "./portfolio";

export type Tone = "up" | "down" | "flat";

export interface PositionRow {
  ticker: string;
  qty: string;
  avgCost: string;
  price: string;
  pnl: string;
  pctText: string;
  tone: Tone;
}

/** Money with an explicit sign, for example +$1.20 or -$0.15. */
function signedMoney(n: number): string {
  return `${n >= 0 ? "+" : "-"}${money(Math.abs(n))}`;
}

function toneOf(pnl: number): Tone {
  if (pnl > 0) return "up";
  if (pnl < 0) return "down";
  return "flat";
}

/** One display row per position, in input order. */
export function toPositionRows(views: PositionView[]): PositionRow[] {
  return views.map((v) => ({
    ticker: v.ticker,
    qty: formatQty(v.quantity),
    avgCost: money(v.avg_cost),
    price: money(v.current_price),
    pnl: signedMoney(v.unrealized_pnl),
    pctText: pct(v.pnl_percent),
    tone: toneOf(v.unrealized_pnl),
  }));
}
