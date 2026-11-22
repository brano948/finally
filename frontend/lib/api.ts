import type {
  ChatMessage,
  Actions,
  Portfolio,
  Snapshot,
  TradeResult,
  WatchItem,
} from "./types";

export const NETWORK_COPY = "Could not reach the server. Check that FinAlly is running, then try again.";
export const MARKET_COPY = "Market data is unavailable right now. Try again in a moment.";
export const SERVER_COPY =
  "Something went wrong on the server. Try again; if it keeps happening, restart FinAlly.";

/** User-facing error text: server detail for 400 and 404, fixed copy for 502 and 500. */
export function errorMessage(
  status: number,
  body: { error?: string; detail?: string },
): string {
  if ((status === 400 || status === 404) && body.detail) return body.detail;
  if (status === 502) return MARKET_COPY;
  if (status === 500) return SERVER_COPY;
  return body.detail ?? body.error ?? `HTTP ${status}`;
}

/** Fetch JSON from the same-origin API; throws Error with user-facing copy on failure. */
async function call<T>(path: string, init?: RequestInit): Promise<T> {
  let res: Response;
  try {
    res = await fetch(path, {
      ...init,
      headers: { "Content-Type": "application/json" },
    });
  } catch {
    throw new Error(NETWORK_COPY);
  }
  const body = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(errorMessage(res.status, body));
  return body as T;
}

const post = (body: unknown): RequestInit => ({ method: "POST", body: JSON.stringify(body) });

export const api = {
  portfolio: () => call<Portfolio>("/api/portfolio"),
  history: () => call<Snapshot[]>("/api/portfolio/history"),
  watchlist: () => call<WatchItem[]>("/api/watchlist"),
  trade: (ticker: string, quantity: number, side: "buy" | "sell") =>
    call<TradeResult>("/api/portfolio/trade", post({ ticker, quantity, side })),
  addTicker: (ticker: string) => call("/api/watchlist", post({ ticker })),
  removeTicker: (ticker: string) =>
    call(`/api/watchlist/${encodeURIComponent(ticker)}`, { method: "DELETE" }),
  reset: () => call("/api/portfolio/reset", { method: "POST" }),
  chatHistory: () => call<ChatMessage[]>("/api/chat"),
  chat: (message: string) =>
    call<{ message: string; actions: Actions }>("/api/chat", post({ message })),
};
