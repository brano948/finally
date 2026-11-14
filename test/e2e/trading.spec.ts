import { test, expect, buy, sell, parseUsd } from "./helpers";

test("buy: cash decreases, position appears", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByTestId("header-cash")).toHaveText("$10,000.00");
  await buy(page, "AAPL", "10");
  await expect(page.getByTestId("position-row-AAPL")).toBeVisible();
  await expect(page.getByTestId("position-qty-AAPL")).toHaveText(/^10(\.0+)?$/);
  await expect
    .poll(async () => parseUsd(await page.getByTestId("header-cash").textContent()))
    .toBeLessThan(10_000);
  await expect(page.getByTestId("heatmap-cell-AAPL")).toBeVisible();
});

test("sell: partial sell updates, full sell removes the position", async ({ page }) => {
  await page.goto("/");
  await buy(page, "AAPL", "10");
  await expect(page.getByTestId("position-row-AAPL")).toBeVisible();
  const cashAfterBuy = parseUsd(await page.getByTestId("header-cash").textContent());

  await sell(page, "AAPL", "4");
  await expect(page.getByTestId("position-qty-AAPL")).toHaveText(/^6(\.0+)?$/);
  await expect
    .poll(async () => parseUsd(await page.getByTestId("header-cash").textContent()))
    .toBeGreaterThan(cashAfterBuy);

  await sell(page, "AAPL", "6");
  await expect(page.getByTestId("position-row-AAPL")).toHaveCount(0);
});

test("insufficient cash shows an error", async ({ page }) => {
  await page.goto("/");
  await buy(page, "AAPL", "1000000");
  await expect(page.getByTestId("trade-error")).toContainText("insufficient_cash");
  await expect(page.getByTestId("header-cash")).toHaveText("$10,000.00");
});
