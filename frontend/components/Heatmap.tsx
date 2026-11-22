"use client";

import { ResponsiveContainer, Tooltip, Treemap } from "recharts";
import type { Position } from "@/lib/types";
import { Panel } from "./Panel";

/** Green for profit, red for loss; intensity grows with |pnl%| up to 10%. */
export function pnlFill(pnlPercent: number): string {
  const strength = Math.min(Math.abs(pnlPercent) / 10, 1);
  const alpha = 0.25 + 0.65 * strength;
  return pnlPercent >= 0 ? `rgba(63,185,80,${alpha})` : `rgba(248,81,73,${alpha})`;
}

interface CellProps {
  x?: number;
  y?: number;
  width?: number;
  height?: number;
  name?: string;
  fill?: string;
  pnl?: number;
}

function Cell({ x = 0, y = 0, width = 0, height = 0, name, fill, pnl = 0 }: CellProps) {
  if (!name) return <g />;
  return (
    <g data-testid={`heat-${name}`} data-fill={fill}>
      <rect x={x} y={y} width={width} height={height} fill={fill} stroke="#0d1117" />
      {width > 50 && height > 30 && (
        <text x={x + 6} y={y + 18} fill="#e6edf3" fontSize={13} fontWeight={600}>
          {name} {pnl >= 0 ? "+" : ""}
          {pnl.toFixed(1)}%
        </text>
      )}
    </g>
  );
}

export function Heatmap({ positions }: { positions: Position[] }) {
  const data = positions.map((p) => ({
    name: p.ticker,
    size: Math.max(p.market_value, 0.01),
    pnl: p.pnl_percent,
    fill: pnlFill(p.pnl_percent),
  }));
  return (
    <Panel title="Portfolio heatmap" className="h-full">
      {data.length === 0 ? (
        <p className="p-3 text-sm text-muted">No positions yet.</p>
      ) : (
        <div className="h-full min-h-32 p-1">
          <ResponsiveContainer width="100%" height="100%">
            <Treemap data={data} dataKey="size" isAnimationActive={false} content={<Cell />}>
              <Tooltip />
            </Treemap>
          </ResponsiveContainer>
        </div>
      )}
    </Panel>
  );
}
