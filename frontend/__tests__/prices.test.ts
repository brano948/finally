import { expect, test } from "vitest";
import { appendPoint, MAX_POINTS } from "@/lib/usePrices";

test("sparkline history is capped at 120 points after 150 appends", () => {
  let s: number[] | undefined;
  for (let i = 0; i < 150; i++) s = appendPoint(s, i);
  expect(s).toHaveLength(MAX_POINTS);
  expect(s![MAX_POINTS - 1]).toBe(149);
});

test("a 119-point series becomes 120 on append, and a 121st point drops only the oldest", () => {
  let s: number[] = [];
  for (let i = 0; i < 119; i++) s = appendPoint(s, i);
  s = appendPoint(s, 119);
  expect(s).toHaveLength(120);
  expect(s[0]).toBe(0);
  s = appendPoint(s, 120);
  expect(s).toHaveLength(120);
  expect(s[0]).toBe(1);
  expect(s[119]).toBe(120);
});

test("two equal consecutive prices are both kept", () => {
  const s = appendPoint(appendPoint(undefined, 100), 100);
  expect(s).toEqual([100, 100]);
});

test("appending to an undefined series yields exactly one point", () => {
  expect(appendPoint(undefined, 42)).toEqual([42]);
});

test("the newest point is last and insertion order is preserved", () => {
  let s: number[] | undefined;
  for (const p of [3, 1, 4, 1, 5]) s = appendPoint(s, p);
  expect(s).toEqual([3, 1, 4, 1, 5]);
  expect(s![s!.length - 1]).toBe(5);
});

test("prices are stored unrounded", () => {
  expect(appendPoint(undefined, 100.123456)).toEqual([100.123456]);
});
