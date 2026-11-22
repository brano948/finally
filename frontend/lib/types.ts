export interface Price {
  ticker: string;
  price: number;
  previous_price: number;
  baseline: number;
  daily_change_percent: number;
  direction: "up" | "down" | "flat";
}

export interface Position {
  ticker: string;
  quantity: number;
  avg_cost: number;
  current_price: number;
  market_value: number;
  unrealized_pnl: number;
  pnl_percent: number;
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
