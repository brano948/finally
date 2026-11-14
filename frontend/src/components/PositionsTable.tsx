import { formatMoney, formatPercent, positionView } from "@/lib/portfolio";
import type { Position } from "@/lib/types";

export function PositionsTable({ positions }: { positions: Position[] }) {
  return (
    <section data-testid="positions-table" className="overflow-x-auto rounded border border-line bg-panel">
      <h2 className="border-b border-line px-3 py-1.5 text-xs font-semibold uppercase text-muted">Positions</h2>
      <table className="w-full">
        <thead>
          <tr className="text-left text-[10px] uppercase text-muted">
            {["Ticker", "Qty", "Avg cost", "Price", "P&L", "%"].map((h) => (
              <th key={h} className={`px-3 py-1 ${h === "Ticker" ? "" : "text-right"}`}>{h}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {positions.map(positionView).map((p) => {
            const color = p.pnl >= 0 ? "text-up" : "text-down";
            return (
              <tr key={p.ticker} data-testid={`position-row-${p.ticker}`} className="border-t border-line/50">
                <td className="px-3 py-1 font-semibold text-primary">{p.ticker}</td>
                <td data-testid={`position-qty-${p.ticker}`} className="num px-3 py-1 text-right">{p.quantity}</td>
                <td data-testid={`position-avgcost-${p.ticker}`} className="num px-3 py-1 text-right">{p.avg_cost.toFixed(2)}</td>
                <td data-testid={`position-price-${p.ticker}`} className="num px-3 py-1 text-right">{p.current_price.toFixed(2)}</td>
                <td data-testid={`position-pnl-${p.ticker}`} className={`num px-3 py-1 text-right ${color}`}>{formatMoney(p.pnl)}</td>
                <td data-testid={`position-pnlpct-${p.ticker}`} className={`num px-3 py-1 text-right ${color}`}>{formatPercent(p.pnl_percent)}</td>
              </tr>
            );
          })}
          {positions.length === 0 && (
            <tr><td colSpan={6} className="px-3 py-3 text-center text-muted">No positions</td></tr>
          )}
        </tbody>
      </table>
    </section>
  );
}
