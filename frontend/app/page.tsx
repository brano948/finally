"use client";

import { useCallback, useEffect, useState } from "react";
import { ChatPanel } from "@/components/ChatPanel";
import { Header } from "@/components/Header";
import { Heatmap } from "@/components/Heatmap";
import { MainChart } from "@/components/MainChart";
import { PnlChart } from "@/components/PnlChart";
import { PositionsTable } from "@/components/PositionsTable";
import { TradeBar } from "@/components/TradeBar";
import { Watchlist } from "@/components/Watchlist";
import { api } from "@/lib/api";
import { liveTotal } from "@/lib/format";
import type { Portfolio, Snapshot } from "@/lib/types";
import { usePrices } from "@/lib/usePrices";

const EMPTY: Portfolio = { cash_balance: 0, total_value: 0, unrealized_pnl: 0, positions: [] };

export default function Home() {
  const { prices, history, status, marketClosed } = usePrices();
  const [tickers, setTickers] = useState<string[]>([]);
  const [portfolio, setPortfolio] = useState<Portfolio>(EMPTY);
  const [snapshots, setSnapshots] = useState<Snapshot[]>([]);
  const [selected, setSelected] = useState("AAPL");

  const refresh = useCallback(async () => {
    const [w, p, h] = await Promise.all([api.watchlist(), api.portfolio(), api.history()]);
    setTickers(w.map((i) => i.ticker));
    setPortfolio(p);
    setSnapshots(h);
  }, []);

  useEffect(() => {
    // state is set after the fetch resolves, not synchronously
    // eslint-disable-next-line react-hooks/set-state-in-effect
    refresh();
    const timer = setInterval(() => api.history().then(setSnapshots), 30000);
    return () => clearInterval(timer);
  }, [refresh]);

  const positions = portfolio.positions.map((p) => {
    const price = prices[p.ticker]?.price ?? p.current_price;
    const pnl = p.quantity * (price - p.avg_cost);
    return {
      ...p,
      current_price: price,
      market_value: p.quantity * price,
      unrealized_pnl: pnl,
      pnl_percent: (price / p.avg_cost - 1) * 100,
    };
  });
  const total = liveTotal(portfolio.cash_balance, portfolio.positions, prices);

  async function trade(ticker: string, quantity: number, side: "buy" | "sell") {
    try {
      await api.trade(ticker, quantity, side);
      await refresh();
      return null;
    } catch (e) {
      return (e as Error).message;
    }
  }

  async function addTicker(ticker: string) {
    try {
      await api.addTicker(ticker);
      await refresh();
    } catch {
      // invalid or duplicate tickers are ignored; the list is unchanged
    }
  }

  async function removeTicker(ticker: string) {
    await api.removeTicker(ticker);
    await refresh();
  }

  async function reset() {
    await api.reset();
    setSelected("AAPL");
    await refresh();
  }

  return (
    <div className="flex h-full flex-col">
      <Header
        total={total}
        cash={portfolio.cash_balance}
        status={status}
        marketClosed={marketClosed}
        onReset={reset}
      />
      <main className="grid min-h-0 flex-1 grid-cols-[minmax(320px,1fr)_2fr_minmax(280px,1fr)] gap-1 p-1">
        <Watchlist
          tickers={tickers}
          prices={prices}
          history={history}
          selected={selected}
          onSelect={setSelected}
          onAdd={addTicker}
          onRemove={removeTicker}
        />
        <div className="grid min-h-0 grid-rows-[2fr_1.2fr_auto_1fr] gap-1">
          <MainChart ticker={selected} data={history[selected] ?? []} />
          <div className="grid min-h-0 grid-cols-2 gap-1">
            <Heatmap positions={positions} />
            <PnlChart snapshots={snapshots} />
          </div>
          <TradeBar selected={selected} onTrade={trade} />
          <PositionsTable positions={positions} />
        </div>
        <ChatPanel onActions={refresh} />
      </main>
    </div>
  );
}
