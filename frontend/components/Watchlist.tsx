"use client";

import { useEffect, useRef, useState } from "react";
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

export function Watchlist(props: {
  tickers: string[];
  prices: Record<string, Price>;
  history: Record<string, number[]>;
  selected: string;
  onSelect: (t: string) => void;
  onAdd: (t: string) => Promise<void>;
  onRemove: (t: string) => void;
}) {
  const [input, setInput] = useState("");
  return (
    <Panel title="Watchlist">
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
              onRemove={() => props.onRemove(t)}
            />
          ))}
        </tbody>
      </table>
      <form
        className="flex gap-1 p-2"
        onSubmit={async (e) => {
          e.preventDefault();
          if (!input.trim()) return;
          await props.onAdd(input);
          setInput("");
        }}
      >
        <input
          aria-label="add ticker"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Add ticker"
          className="w-full border border-line bg-bg px-2 py-1 text-sm uppercase focus-visible:outline-2 focus-visible:outline-primary focus-visible:-outline-offset-2"
        />
        <button className="bg-submit px-3 text-sm focus-visible:outline-2 focus-visible:outline-primary focus-visible:-outline-offset-2">Add</button>
      </form>
    </Panel>
  );
}
