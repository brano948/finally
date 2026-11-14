"use client";
import { Line, LineChart, YAxis } from "recharts";
import { SPARK_POINTS } from "@/lib/usePrices";

export function Sparkline({ ticker, points, up }: { ticker: string; points: number[]; up: boolean }) {
  const data = points.slice(-SPARK_POINTS).map((v, i) => ({ i, v }));
  return (
    <div data-testid={`sparkline-${ticker}`} data-points={data.length}>
      <LineChart width={90} height={28} data={data}>
        <YAxis hide domain={["dataMin", "dataMax"]} />
        <Line type="monotone" dataKey="v" dot={false} isAnimationActive={false} strokeWidth={1.5}
          stroke={up ? "#3fb950" : "#f85149"} />
      </LineChart>
    </div>
  );
}
