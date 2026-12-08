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
      onSelect={() => {}} onAdd={async () => {}} onRemove={async () => {}} />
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
      onSelect={onSelect} onAdd={async () => {}} onRemove={async () => {}} />,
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
      onSelect={onSelect} onAdd={async () => {}} onRemove={async () => {}} />,
  );
  const cells = screen.getByTestId("watch-AAPL").querySelectorAll("td");
  expect(cells[1]).toHaveTextContent("--");
  expect(cells[2]).toHaveTextContent(/^$/);
  fireEvent.click(screen.getByTestId("watch-AAPL"));
  expect(onSelect).toHaveBeenCalledWith("AAPL");
});

type Props = Partial<React.ComponentProps<typeof Watchlist>>;

function renderList(over: Props = {}) {
  return render(
    <Watchlist tickers={["AAPL"]} prices={{ AAPL: price(100) }} history={{}} selected="AAPL"
      loading={false} onSelect={() => {}} onAdd={async () => {}} onRemove={async () => {}} {...over} />,
  );
}

const input = () => screen.getByLabelText("add ticker") as HTMLInputElement;
const addButton = () => screen.getByRole("button", { name: "Add" });
const submit = () => act(async () => { fireEvent.submit(input().closest("form")!); });

test("an empty watchlist shows its heading and body", () => {
  renderList({ tickers: [], prices: {} });
  expect(screen.getByText("No tickers on the watchlist")).toBeInTheDocument();
  expect(screen.getByText("Type a symbol below and press Add to start watching it.")).toBeInTheDocument();
});

test("the loading prop shows Loading watchlist instead of the empty state", () => {
  renderList({ tickers: [], prices: {}, loading: true });
  expect(screen.getByText("Loading watchlist...")).toBeInTheDocument();
  expect(screen.queryByText("No tickers on the watchlist")).not.toBeInTheDocument();
});

test("Add is disabled while the input is blank and while the add request is in flight", async () => {
  renderList({ onAdd: () => new Promise(() => {}) });
  expect(addButton()).toBeDisabled();
  fireEvent.change(input(), { target: { value: "msft" } });
  expect(addButton()).toBeEnabled();
  await submit();
  expect(addButton()).toBeDisabled();
});

test("a failed add shows the detail, keeps the typed text, and the next keystroke clears the detail", async () => {
  renderList({ onAdd: async () => "AAPL is already on the watchlist" });
  fireEvent.change(input(), { target: { value: "aapl" } });
  await submit();
  expect(screen.getByText("AAPL is already on the watchlist")).toBeInTheDocument();
  expect(input().value).toBe("aapl");
  fireEvent.change(input(), { target: { value: "aaplx" } });
  expect(screen.queryByText("AAPL is already on the watchlist")).not.toBeInTheDocument();
});

test("a successful add clears the input", async () => {
  renderList({ onAdd: async () => undefined });
  fireEvent.change(input(), { target: { value: "msft" } });
  await submit();
  expect(input().value).toBe("");
});

test("a failed remove shows the detail under the form", async () => {
  renderList({ onRemove: async () => "not in the watchlist" });
  await act(async () => { fireEvent.click(screen.getByLabelText("remove AAPL")); });
  expect(screen.getByText("not in the watchlist")).toBeInTheDocument();
});
