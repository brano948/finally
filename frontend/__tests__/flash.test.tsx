import { expect, test } from "vitest";
import { flashClass, flashHoldMs } from "@/lib/flash";

test("flashClass is empty when either price is undefined", () => {
  expect(flashClass(undefined, 100)).toBe("");
  expect(flashClass(100, undefined)).toBe("");
});

test("flashClass is empty for equal prices", () => {
  expect(flashClass(100, 100)).toBe("");
});

test("flashClass is flash-up for a one-cent uptick and flash-down for a one-cent downtick", () => {
  expect(flashClass(100, 100.01)).toBe("flash-up");
  expect(flashClass(100, 99.99)).toBe("flash-down");
});

test("flashClass flashes a change below display precision", () => {
  expect(flashClass(100, 100.0000001)).toBe("flash-up");
});

test("flashHoldMs is 100 normally and 500 under reduced motion", () => {
  expect(flashHoldMs(false)).toBe(100);
  expect(flashHoldMs(true)).toBe(500);
});
