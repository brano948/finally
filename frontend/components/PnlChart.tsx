"use client";

import { Line, LineChart, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { toPnlPoints, showDots } from "@/lib/pnl";
import type { Snapshot } from "@/lib/types";
import { Panel } from "./Panel";

const START_VALUE = 10000;
const ACCENT = "#ecad0a";
const MUTED = "#8b949e";

const wholeDollars = (n: number) =>
  n.toLocaleString("en-US", { style: "currency", currency: "USD", maximumFractionDigits: 0 });

export function PnlChart({ snapshots }: { snapshots: Snapshot[] }) {
  const data = toPnlPoints(snapshots);
  const dot = showDots(data.length) ? { r: 3 } : false;
  return (
    <Panel title="Portfolio value" className="h-full">
      <div data-testid="pnl-chart" data-points={data.length} className="h-full min-h-32 p-2">
        {data.length === 0 ? (
          <div className="p-1">
            <p className="text-base font-semibold">No history yet</p>
            <p className="text-sm text-muted">
              Portfolio value is recorded every 30 seconds and after each trade.
            </p>
          </div>
        ) : (
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={data}>
              <XAxis dataKey="t" hide />
              <YAxis
                domain={["auto", "auto"]}
                width={64}
                tickFormatter={wholeDollars}
                tick={{ fill: MUTED, fontSize: 12 }}
              />
              <ReferenceLine
                y={START_VALUE}
                stroke={MUTED}
                strokeDasharray="4 4"
                ifOverflow="extendDomain"
                label={{ value: "Start $10,000", position: "insideLeft", fill: MUTED, fontSize: 12 }}
              />
              <Tooltip
                contentStyle={{ background: "#161b22", border: "1px solid #30363d" }}
                formatter={(value) => [wholeDollars(Number(value)), "Value"]}
              />
              <Line
                dataKey="v"
                dot={dot}
                isAnimationActive={false}
                stroke={ACCENT}
                strokeWidth={2}
              />
            </LineChart>
          </ResponsiveContainer>
        )}
      </div>
    </Panel>
  );
}
