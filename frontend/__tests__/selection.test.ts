import { expect, test } from "vitest";
import { nextSelection } from "@/lib/selection";

test("removing an unselected ticker keeps the selection", () => {
  expect(nextSelection(["AAPL", "TSLA"], "MSFT", "AAPL")).toBe("AAPL");
});

test("removing the selected ticker selects the first remaining one", () => {
  expect(nextSelection(["AAPL", "TSLA"], "MSFT", "MSFT")).toBe("AAPL");
});

test("removing the last ticker gives null", () => {
  expect(nextSelection([], "AAPL", "AAPL")).toBeNull();
});

test("removing the selected first ticker selects the new first ticker", () => {
  expect(nextSelection(["TSLA", "NVDA"], "AAPL", "AAPL")).toBe("TSLA");
});
