import { expect, test } from "vitest";
import { showDots, toPnlPoints } from "@/lib/pnl";
import type { Snapshot } from "@/lib/types";

const snap = (total_value: number, recorded_at: string): Snapshot => ({ total_value, recorded_at });

test("points keep server order and map total_value", () => {
  const points = toPnlPoints([
    snap(10200, "2026-11-22T12:00:30Z"),
    snap(10000, "2026-11-22T12:00:00Z"),
  ]);
  expect(points.map((p) => p.v)).toEqual([10200, 10000]);
});

test("showDots is true below three points", () => {
  expect([0, 1, 2].map(showDots)).toEqual([true, true, true]);
  expect(showDots(3)).toBe(false);
});

test("an empty list gives no points", () => {
  expect(toPnlPoints([])).toEqual([]);
});

test("the local time label is set for each point", () => {
  const [p] = toPnlPoints([snap(10000, "2026-11-22T12:00:00Z")]);
  expect(p.t).not.toBe("");
});
