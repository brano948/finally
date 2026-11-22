import { act, renderHook } from "@testing-library/react";
import { afterEach, beforeEach, expect, test, vi } from "vitest";
import { usePrices } from "@/lib/usePrices";

class FakeEventSource {
  static CONNECTING = 0;
  static OPEN = 1;
  static CLOSED = 2;
  static instances: FakeEventSource[] = [];

  readyState = FakeEventSource.CONNECTING;
  onopen: (() => void) | null = null;
  onerror: (() => void) | null = null;
  onmessage: ((e: { data: string }) => void) | null = null;

  constructor(public url: string) {
    FakeEventSource.instances.push(this);
  }

  close() {
    this.readyState = FakeEventSource.CLOSED;
  }
}

const latest = () => FakeEventSource.instances[FakeEventSource.instances.length - 1];

function fireOpen() {
  latest().readyState = FakeEventSource.OPEN;
  latest().onopen?.();
}

function fireConnectingError() {
  latest().readyState = FakeEventSource.CONNECTING;
  latest().onerror?.();
}

function fireClosedError() {
  latest().readyState = FakeEventSource.CLOSED;
  latest().onerror?.();
}

beforeEach(() => {
  FakeEventSource.instances = [];
  vi.stubGlobal("EventSource", FakeEventSource);
  vi.useFakeTimers();
});

afterEach(() => {
  vi.unstubAllGlobals();
  vi.useRealTimers();
});

test("an open event gives connected", () => {
  const { result } = renderHook(() => usePrices());
  act(() => fireOpen());
  expect(result.current.status).toBe("connected");
});

test("a connecting error gives reconnecting, then disconnected after 5000 ms with no open", () => {
  const { result } = renderHook(() => usePrices());
  act(() => fireConnectingError());
  expect(result.current.status).toBe("reconnecting");
  act(() => { vi.advanceTimersByTime(4999); });
  expect(result.current.status).toBe("reconnecting");
  act(() => { vi.advanceTimersByTime(1); });
  expect(result.current.status).toBe("disconnected");
});

test("a closed error closes the source and creates a second EventSource after 2000 ms", () => {
  const { result } = renderHook(() => usePrices());
  const first = latest();
  act(() => fireClosedError());
  expect(result.current.status).toBe("disconnected");
  expect(first.readyState).toBe(FakeEventSource.CLOSED);
  expect(FakeEventSource.instances).toHaveLength(1);
  act(() => { vi.advanceTimersByTime(2000); });
  expect(FakeEventSource.instances).toHaveLength(2);
});

test("interleaved open and error events resolve to the latest event's status", () => {
  const { result } = renderHook(() => usePrices());
  act(() => fireOpen());
  act(() => fireConnectingError());
  expect(result.current.status).toBe("reconnecting");
  act(() => fireOpen());
  expect(result.current.status).toBe("connected");
  act(() => fireConnectingError());
  expect(result.current.status).toBe("reconnecting");
});

test("a timeout after an open leaves connected unchanged", () => {
  const { result } = renderHook(() => usePrices());
  act(() => fireConnectingError());
  act(() => { vi.advanceTimersByTime(3000); });
  act(() => fireOpen());
  act(() => { vi.advanceTimersByTime(5000); });
  expect(result.current.status).toBe("connected");
});

test("unmount closes the source and no later status change or reconnect happens", () => {
  const { result, unmount } = renderHook(() => usePrices());
  act(() => fireClosedError());
  const created = FakeEventSource.instances.length;
  const before = result.current.status;
  unmount();
  act(() => { vi.advanceTimersByTime(10000); });
  expect(FakeEventSource.instances).toHaveLength(created);
  expect(before).toBe("disconnected");
  expect(vi.getTimerCount()).toBe(0);
});
