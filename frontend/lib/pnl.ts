import type { Snapshot } from "./types";

export interface PnlPoint {
  /** Local time string of the snapshot. */
  t: string;
  v: number;
}

/** One point per snapshot, in server order (oldest first); never sorted or merged. */
export function toPnlPoints(snapshots: Snapshot[]): PnlPoint[] {
  return snapshots.map((s) => ({
    t: new Date(s.recorded_at).toLocaleTimeString(),
    v: s.total_value,
  }));
}

/** Dots mark each point while there are few of them, so a single snapshot is visible. */
export function showDots(count: number): boolean {
  return count < 3;
}
