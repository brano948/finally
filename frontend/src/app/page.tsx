"use client";
import { useCallback, useEffect, useMemo, useState } from "react";
import { ChatPanel } from "@/components/ChatPanel";
import { Header } from "@/components/Header";
import { Heatmap } from "@/components/Heatmap";
import { MainChart } from "@/components/MainChart";
import { PnlChart } from "@/components/PnlChart";
import { PositionsTable } from "@/components/PositionsTable";
import { TradeBar } from "@/components/TradeBar";
import { Watchlist } from "@/components/Watchlist";
import { api } from "@/lib/api";
import { totalValue } from "@/lib/portfolio";
import { usePrices } from "@/lib/usePrices";
import type { Portfolio, Snapshot } from "@/lib/types";

const EMPTY: Portfolio = { cash_balance: 10000, total_value: 10000, unrealized_pnl: 0, positions: [] };

export default function Home() {
  const { prices, history, status, marketClosed } = usePrices();
  const [tickers, setTickers] = useState<string[]>([]);
  const [portfolio, setPortfolio] = useState<Portfolio>(EMPTY);
  const [snapshots, setSnapshots] = useState<Snapshot[]>([]);
  const [selected, setSelected] = useState("AAPL");

  const refresh = useCallback(async () => {
    const [w, p, h] = await Promise.all([
      api<{ ticker: string }[]>("/api/watchlist"),
      api<Portfolio>("/api/portfolio"),
      api<Snapshot[]>("/api/portfolio/history"),
    ]);
    setTickers(w.map((x) => x.ticker));
    setPortfolio(p);
    setSnapshots(h);
  }, []);
  const refreshQuiet = useCallback(() => void refresh().catch(() => {}), [refresh]);

  useEffect(() => {
    const first = setTimeout(refreshQuiet, 0);
    const id = setInterval(refreshQuiet, 30000);
    return () => { clearTimeout(first); clearInterval(id); };
  }, [refreshQuiet]);

  const positions = useMemo(
    () => portfolio.positions.map((p) => ({ ...p, current_price: prices[p.ticker]?.price ?? p.current_price })),
    [portfolio, prices],
  );
  const total = totalValue(portfolio.cash_balance, positions);

  async function reset() {
    await api("/api/portfolio/reset", { method: "POST" });
    setSelected("AAPL");
    refreshQuiet();
  }

  return (
    <div className="flex min-h-screen flex-col">
      <Header total={total} cash={portfolio.cash_balance} status={status} marketClosed={marketClosed} onReset={reset} />
      <main className="grid flex-1 gap-3 px-4 py-3 lg:grid-cols-[320px_1fr_340px]">
        <Watchlist tickers={tickers} prices={prices} history={history} selected={selected}
          onSelect={setSelected} onChanged={refreshQuiet} />
        <div className="flex min-w-0 flex-col gap-3">
          <MainChart ticker={selected} points={history[selected] ?? []} />
          <TradeBar selected={selected} onTraded={refreshQuiet} />
          <div className="grid gap-3 xl:grid-cols-2">
            <Heatmap positions={positions} />
            <PnlChart snapshots={snapshots} />
          </div>
          <PositionsTable positions={positions} />
        </div>
        <ChatPanel onActions={refreshQuiet} />
      </main>
    </div>
  );
}
