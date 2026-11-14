"use client";
import { useState } from "react";
import { api } from "@/lib/api";

export function TradeBar({ selected, onTraded }: { selected: string; onTraded: () => void }) {
  const [ticker, setTicker] = useState("");
  const [quantity, setQuantity] = useState("");
  const [error, setError] = useState("");

  async function trade(side: "buy" | "sell") {
    try {
      await api("/api/portfolio/trade", {
        method: "POST",
        body: { ticker: ticker || selected, quantity: Number(quantity), side },
      });
      setError("");
      onTraded();
    } catch (e) {
      setError((e as Error).message);
    }
  }

  const field = "min-w-0 rounded border border-line bg-bg px-2 py-1.5";
  return (
    <section className="rounded border border-line bg-panel p-2">
      <div className="flex flex-wrap items-center gap-2">
        <input data-testid="trade-ticker" value={ticker} onChange={(e) => setTicker(e.target.value)}
          placeholder={selected || "Ticker"} maxLength={5} className={`${field} w-24 uppercase`} />
        <input data-testid="trade-quantity" value={quantity} onChange={(e) => setQuantity(e.target.value)}
          placeholder="Quantity" inputMode="decimal" className={`${field} w-28`} />
        <button data-testid="trade-buy" onClick={() => trade("buy")} className="rounded bg-submit px-4 py-1.5 font-semibold">Buy</button>
        <button data-testid="trade-sell" onClick={() => trade("sell")} className="rounded border border-submit px-4 py-1.5 font-semibold">Sell</button>
      </div>
      {error && <div data-testid="trade-error" className="mt-1 text-xs text-down">{error}</div>}
    </section>
  );
}
