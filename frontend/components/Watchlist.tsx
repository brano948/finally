"use client";

import { useEffect, useRef, useState, type FormEvent } from "react";
import { pct, money, pnlColor } from "@/lib/format";
import { flashClass, flashHoldMs } from "@/lib/flash";
import type { Price } from "@/lib/types";
import { Panel } from "./Panel";
import { Sparkline } from "./Sparkline";

/** Flash class chosen from the raw numeric change, held briefly then cleared. */
function useFlash(price: number | undefined) {
  const last = useRef(price);
  const [flash, setFlash] = useState("");
  useEffect(() => {
    const cls = flashClass(last.current, price);
    last.current = price;
    if (!cls) {
      setFlash("");
      return;
    }
    setFlash(cls);
    const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    const t = setTimeout(() => setFlash(""), flashHoldMs(reduced));
    return () => clearTimeout(t);
  }, [price]);
  return flash;
}

function Row(props: {
  ticker: string;
  price?: Price;
  series: number[];
  selected: boolean;
  onSelect: () => void;
  onRemove: () => void;
}) {
  const { price } = props;
  const flash = useFlash(price?.price);
  return (
    <tr
      data-testid={`watch-${props.ticker}`}
      tabIndex={0}
      onClick={props.onSelect}
      onKeyDown={(e) => {
        if (e.key === "Enter" || e.key === " ") {
          e.preventDefault();
          props.onSelect();
        }
      }}
      className={`cursor-pointer border-b border-line/50 hover:bg-white/5 focus-visible:outline-2 focus-visible:outline-primary focus-visible:-outline-offset-2 ${props.selected ? "bg-primary/10" : ""}`}
    >
      <td className={`whitespace-nowrap border-l-2 px-2 py-1 font-semibold ${props.selected ? "border-primary" : "border-transparent"}`}>{props.ticker}</td>
      <td className={`flash-fade whitespace-nowrap px-2 py-1 text-right font-mono ${flash}`}>
        {price ? money(price.price) : "--"}
      </td>
      <td className={`whitespace-nowrap px-2 py-1 text-right font-mono ${price ? pnlColor(price.daily_change_percent) : ""}`}>
        {price ? pct(price.daily_change_percent) : ""}
      </td>
      <td className="px-1">
        <Sparkline data={props.series} up={(price?.daily_change_percent ?? 0) >= 0} />
      </td>
      <td className="px-1 text-right">
        <button
          aria-label={`remove ${props.ticker}`}
          onClick={(e) => {
            e.stopPropagation();
            props.onRemove();
          }}
          className="px-2 py-1 text-muted hover:text-down focus-visible:outline-2 focus-visible:outline-primary focus-visible:-outline-offset-2"
        >
          x
        </button>
      </td>
    </tr>
  );
}

/** Placeholder shown in place of the table when there are no tickers. */
function WatchlistEmpty({ loading }: { loading: boolean }) {
  if (loading) {
    return <p className="p-4 text-sm text-muted">Loading watchlist...</p>;
  }
  return (
    <div className="p-4 text-sm">
      <p className="font-semibold text-fg">No tickers on the watchlist</p>
      <p className="text-muted">Type a symbol below and press Add to start watching it.</p>
    </div>
  );
}

export function Watchlist(props: {
  tickers: string[];
  prices: Record<string, Price>;
  history: Record<string, number[]>;
  selected: string;
  loading?: boolean;
  onSelect: (t: string) => void;
  onAdd: (t: string) => Promise<string | void>;
  onRemove: (t: string) => Promise<string | void>;
}) {
  const [input, setInput] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [pending, setPending] = useState(false);

  async function add(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    if (!input.trim()) return;
    setError(null);
    setPending(true);
    try {
      const result = await props.onAdd(input);
      if (typeof result === "string") setError(result);
      else setInput("");
    } finally {
      setPending(false);
    }
  }

  async function remove(t: string) {
    const result = await props.onRemove(t);
    setError(typeof result === "string" ? result : null);
  }

  return (
    <Panel title="Watchlist" className="h-full">
      <div className="flex h-full min-h-0 flex-col">
        <div className="min-h-0 flex-1 overflow-y-auto">
          {props.tickers.length === 0 ? (
            <WatchlistEmpty loading={props.loading ?? false} />
          ) : (
            <table className="w-full text-sm">
              <tbody>
                {props.tickers.map((t) => (
                  <Row
                    key={t}
                    ticker={t}
                    price={props.prices[t]}
                    series={props.history[t] ?? []}
                    selected={props.selected === t}
                    onSelect={() => props.onSelect(t)}
                    onRemove={() => remove(t)}
                  />
                ))}
              </tbody>
            </table>
          )}
        </div>
        <form className="flex shrink-0 gap-1 p-2" onSubmit={add}>
          <input
            aria-label="add ticker"
            value={input}
            onChange={(e) => {
              setInput(e.target.value);
              setError(null);
            }}
            placeholder="Add ticker"
            className="w-full border border-line bg-bg px-2 py-1 text-sm uppercase focus-visible:outline-2 focus-visible:outline-primary focus-visible:-outline-offset-2"
          />
          <button
            disabled={pending || !input.trim()}
            className="bg-submit px-3 text-sm focus-visible:outline-2 focus-visible:outline-primary focus-visible:-outline-offset-2 disabled:opacity-50"
          >
            Add
          </button>
        </form>
        {error !== null && <p className="shrink-0 px-2 pb-2 text-sm text-down">{error}</p>}
      </div>
    </Panel>
  );
}
