import { test, expect, buy } from "./helpers";

test("removing a watchlist ticker with a position keeps the position and price", async ({ page }) => {
  await page.goto("/");
  await buy(page, "AAPL", "5");
  await expect(page.getByTestId("position-row-AAPL")).toBeVisible();

  await page.getByTestId("watchlist-remove-AAPL").click();
  await expect(page.getByTestId("watchlist-row-AAPL")).toHaveCount(0);
  await expect(page.getByTestId("position-row-AAPL")).toBeVisible();

  const price = page.getByTestId("position-price-AAPL");
  const first = await price.textContent();
  await expect.poll(async () => price.textContent(), { timeout: 15_000 }).not.toBe(first);
});
