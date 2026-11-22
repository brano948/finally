import { money } from "@/lib/format";
import type { Status } from "@/lib/usePrices";

const DOT: Record<Status, string> = {
  connected: "bg-up",
  reconnecting: "bg-accent",
  disconnected: "bg-down",
};

export function Header(props: {
  total: number;
  cash: number;
  status: Status;
  marketClosed: boolean;
  onReset: () => void;
}) {
  return (
    <header className="flex items-center gap-6 border-b border-line bg-panel px-4 py-2">
      <h1 className="text-lg font-bold text-accent">FinAlly</h1>
      <div className="text-sm">
        <span className="text-muted">Total </span>
        <span data-testid="total-value" className="font-mono text-base">{money(props.total)}</span>
      </div>
      <div className="text-sm">
        <span className="text-muted">Cash </span>
        <span data-testid="cash" className="font-mono text-base">{money(props.cash)}</span>
      </div>
      {props.marketClosed && <span className="text-xs text-accent">market closed</span>}
      <div className="ml-auto flex items-center gap-4">
        <button onClick={props.onReset} className="text-xs text-muted hover:text-fg">
          Reset portfolio
        </button>
        <span className="flex items-center gap-2 text-xs text-muted">
          <span data-testid="status-dot" title={props.status} className={`h-2.5 w-2.5 rounded-full ${DOT[props.status]}`} />
          {props.status}
        </span>
      </div>
    </header>
  );
}
