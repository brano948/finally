"use client";
import { CartesianGrid, Line, LineChart, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import type { Snapshot } from "@/lib/types";

export function PnlChart({ snapshots }: { snapshots: Snapshot[] }) {
  const data = snapshots.map((s) => ({ t: new Date(s.recorded_at).toLocaleTimeString(), v: s.total_value }));
  return (
    <section data-testid="pnl-chart" data-points={data.length} className="rounded border border-line bg-panel">
      <h2 className="border-b border-line px-3 py-1.5 text-xs font-semibold uppercase text-muted">Portfolio value</h2>
      <div className="h-56 p-2">
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={data}>
            <CartesianGrid stroke="#30363d" strokeDasharray="3 3" />
            <XAxis dataKey="t" stroke="#8b949e" fontSize={10} minTickGap={40} />
            <YAxis domain={["auto", "auto"]} stroke="#8b949e" fontSize={11} width={60} tickFormatter={(v) => Number(v).toFixed(0)} />
            <ReferenceLine y={10000} stroke="#ecad0a" strokeDasharray="4 4" />
            <Tooltip contentStyle={{ background: "#161b22", border: "1px solid #30363d" }} formatter={(v) => Number(v).toFixed(2)} />
            <Line type="monotone" dataKey="v" stroke="#ecad0a" dot={false} isAnimationActive={false} strokeWidth={2} />
          </LineChart>
        </ResponsiveContainer>
      </div>
    </section>
  );
}
