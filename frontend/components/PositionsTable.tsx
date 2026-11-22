import { money, pct, pnlColor } from "@/lib/format";
import type { Position } from "@/lib/types";
import { Panel } from "./Panel";

const HEADERS = ["Ticker", "Qty", "Avg cost", "Price", "P&L", "%"];

export function PositionsTable({ positions }: { positions: Position[] }) {
  return (
    <Panel title="Positions">
      <table className="w-full text-sm" data-testid="positions">
        <thead className="text-xs text-muted">
          <tr>
            {HEADERS.map((h, i) => (
              <th key={h} className={`px-2 py-1 ${i ? "text-right" : "text-left"}`}>
                {h}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {positions.map((p) => (
            <tr key={p.ticker} data-testid={`pos-${p.ticker}`} className="border-t border-line/50">
              <td className="px-2 py-1 font-semibold">{p.ticker}</td>
              <td className="px-2 py-1 text-right font-mono">{p.quantity}</td>
              <td className="px-2 py-1 text-right font-mono">{money(p.avg_cost)}</td>
              <td className="px-2 py-1 text-right font-mono">{money(p.current_price)}</td>
              <td className={`px-2 py-1 text-right font-mono ${pnlColor(p.unrealized_pnl)}`}>
                {money(p.unrealized_pnl)}
              </td>
              <td className={`px-2 py-1 text-right font-mono ${pnlColor(p.pnl_percent)}`}>
                {pct(p.pnl_percent)}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </Panel>
  );
}
