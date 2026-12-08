import { expect, test } from "vitest";
import { toSeriesPoints } from "@/lib/chart";

test("points keep series order", () => {
  const points = toSeriesPoints([190, 191.5, 189]);
  expect(points.map((p) => p.v)).toEqual([190, 191.5, 189]);
  expect(points.map((p) => p.i)).toEqual([0, 1, 2]);
});

test("a single price gives one point", () => {
  expect(toSeriesPoints([190])).toHaveLength(1);
});

test("an empty series gives no points", () => {
  expect(toSeriesPoints([])).toHaveLength(0);
});
