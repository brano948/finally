import { test, expect, buy, DEFAULT_TICKERS } from "./helpers";

test("reset restores cash, positions and default watchlist", async ({ page }) => {
  await page.goto("/");
  await buy(page, "AAPL", "5");
  await expect(page.getByTestId("position-row-AAPL")).toBeVisible();
  await page.getByTestId("watchlist-remove-MSFT").click();
  await expect(page.getByTestId("watchlist-row-MSFT")).toHaveCount(0);

  await page.getByTestId("reset-button").click();
  await expect(page.getByTestId("header-cash")).toHaveText("$10,000.00");
  await expect(page.getByTestId("position-row-AAPL")).toHaveCount(0);
  for (const t of DEFAULT_TICKERS) {
    await expect(page.getByTestId(`watchlist-row-${t}`)).toBeVisible();
  }
});
