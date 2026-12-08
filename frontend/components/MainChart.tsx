"use client";

import { Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { toSeriesPoints } from "@/lib/chart";
import { money } from "@/lib/format";
import { Panel } from "./Panel";

export const CHART_Y_WIDTH = 64;
const PRIMARY = "#209dd7";
const MUTED = "#8b949e";

function Placeholder({ text }: { text: string }) {
  return <p className="p-3 text-sm text-muted">{text}</p>;
}

export function MainChart({ ticker, data }: { ticker: string; data: number[] }) {
  const points = toSeriesPoints(data);
  return (
    <Panel title={ticker ? `Chart - ${ticker}` : "Chart"} className="h-full">
      <div data-testid="main-chart" data-points={points.length} className="h-full min-h-40 p-2">
        {!ticker ? (
          <Placeholder text="Select a ticker from the watchlist to see its chart" />
        ) : points.length === 0 ? (
          <Placeholder text="Waiting for prices" />
        ) : (
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={points}>
              <XAxis dataKey="i" hide />
              <YAxis
                domain={["auto", "auto"]}
                width={CHART_Y_WIDTH}
                tick={{ fill: MUTED, fontSize: 12 }}
              />
              <Tooltip
                contentStyle={{ background: "#161b22", border: "1px solid #30363d" }}
                formatter={(v) => [money(Number(v)), "Price"]}
                labelFormatter={() => ""}
              />
              <Line
                dataKey="v"
                dot={points.length === 1 ? { r: 3 } : false}
                isAnimationActive={false}
                stroke={PRIMARY}
                strokeWidth={2}
              />
            </LineChart>
          </ResponsiveContainer>
        )}
      </div>
    </Panel>
  );
}
