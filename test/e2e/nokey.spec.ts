import { expect, test } from "@playwright/test";

test.beforeEach(async ({ page, request }) => {
  const reset = await request.post("/api/portfolio/reset");
  expect(reset.ok()).toBeTruthy();
  await page.goto("/");
  await expect(page.getByTestId("status-dot")).toHaveAttribute("title", "connected");
});

test("missing token: chat shows a clear error and the rest of the app works", async ({ page }) => {
  await expect(page.getByTestId("cash")).toHaveText("$10,000.00");
  await page.getByLabel("chat message").fill("hello");
  await page.getByRole("button", { name: "Send" }).click();
  await expect(page.getByTestId("chat-error")).toContainText("missing ANTHROPIC_AUTH_TOKEN");
  await expect(page.getByTestId("watch-AAPL")).toContainText("$");
  await page.getByLabel("trade ticker").fill("AAPL");
  await page.getByLabel("trade quantity").fill("1");
  await page.getByRole("button", { name: "Buy" }).click();
  await expect(page.getByTestId("pos-AAPL")).toBeVisible();
});
