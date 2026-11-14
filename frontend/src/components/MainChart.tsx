"use client";
import { CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

export function MainChart({ ticker, points }: { ticker: string; points: number[] }) {
  const data = points.map((v, i) => ({ i, v }));
  return (
    <section data-testid="main-chart" data-ticker={ticker} className="rounded border border-line bg-panel">
      <h2 className="border-b border-line px-3 py-1.5 text-xs font-semibold uppercase text-muted">
        <span className="text-accent">{ticker}</span> price since page load
      </h2>
      <div className="h-64 p-2">
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={data}>
            <CartesianGrid stroke="#30363d" strokeDasharray="3 3" />
            <XAxis dataKey="i" hide />
            <YAxis domain={["auto", "auto"]} stroke="#8b949e" fontSize={11} width={55} tickFormatter={(v) => Number(v).toFixed(2)} />
            <Tooltip contentStyle={{ background: "#161b22", border: "1px solid #30363d" }} formatter={(v) => Number(v).toFixed(2)} />
            <Line type="monotone" dataKey="v" stroke="#209dd7" dot={false} isAnimationActive={false} strokeWidth={2} />
          </LineChart>
        </ResponsiveContainer>
      </div>
    </section>
  );
}
