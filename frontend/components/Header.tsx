import { money } from "@/lib/format";
import type { Status } from "@/lib/usePrices";

const DOT: Record<Status, string> = {
  connected: "bg-up",
  reconnecting: "bg-accent",
  disconnected: "bg-down",
};

const show = (n: number | null) => (n === null ? "--" : money(n));

export function Header(props: {
  total: number | null;
  cash: number | null;
  status: Status;
  marketClosed?: boolean;
  resetting: boolean;
  onReset: () => void;
}) {
  return (
    <header className="flex flex-wrap items-center gap-x-6 gap-y-1 border-b border-line bg-panel px-4 py-2">
      <h1 className="text-xl font-semibold text-accent">FinAlly</h1>
      <div className="text-xs">
        <span className="text-muted">Total </span>
        <span data-testid="total-value" className="whitespace-nowrap font-mono text-xl font-semibold tabular-nums">
          {show(props.total)}
        </span>
      </div>
      <div className="text-xs">
        <span className="text-muted">Cash </span>
        <span data-testid="cash" className="whitespace-nowrap font-mono text-base font-semibold tabular-nums">
          {show(props.cash)}
        </span>
      </div>
      {props.marketClosed === true && <span className="text-xs text-accent">market closed</span>}
      <div className="ml-auto flex items-center gap-4">
        <button
          onClick={props.onReset}
          disabled={props.resetting}
          className="text-xs text-muted hover:text-down focus-visible:outline-2 focus-visible:outline-primary disabled:opacity-50 min-h-11 lg:min-h-0"
        >
          Reset portfolio
        </button>
        <span className="flex items-center gap-2 text-xs text-muted">
          <span data-testid="status-dot" title={props.status} className={`h-3 w-3 rounded-full ${DOT[props.status]}`} />
          {props.status}
        </span>
      </div>
    </header>
  );
}
