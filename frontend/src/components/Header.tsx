import { formatMoney } from "@/lib/portfolio";
import type { ConnectionStatus } from "@/lib/types";

const DOT: Record<ConnectionStatus, string> = {
  connected: "bg-up",
  reconnecting: "bg-accent",
  disconnected: "bg-down",
};

interface Props {
  total: number;
  cash: number;
  status: ConnectionStatus;
  marketClosed: boolean;
  onReset: () => void;
}

export function Header({ total, cash, status, marketClosed, onReset }: Props) {
  return (
    <header className="flex flex-wrap items-center gap-x-6 gap-y-1 border-b border-line bg-panel px-4 py-2">
      <h1 className="text-lg font-bold tracking-wide text-accent">
        Fin<span className="text-primary">Ally</span>
      </h1>
      <div className="flex gap-6">
        <div>
          <div className="text-[10px] uppercase text-muted">Total value</div>
          <div data-testid="header-total" className="num text-base font-semibold">{formatMoney(total)}</div>
        </div>
        <div>
          <div className="text-[10px] uppercase text-muted">Cash</div>
          <div data-testid="header-cash" className="num text-base">{formatMoney(cash)}</div>
        </div>
      </div>
      <div className="ml-auto flex items-center gap-3">
        {marketClosed && <span data-testid="market-closed" className="text-xs text-accent">market closed</span>}
        <button data-testid="reset-button" onClick={onReset} className="rounded border border-line px-2 py-1 text-xs text-muted hover:text-fg">Reset</button>
        <span className="flex items-center gap-2 text-xs text-muted">
          <span data-testid="connection-dot" data-status={status} className={`h-2.5 w-2.5 rounded-full ${DOT[status]}`} />
          {status}
        </span>
      </div>
    </header>
  );
}
