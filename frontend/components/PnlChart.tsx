"use client";

import { Line, LineChart, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import type { Snapshot } from "@/lib/types";
import { Panel } from "./Panel";

export function PnlChart({ snapshots }: { snapshots: Snapshot[] }) {
  const data = snapshots.map((s) => ({
    t: new Date(s.recorded_at).toLocaleTimeString(),
    v: s.total_value,
  }));
  return (
    <Panel title="Portfolio value" className="h-full">
      <div data-testid="pnl-chart" data-points={data.length} className="h-full min-h-32 p-2">
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={data}>
            <XAxis dataKey="t" hide />
            <YAxis domain={["auto", "auto"]} width={60} tick={{ fill: "#8b949e", fontSize: 11 }} />
            <ReferenceLine y={10000} stroke="#8b949e" strokeDasharray="4 4" />
            <Tooltip contentStyle={{ background: "#161b22", border: "1px solid #30363d" }} />
            <Line dataKey="v" dot={false} isAnimationActive={false} stroke="#ecad0a" strokeWidth={2} />
          </LineChart>
        </ResponsiveContainer>
      </div>
    </Panel>
  );
}
