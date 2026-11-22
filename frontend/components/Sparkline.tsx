"use client";

import { Line, LineChart, YAxis } from "recharts";

export function Sparkline({ data, up }: { data: number[]; up: boolean }) {
  const points = data.map((v, i) => ({ i, v }));
  return (
    <LineChart width={96} height={24} data={points}>
      <YAxis hide domain={["dataMin", "dataMax"]} />
      <Line
        dataKey="v"
        dot={false}
        isAnimationActive={false}
        stroke={up ? "#3fb950" : "#f85149"}
        strokeWidth={1.5}
      />
    </LineChart>
  );
}
