import { afterEach, expect, test, vi } from "vitest";
import { api, errorMessage, MARKET_COPY, NETWORK_COPY, SERVER_COPY } from "@/lib/api";

afterEach(() => vi.unstubAllGlobals());

test("errorMessage returns the server detail verbatim for a 400", () => {
  expect(errorMessage(400, { error: "insufficient_cash", detail: "insufficient cash" })).toBe(
    "insufficient cash",
  );
});

test("errorMessage returns the fixed market copy for a 502", () => {
  expect(errorMessage(502, { error: "market_unavailable", detail: "upstream said no" })).toBe(
    MARKET_COPY,
  );
});

test("errorMessage returns the fixed server copy for a 500", () => {
  expect(errorMessage(500, { error: "internal_error", detail: "stack trace" })).toBe(SERVER_COPY);
});

test("a rejected fetch surfaces the fixed network copy", async () => {
  vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new TypeError("Failed to fetch")));
  await expect(api.portfolio()).rejects.toThrow(NETWORK_COPY);
});
