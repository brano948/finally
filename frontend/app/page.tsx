"use client";

import { useCallback, useEffect, useState } from "react";
import { ChatPanel } from "@/components/ChatPanel";
import { Header } from "@/components/Header";
import { Heatmap } from "@/components/Heatmap";
import { LoadBanner } from "@/components/LoadBanner";
import { MainChart } from "@/components/MainChart";
import { PnlChart } from "@/components/PnlChart";
import { PositionsTable } from "@/components/PositionsTable";
import { TradeBar } from "@/components/TradeBar";
import { Watchlist } from "@/components/Watchlist";
import { api } from "@/lib/api";
import { liveTotal } from "@/lib/format";
import { positionView } from "@/lib/portfolio";
import { nextSelection } from "@/lib/selection";
import type { Portfolio, Snapshot } from "@/lib/types";
import { usePrices } from "@/lib/usePrices";

const RESET_ERROR = "Could not reset your portfolio.";

export default function Home() {
  const { prices, history, status, marketClosed } = usePrices();
  const [tickers, setTickers] = useState<string[]>([]);
  const [portfolio, setPortfolio] = useState<Portfolio | null>(null);
  const [snapshots, setSnapshots] = useState<Snapshot[]>([]);
  const [selected, setSelected] = useState<string | null>("AAPL");
  const [watchLoading, setWatchLoading] = useState(true);
  const [loadError, setLoadError] = useState(false);
  const [resetting, setResetting] = useState(false);
  const [resetFailed, setResetFailed] = useState(false);
  const [resetCount, setResetCount] = useState(0);
  const [resetKey, setResetKey] = useState(0);

  /** Each request settles on its own; resolves the fresh ticker list when the watchlist loaded. */
  const refresh = useCallback(async () => {
    const [w, p, h] = await Promise.allSettled([api.watchlist(), api.portfolio(), api.history()]);
    if (w.status === "fulfilled") setTickers(w.value.map((i) => i.ticker));
    setWatchLoading(false);
    if (p.status === "fulfilled") setPortfolio(p.value);
    setLoadError(p.status === "rejected" || w.status === "rejected");
    if (h.status === "fulfilled") setSnapshots(h.value);
    return w.status === "fulfilled" ? w.value.map((i) => i.ticker) : null;
  }, []);

  useEffect(() => {
    // state is set after the fetch resolves, not synchronously
    // eslint-disable-next-line react-hooks/set-state-in-effect
    refresh();
    const timer = setInterval(() => api.history().then(setSnapshots).catch(() => {}), 30000);
    return () => clearInterval(timer);
  }, [refresh]);

  const positions = (portfolio?.positions ?? []).map((p) => positionView(p, prices[p.ticker]?.price));
  const total = portfolio ? liveTotal(portfolio.cash_balance, portfolio.positions, prices) : null;

  async function trade(ticker: string, quantity: number, side: "buy" | "sell") {
    try {
      const result = await api.trade(ticker, quantity, side);
      setResetFailed(false);
      await refresh();
      return result;
    } catch (e) {
      return (e as Error).message;
    }
  }

  async function addTicker(ticker: string): Promise<string | void> {
    try {
      await api.addTicker(ticker);
      setResetFailed(false);
      await refresh();
    } catch (e) {
      return (e as Error).message;
    }
  }

  async function removeTicker(ticker: string): Promise<string | void> {
    try {
      await api.removeTicker(ticker);
      setResetFailed(false);
      const list = await refresh();
      setSelected((current) => nextSelection(list ?? tickers.filter((t) => t !== ticker), ticker, current));
    } catch (e) {
      return (e as Error).message;
    }
  }

  async function reset() {
    if (resetting) return;
    setResetting(true);
    setResetFailed(false);
    try {
      await api.reset();
      await refresh();
      setSelected("AAPL");
      setResetCount((n) => n + 1);
      setResetKey((n) => n + 1);
    } catch {
      setResetFailed(true);
    } finally {
      setResetting(false);
    }
  }

  return (
    <div className="flex h-full flex-col">
      <Header
        total={total}
        cash={portfolio?.cash_balance ?? null}
        status={status}
        marketClosed={marketClosed}
        resetting={resetting}
        onReset={reset}
      />
      {resetFailed ? (
        <LoadBanner message={RESET_ERROR} onRetry={reset} />
      ) : (
        loadError && <LoadBanner onRetry={refresh} />
      )}
      <div className="flex flex-1 flex-col xl:min-h-0 xl:flex-row">
      <main className="grid min-h-0 flex-1 grid-cols-[minmax(0,1fr)] gap-1 p-1 max-xl:min-h-[720px] lg:grid-cols-[minmax(320px,380px)_1fr] xl:min-w-0">
        <Watchlist
          tickers={tickers}
          prices={prices}
          history={history}
          selected={selected ?? ""}
          loading={watchLoading}
          onSelect={setSelected}
          onAdd={addTicker}
          onRemove={removeTicker}
        />
        <div className="contents lg:grid lg:min-h-0 lg:grid-rows-[2fr_1.2fr_1fr_auto] lg:gap-1">
          <MainChart ticker={selected ?? ""} data={history[selected ?? ""] ?? []} />
          <div className="grid min-h-0 grid-cols-1 gap-1 md:grid-cols-2">
            <Heatmap positions={positions} />
            <PnlChart snapshots={snapshots} />
          </div>
          <PositionsTable positions={positions} onSelect={setSelected} />
          <TradeBar key={resetCount} selected={selected ?? ""} onTrade={trade} />
        </div>
      </main>
        <div className="h-[360px] shrink-0 p-1 xl:h-auto xl:w-80 xl:shrink-0">
          <ChatPanel resetKey={resetKey} onReply={refresh} />
        </div>
      </div>
    </div>
  );
}
