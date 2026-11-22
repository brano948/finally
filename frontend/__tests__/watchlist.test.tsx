import { act, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, expect, test, vi } from "vitest";
import { Watchlist } from "@/components/Watchlist";
import type { Price } from "@/lib/types";

const price = (p: number, direction: Price["direction"] = "flat"): Price => ({
  ticker: "AAPL", price: p, previous_price: p, baseline: 100, daily_change_percent: 1, direction,
  timestamp: 0, change: 0, change_percent: 1,
});

function view(p: number, direction: Price["direction"] = "flat") {
  return (
    <Watchlist tickers={["AAPL"]} prices={{ AAPL: price(p, direction) }} history={{}} selected="AAPL"
      onSelect={() => {}} onAdd={async () => {}} onRemove={() => {}} />
  );
}

const stubMotion = (matches: boolean) =>
  vi.stubGlobal("matchMedia", () => ({ matches }));
const cell = () => screen.getByTestId("watch-AAPL").querySelectorAll("td")[1];

beforeEach(() => {
  vi.useFakeTimers();
  stubMotion(false);
});
afterEach(() => {
  vi.useRealTimers();
  vi.unstubAllGlobals();
});

test("price cell flashes up on an uptick and down on a downtick, then clears after the hold", () => {
  const { rerender } = render(view(100));
  expect(cell()).not.toHaveClass("flash-up");
  rerender(view(101));
  expect(cell()).toHaveClass("flash-up");
  act(() => { vi.advanceTimersByTime(100); });
  expect(cell()).not.toHaveClass("flash-up");
  rerender(view(99));
  expect(cell()).toHaveClass("flash-down");
  act(() => { vi.advanceTimersByTime(100); });
  rerender(view(99.001));
  expect(cell()).toHaveClass("flash-up");
  act(() => { vi.advanceTimersByTime(100); });
  rerender(view(99.001, "up"));
  expect(cell()).not.toHaveClass("flash-up");
  expect(cell()).not.toHaveClass("flash-down");
});

test("reduced motion keeps the flash for 500 ms", () => {
  stubMotion(true);
  const { rerender } = render(view(100));
  rerender(view(101));
  act(() => { vi.advanceTimersByTime(100); });
  expect(cell()).toHaveClass("flash-up");
  act(() => { vi.advanceTimersByTime(400); });
  expect(cell()).not.toHaveClass("flash-up");
});

test("a change mid-fade restarts the hold", () => {
  const { rerender } = render(view(100));
  rerender(view(101));
  act(() => { vi.advanceTimersByTime(50); });
  rerender(view(102));
  act(() => { vi.advanceTimersByTime(60); });
  expect(cell()).toHaveClass("flash-up");
  act(() => { vi.advanceTimersByTime(50); });
  expect(cell()).not.toHaveClass("flash-up");
});

test("Enter and Space select the row from the keyboard", () => {
  const onSelect = vi.fn();
  render(
    <Watchlist tickers={["AAPL"]} prices={{ AAPL: price(100) }} history={{}} selected=""
      onSelect={onSelect} onAdd={async () => {}} onRemove={() => {}} />,
  );
  const row = screen.getByTestId("watch-AAPL");
  fireEvent.keyDown(row, { key: "Enter" });
  fireEvent.keyDown(row, { key: " " });
  expect(onSelect).toHaveBeenCalledTimes(2);
  expect(onSelect).toHaveBeenCalledWith("AAPL");
});

test("a ticker with no price shows a dash and an empty change cell and stays selectable", () => {
  const onSelect = vi.fn();
  render(
    <Watchlist tickers={["AAPL"]} prices={{}} history={{}} selected=""
      onSelect={onSelect} onAdd={async () => {}} onRemove={() => {}} />,
  );
  const cells = screen.getByTestId("watch-AAPL").querySelectorAll("td");
  expect(cells[1]).toHaveTextContent("--");
  expect(cells[2]).toHaveTextContent(/^$/);
  fireEvent.click(screen.getByTestId("watch-AAPL"));
  expect(onSelect).toHaveBeenCalledWith("AAPL");
});
