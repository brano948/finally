"use client";

import { Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { Panel } from "./Panel";

export function MainChart({ ticker, data }: { ticker: string; data: number[] }) {
  const points = data.map((v, i) => ({ i, v }));
  return (
    <Panel title={`Chart - ${ticker}`} className="h-full">
      <div data-testid="main-chart" className="h-full min-h-40 p-2">
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={points}>
            <XAxis dataKey="i" hide />
            <YAxis domain={["auto", "auto"]} width={55} tick={{ fill: "#8b949e", fontSize: 11 }} />
            <Tooltip
              contentStyle={{ background: "#161b22", border: "1px solid #30363d" }}
              formatter={(v) => [Number(v).toFixed(2), "Price"]}
              labelFormatter={() => ""}
            />
            <Line dataKey="v" dot={false} isAnimationActive={false} stroke="#209dd7" strokeWidth={2} />
          </LineChart>
        </ResponsiveContainer>
      </div>
    </Panel>
  );
}
