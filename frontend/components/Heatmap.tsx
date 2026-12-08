"use client";

import { ResponsiveContainer, Tooltip, Treemap } from "recharts";
import { money } from "@/lib/format";
import { toHeatCells, type HeatCell } from "@/lib/heatmap";
import type { PositionView } from "@/lib/portfolio";
import { Panel } from "./Panel";

export const LABEL_MIN_WIDTH = 56;
export const LABEL_MIN_HEIGHT = 32;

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
      {width > LABEL_MIN_WIDTH && height > LABEL_MIN_HEIGHT && (
        <text x={x + 6} y={y + 18} fill="#e6edf3" fontSize={12} fontWeight={600}>
          {name} {pnl >= 0 ? "+" : ""}
          {pnl.toFixed(1)}%
        </text>
      )}
    </g>
  );
}

function HeatTooltip({ active, payload }: { active?: boolean; payload?: { payload: HeatCell }[] }) {
  const cell = payload?.[0]?.payload;
  if (!active || !cell) return null;
  return (
    <div className="border border-line bg-panel px-2 py-1 text-xs">
      <div className="font-semibold">{cell.name}</div>
      <div>Value {money(cell.size)}</div>
      <div>Weight {cell.weight.toFixed(1)}%</div>
      <div>
        P&amp;L {cell.pnl >= 0 ? "+" : ""}
        {cell.pnl.toFixed(1)}%
      </div>
    </div>
  );
}

export function Heatmap({ positions }: { positions: PositionView[] }) {
  const cells = toHeatCells(positions);
  return (
    <Panel title="Portfolio heatmap" className="h-full">
      {cells.length === 0 ? (
        <div className="p-3">
          <p className="text-base font-semibold">No positions yet</p>
          <p className="text-sm text-muted">Buy a ticker with the trade bar and it appears here.</p>
        </div>
      ) : (
        <div className="h-full min-h-32 p-1">
          <ResponsiveContainer width="100%" height="100%">
            <Treemap data={cells} dataKey="size" isAnimationActive={false} content={<Cell />}>
              <Tooltip content={<HeatTooltip />} />
            </Treemap>
          </ResponsiveContainer>
        </div>
      )}
    </Panel>
  );
}
