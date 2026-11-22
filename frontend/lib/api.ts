import type { ChatMessage, Actions, Portfolio, Snapshot, WatchItem } from "./types";

/** Fetch JSON from the same-origin API; throws Error(detail) on an error body. */
async function call<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(path, {
    ...init,
    headers: { "Content-Type": "application/json" },
  });
  const body = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(body.detail ?? body.error ?? `HTTP ${res.status}`);
  return body as T;
}

const post = (body: unknown): RequestInit => ({ method: "POST", body: JSON.stringify(body) });

export const api = {
  portfolio: () => call<Portfolio>("/api/portfolio"),
  history: () => call<Snapshot[]>("/api/portfolio/history"),
  watchlist: () => call<WatchItem[]>("/api/watchlist"),
  trade: (ticker: string, quantity: number, side: "buy" | "sell") =>
    call("/api/portfolio/trade", post({ ticker, quantity, side })),
  addTicker: (ticker: string) => call("/api/watchlist", post({ ticker })),
  removeTicker: (ticker: string) =>
    call(`/api/watchlist/${encodeURIComponent(ticker)}`, { method: "DELETE" }),
  reset: () => call("/api/portfolio/reset", { method: "POST" }),
  chatHistory: () => call<ChatMessage[]>("/api/chat"),
  chat: (message: string) =>
    call<{ message: string; actions: Actions }>("/api/chat", post({ message })),
};
