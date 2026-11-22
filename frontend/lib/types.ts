export interface Price {
  ticker: string;
  price: number;
  previous_price: number;
  baseline: number;
  daily_change_percent: number;
  direction: "up" | "down" | "flat";
  timestamp: number;
  change: number;
  change_percent: number;
}

export interface Position {
  ticker: string;
  quantity: number;
  avg_cost: number;
  current_price: number;
  market_value: number;
  unrealized_pnl: number;
  pnl_percent: number;
  /** Fraction of average cost, as sent by the backend. */
  pct_change: number;
}

export interface Portfolio {
  cash_balance: number;
  total_value: number;
  unrealized_pnl: number;
  positions: Position[];
}

export interface Snapshot {
  total_value: number;
  recorded_at: string;
}

export interface WatchItem {
  ticker: string;
  price: number | null;
  previous_price: number | null;
  timestamp: number | null;
  daily_change_percent: number | null;
  direction: "up" | "down" | "flat" | null;
}

export interface TradeResult {
  id: string;
  ticker: string;
  side: "buy" | "sell";
  quantity: number;
  price: number;
  executed_at: string;
}

export interface TradeAction {
  ticker: string;
  side: string;
  quantity: number;
  status: "executed" | "failed";
  error?: string | null;
}

export interface WatchAction {
  ticker: string;
  action: string;
  status: "executed" | "failed";
  error?: string | null;
}

export interface Actions {
  trades: TradeAction[];
  watchlist_changes: WatchAction[];
}

export interface ChatMessage {
  id?: string;
  role: "user" | "assistant";
  content: string;
  actions?: Actions | null;
}
