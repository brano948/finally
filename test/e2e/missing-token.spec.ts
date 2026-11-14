import { test, expect } from "@playwright/test";

const url = process.env.NOTOKEN_URL;
test.skip(!url, "set NOTOKEN_URL to an app started with LLM_MOCK=false and no ANTHROPIC_* vars");

test("missing token: chat shows an error, rest of app works", async ({ page, request }) => {
  await request.post(`${url}/api/portfolio/reset`);
  await page.goto(url!);
  await page.getByTestId("chat-input").fill("hello");
  await page.getByTestId("chat-send").click();
  await expect(page.getByTestId("chat-error")).toContainText(/token/i);
  await expect(page.getByTestId("header-cash")).toHaveText("$10,000.00");
  await page.getByTestId("trade-ticker").fill("AAPL");
  await page.getByTestId("trade-quantity").fill("1");
  await page.getByTestId("trade-buy").click();
  await expect(page.getByTestId("position-row-AAPL")).toBeVisible();
});
