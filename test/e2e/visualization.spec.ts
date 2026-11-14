import { test, expect, buy } from "./helpers";

test("heatmap cell color matches P&L sign and P&L chart has data points", async ({ page }) => {
  await page.goto("/");
  await buy(page, "AAPL", "10");
  const cell = page.getByTestId("heatmap-cell-AAPL");
  await expect(cell).toBeVisible();
  await expect(cell).toHaveAttribute("data-color", /^(green|red)$/);

  const pnl = Number(await cell.getAttribute("data-pnl-pct"));
  const color = await cell.getAttribute("data-color");
  if (pnl > 0) expect(color).toBe("green");
  if (pnl < 0) expect(color).toBe("red");

  await expect
    .poll(async () => Number(await page.getByTestId("pnl-chart").getAttribute("data-points")))
    .toBeGreaterThan(0);
});
