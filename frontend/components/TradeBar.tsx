"use client";

import { useEffect, useRef, useState } from "react";
import { tradeMessage } from "@/lib/format";
import type { TradeResult } from "@/lib/types";

export const MESSAGE_MS = 4000;

type Message = { text: string; tone: "up" | "down" } | null;
type Side = "buy" | "sell";

export function TradeBar({
  selected,
  onTrade,
}: {
  selected: string;
  onTrade: (ticker: string, quantity: number, side: Side) => Promise<TradeResult | string>;
}) {
  const [ticker, setTicker] = useState("");
  const [quantity, setQuantity] = useState("");
  const [pending, setPending] = useState(false);
  const [message, setMessage] = useState<Message>(null);
  const timer = useRef<ReturnType<typeof setTimeout>>(undefined);

  useEffect(() => () => clearTimeout(timer.current), []);

  async function submit(side: Side) {
    if (pending) return;
    clearTimeout(timer.current);
    setMessage(null);
    setPending(true);
    try {
      const result = await onTrade((ticker.trim().toUpperCase() || selected), Number(quantity), side);
      if (typeof result === "string") {
        setMessage({ text: result, tone: "down" });
      } else {
        setMessage({ text: tradeMessage(result), tone: "up" });
        setQuantity("");
        timer.current = setTimeout(() => setMessage(null), MESSAGE_MS);
      }
    } finally {
      setPending(false);
    }
  }

  const control = "h-8 min-h-11 px-4 text-sm lg:min-h-0 focus-visible:outline-2 focus-visible:outline-primary disabled:opacity-50";

  return (
    <div className="flex flex-wrap items-center gap-2 border border-line bg-panel px-4 py-2">
      <input
        aria-label="trade ticker"
        value={ticker}
        onChange={(e) => setTicker(e.target.value)}
        placeholder={selected || "Ticker"}
        className="h-8 w-24 border border-line bg-bg px-2 text-sm uppercase focus-visible:outline-2 focus-visible:outline-primary"
      />
      <input
        aria-label="trade quantity"
        type="number"
        min="0"
        step="any"
        value={quantity}
        onChange={(e) => setQuantity(e.target.value)}
        placeholder="Qty"
        className="h-8 w-24 border border-line bg-bg px-2 text-sm focus-visible:outline-2 focus-visible:outline-primary"
      />
      <button disabled={pending} onClick={() => submit("buy")} className={`${control} bg-submit`}>
        Buy
      </button>
      <button
        disabled={pending}
        onClick={() => submit("sell")}
        className={`${control} border border-line hover:bg-white/5`}
      >
        Sell
      </button>
      <span
        data-testid="trade-message"
        role="status"
        aria-live="polite"
        className={`text-xs ${message?.tone === "down" ? "text-down" : "text-up"}`}
      >
        {message?.text ?? ""}
      </span>
    </div>
  );
}
