"use client";
import { ResponsiveContainer, Treemap } from "recharts";
import { positionView } from "@/lib/portfolio";
import type { Position } from "@/lib/types";

/** Green for profit, red for loss; intensity grows with |P&L %| (saturates at 10%). */
export function pnlColor(pct: number): string {
  const a = 0.25 + Math.min(Math.abs(pct) / 10, 1) * 0.6;
  return pct >= 0 ? `rgba(63,185,80,${a})` : `rgba(248,81,73,${a})`;
}

/* eslint-disable @typescript-eslint/no-explicit-any */
export function Cell(props: any) {
  const { x, y, width, height, name, pct } = props;
  if (pct === undefined) return <g />;
  return (
    <g data-testid={`heatmap-cell-${name}`} data-pnl-pct={pct.toFixed(2)} data-color={pct >= 0 ? "green" : "red"}>
      <rect x={x} y={y} width={width} height={height} fill={pnlColor(pct)} stroke="#0d1117" strokeWidth={2} />
      {width > 40 && height > 30 && (
        <text x={x + 6} y={y + 16} fill="#e6edf3" fontSize={12} fontWeight={600}>{name} {pct.toFixed(1)}%</text>
      )}
    </g>
  );
}

export function Heatmap({ positions }: { positions: Position[] }) {
  const data = positions.map(positionView).map((p) => ({ name: p.ticker, size: p.market_value, pct: p.pnl_percent }));
  return (
    <section data-testid="heatmap" className="rounded border border-line bg-panel">
      <h2 className="border-b border-line px-3 py-1.5 text-xs font-semibold uppercase text-muted">Portfolio heatmap</h2>
      <div className="h-56 p-2">
        {data.length === 0 ? (
          <div className="flex h-full items-center justify-center text-muted">No positions</div>
        ) : (
          <ResponsiveContainer width="100%" height="100%">
            <Treemap data={data} dataKey="size" isAnimationActive={false} content={<Cell />} />
          </ResponsiveContainer>
        )}
      </div>
    </section>
  );
}
