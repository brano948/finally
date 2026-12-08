import { fireEvent, render, screen } from "@testing-library/react";
import { expect, test, vi } from "vitest";
import { Header } from "@/components/Header";
import { LoadBanner } from "@/components/LoadBanner";
import type { Status } from "@/lib/usePrices";

type Props = Partial<Parameters<typeof Header>[0]>;

const header = (props: Props = {}) => (
  <Header total={null} cash={null} status="connected" resetting={false} onReset={() => {}} {...props} />
);

test("shows -- for Total and Cash before the portfolio loads", () => {
  render(header());
  expect(screen.getByTestId("total-value").textContent).toBe("--");
  expect(screen.getByTestId("cash").textContent).toBe("--");
});

test("shows dollar values once loaded", () => {
  render(header({ total: 10250.5, cash: 9000 }));
  expect(screen.getByTestId("total-value").textContent).toBe("$10,250.50");
  expect(screen.getByTestId("cash").textContent).toBe("$9,000.00");
});

test("market closed shows only when marketClosed is true", () => {
  const { rerender } = render(header({ marketClosed: true }));
  expect(screen.queryByText("market closed")).not.toBeNull();
  rerender(header({ marketClosed: false }));
  expect(screen.queryByText("market closed")).toBeNull();
  rerender(header({ marketClosed: undefined }));
  expect(screen.queryByText("market closed")).toBeNull();
});

test("status dot carries the raw status as its title", () => {
  const { rerender } = render(header());
  for (const status of ["connected", "reconnecting", "disconnected"] as Status[]) {
    rerender(header({ status }));
    expect(screen.getByTestId("status-dot").getAttribute("title")).toBe(status);
    expect(screen.queryByText(status)).not.toBeNull();
  }
});

test("Reset is disabled while resetting", () => {
  const { rerender } = render(header({ resetting: true }));
  const button = () => screen.getByRole("button", { name: "Reset portfolio" }) as HTMLButtonElement;
  expect(button().disabled).toBe(true);
  rerender(header({ resetting: false }));
  expect(button().disabled).toBe(false);
});

test("the load banner shows its copy and Retry calls back", () => {
  const onRetry = vi.fn();
  render(<LoadBanner onRetry={onRetry} />);
  expect(screen.queryByText("Could not load your portfolio.")).not.toBeNull();
  fireEvent.click(screen.getByRole("button", { name: "Retry" }));
  expect(onRetry).toHaveBeenCalledTimes(1);
});
