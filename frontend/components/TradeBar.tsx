"use client";

import { useState } from "react";

export function TradeBar({
  selected,
  onTrade,
}: {
  selected: string;
  onTrade: (ticker: string, quantity: number, side: "buy" | "sell") => Promise<string | null>;
}) {
  const [ticker, setTicker] = useState("");
  const [quantity, setQuantity] = useState("");
  const [message, setMessage] = useState("");

  async function submit(side: "buy" | "sell") {
    const error = await onTrade(ticker || selected, Number(quantity), side);
    setMessage(error ?? "");
  }

  return (
    <div className="flex items-center gap-2 border border-line bg-panel px-3 py-2">
      <input
        aria-label="trade ticker"
        value={ticker}
        onChange={(e) => setTicker(e.target.value)}
        placeholder={selected || "Ticker"}
        className="w-24 border border-line bg-bg px-2 py-1 text-sm uppercase"
      />
      <input
        aria-label="trade quantity"
        type="number"
        min="0"
        step="any"
        value={quantity}
        onChange={(e) => setQuantity(e.target.value)}
        placeholder="Qty"
        className="w-24 border border-line bg-bg px-2 py-1 text-sm"
      />
      <button onClick={() => submit("buy")} className="bg-submit px-4 py-1 text-sm">
        Buy
      </button>
      <button
        onClick={() => submit("sell")}
        className="border border-line px-4 py-1 text-sm hover:bg-white/5"
      >
        Sell
      </button>
      <span data-testid="trade-message" className="text-xs text-down">
        {message}
      </span>
    </div>
  );
}
