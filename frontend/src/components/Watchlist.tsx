"use client";
import { useState } from "react";
import { api } from "@/lib/api";
import { formatPercent } from "@/lib/portfolio";
import { useFlash } from "@/lib/useFlash";
import type { PriceUpdate } from "@/lib/types";
import { Sparkline } from "./Sparkline";

interface Props {
  tickers: string[];
  prices: Record<string, PriceUpdate>;
  history: Record<string, number[]>;
  selected: string;
  onSelect: (t: string) => void;
  onChanged: () => void;
}

function Row({ ticker, update, points, selected, onSelect, onRemove }: {
  ticker: string; update?: PriceUpdate; points: number[]; selected: boolean;
  onSelect: () => void; onRemove: () => void;
}) {
  const price = update?.price ?? 0;
  const flash = useFlash(price);
  const daily = update?.daily_change_percent ?? 0;
  return (
    <tr data-testid={`watchlist-row-${ticker}`} onClick={onSelect}
      className={`cursor-pointer border-b border-line/50 hover:bg-panel-2 ${selected ? "bg-panel-2" : ""}`}>
      <td className="px-3 py-1.5 font-semibold text-primary">{ticker}</td>
      <td className="px-1 py-1.5 text-right">
        <span data-testid={`price-${ticker}`} className={`price-cell num rounded px-1.5 py-0.5 ${flash}`}>
          {update ? price.toFixed(2) : "--"}
        </span>
      </td>
      <td data-testid={`change-${ticker}`} className={`num px-2 py-1.5 text-right ${daily >= 0 ? "text-up" : "text-down"}`}>
        {update ? formatPercent(daily) : "--"}
      </td>
      <td className="hidden px-2 py-1.5 sm:table-cell"><Sparkline ticker={ticker} points={points} up={daily >= 0} /></td>
      <td className="px-2 text-right">
        <button data-testid={`watchlist-remove-${ticker}`} aria-label={`Remove ${ticker}`}
          onClick={(e) => { e.stopPropagation(); onRemove(); }} className="text-muted hover:text-down">x</button>
      </td>
    </tr>
  );
}

export function Watchlist({ tickers, prices, history, selected, onSelect, onChanged }: Props) {
  const [input, setInput] = useState("");
  const [error, setError] = useState("");

  async function run(fn: () => Promise<unknown>): Promise<boolean> {
    try {
      await fn();
      setError("");
      onChanged();
      return true;
    } catch (e) {
      setError((e as Error).message);
      return false;
    }
  }

  async function add() {
    if (!input.trim()) return;
    if (await run(() => api("/api/watchlist", { method: "POST", body: { ticker: input } }))) setInput("");
  }

  return (
    <section data-testid="watchlist" className="rounded border border-line bg-panel">
      <h2 className="border-b border-line px-3 py-1.5 text-xs font-semibold uppercase text-muted">Watchlist</h2>
      <table className="w-full">
        <tbody>
          {tickers.map((t) => (
            <Row key={t} ticker={t} update={prices[t]} points={history[t] ?? []} selected={t === selected}
              onSelect={() => onSelect(t)}
              onRemove={() => run(() => api(`/api/watchlist/${t}`, { method: "DELETE" }))} />
          ))}
        </tbody>
      </table>
      <form className="flex gap-2 border-t border-line p-2" onSubmit={(e) => { e.preventDefault(); add(); }}>
        <input data-testid="watchlist-add-input" value={input} onChange={(e) => setInput(e.target.value)}
          placeholder="Add ticker" maxLength={5}
          className="min-w-0 flex-1 rounded border border-line bg-bg px-2 py-1 uppercase" />
        <button data-testid="watchlist-add-button" type="submit" className="rounded bg-submit px-3 py-1 font-semibold">Add</button>
      </form>
      {error && <div data-testid="watchlist-error" className="px-3 pb-2 text-xs text-down">{error}</div>}
    </section>
  );
}
