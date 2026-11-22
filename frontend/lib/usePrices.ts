"use client";

import { useEffect, useState } from "react";
import type { Price } from "./types";

export type Status = "connected" | "reconnecting" | "disconnected";
export const MAX_POINTS = 120;
export const DOWN_AFTER_MS = 5000;
export const REOPEN_MS = 2000;

export type StatusEvent =
  | { kind: "open" }
  | { kind: "error"; closed: boolean }
  | { kind: "timeout" };

/** Pure connection-status transition for one EventSource event. */
export function nextStatus(current: Status, event: StatusEvent): Status {
  switch (event.kind) {
    case "open":
      return "connected";
    case "error":
      return event.closed ? "disconnected" : "reconnecting";
    case "timeout":
      return current === "reconnecting" ? "disconnected" : current;
  }
}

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
    let source: EventSource | undefined;
    let downTimer: ReturnType<typeof setTimeout> | undefined;
    let reopenTimer: ReturnType<typeof setTimeout> | undefined;
    const apply = (event: StatusEvent) => setStatus((s) => nextStatus(s, event));

    function open() {
      const es = new EventSource("/api/stream/prices");
      source = es;
      es.onopen = () => {
        clearTimeout(downTimer);
        clearTimeout(reopenTimer);
        apply({ kind: "open" });
      };
      es.onerror = () => {
        if (es.readyState === EventSource.CLOSED) {
          es.close();
          apply({ kind: "error", closed: true });
          reopenTimer = setTimeout(open, REOPEN_MS);
          return;
        }
        apply({ kind: "error", closed: false });
        if (downTimer === undefined) {
          downTimer = setTimeout(() => {
            downTimer = undefined;
            apply({ kind: "timeout" });
          }, DOWN_AFTER_MS);
        }
      };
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
    }

    open();
    return () => {
      clearTimeout(downTimer);
      clearTimeout(reopenTimer);
      source?.close();
    };
  }, []);

  return { prices, history, status, marketClosed };
}
