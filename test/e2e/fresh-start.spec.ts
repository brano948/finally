import { test, expect, DEFAULT_TICKERS } from "./helpers";

test("fresh start: default watchlist, $10,000, prices streaming", async ({ page }) => {
  await page.goto("/");
  for (const t of DEFAULT_TICKERS) {
    await expect(page.getByTestId(`watchlist-row-${t}`)).toBeVisible();
  }
  await expect(page.getByTestId("header-cash")).toHaveText("$10,000.00");
  await expect(page.getByTestId("header-total")).toHaveText("$10,000.00");
  await expect(page.getByTestId("connection-dot")).toHaveAttribute("data-status", "connected");

  const price = page.getByTestId("price-AAPL");
  await expect(price).toHaveText(/^\$?[\d,]+\.\d{2}$/);
  const first = await price.textContent();
  await expect.poll(async () => price.textContent(), { timeout: 15_000 }).not.toBe(first);
});
