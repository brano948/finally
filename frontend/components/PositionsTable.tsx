import { toPositionRows, type Tone } from "@/lib/positions";
import type { PositionView } from "@/lib/portfolio";
import { Panel } from "./Panel";

const TONE_CLASS: Record<Tone, string> = {
  up: "text-up",
  down: "text-down",
  flat: "text-muted",
};

const NUM = "whitespace-nowrap px-2 py-1 text-right font-mono";
const HEAD = "sticky top-0 bg-panel px-2 py-1 font-normal";

export function PositionsTable({
  positions,
  onSelect,
}: {
  positions: PositionView[];
  onSelect: (ticker: string) => void;
}) {
  const rows = toPositionRows(positions);
  if (rows.length === 0) {
    return (
      <Panel title="Positions">
        <div className="p-3">
          <p className="text-base font-semibold">No positions yet</p>
          <p className="text-sm text-muted">Buy a ticker with the trade bar and it appears here.</p>
        </div>
      </Panel>
    );
  }
  return (
    <Panel title="Positions">
      <table className="w-full text-sm" data-testid="positions">
        <thead className="text-xs text-muted">
          <tr>
            <th scope="col" className={`${HEAD} text-left`}>Ticker</th>
            <th scope="col" className={`${HEAD} text-right`}>Qty</th>
            <th scope="col" className={`${HEAD} text-right`}>Avg cost</th>
            <th scope="col" className={`${HEAD} text-right`}>Price</th>
            <th scope="col" className={`${HEAD} text-right`}>P&amp;L</th>
            <th scope="col" className={`${HEAD} text-right`}>%</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((r) => (
            <tr
              key={r.ticker}
              data-testid={`pos-${r.ticker}`}
              onClick={() => onSelect(r.ticker)}
              className="cursor-pointer border-t border-line/50 hover:bg-white/5"
            >
              <td className="px-2 py-1 font-semibold">{r.ticker}</td>
              <td className={NUM}>{r.qty}</td>
              <td className={NUM}>{r.avgCost}</td>
              <td className={NUM}>{r.price}</td>
              <td className={`${NUM} ${TONE_CLASS[r.tone]}`}>{r.pnl}</td>
              <td className={`${NUM} ${TONE_CLASS[r.tone]}`}>{r.pctText}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </Panel>
  );
}
