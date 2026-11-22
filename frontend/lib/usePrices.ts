"use client";

import { useEffect, useState } from "react";
import type { Price } from "./types";

export type Status = "connected" | "reconnecting" | "disconnected";
export const MAX_POINTS = 120;

/** Append a price to a ticker's series, keeping the last MAX_POINTS. */
export function appendPoint(series: number[] | undefined, price: number): number[] {
  const next = [...(series ?? []), price];
  return next.length > MAX_POINTS ? next.slice(-MAX_POINTS) : next;
}

/** Subscribe to the SSE price stream; accumulate sparkline history. */
export function usePrices() {
  const [prices, setPrices] = useState<Record<string, Price>>({});
  const [history, setHistory] = useState<Record<string, number[]>>({});
  const [status, setStatus] = useState<Status>("reconnecting");
  const [marketClosed, setMarketClosed] = useState(false);

  useEffect(() => {
    const es = new EventSource("/api/stream/prices");
    es.onopen = () => setStatus("connected");
    es.onerror = () =>
      setStatus(es.readyState === EventSource.CLOSED ? "disconnected" : "reconnecting");
    es.onmessage = (e) => {
      const data = JSON.parse(e.data);
      setPrices(data.prices);
      setMarketClosed(data.market_closed);
      setHistory((h) => {
        const next = { ...h };
        for (const [t, p] of Object.entries<Price>(data.prices)) {
          next[t] = appendPoint(h[t], p.price);
        }
        return next;
      });
    };
    return () => es.close();
  }, []);

  return { prices, history, status, marketClosed };
}
