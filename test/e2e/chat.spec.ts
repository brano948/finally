import { test, expect } from "./helpers";

test("mock chat: buy message executes a trade inline", async ({ page }) => {
  await page.goto("/");
  await page.getByTestId("chat-input").fill("Please buy some shares");
  await page.getByTestId("chat-send").click();
  await expect(page.getByTestId("chat-message-assistant").last()).toBeVisible();
  await expect(page.getByTestId("chat-trade-AAPL")).toHaveAttribute("data-status", "executed");
  await expect(page.getByTestId("position-row-AAPL")).toBeVisible();
});

test("mock chat: add ticker changes the watchlist", async ({ page }) => {
  await page.goto("/");
  await page.getByTestId("chat-input").fill("add PYPL");
  await page.getByTestId("chat-send").click();
  await expect(page.getByTestId("chat-watchlist-PYPL")).toHaveAttribute("data-status", "executed");
  await expect(page.getByTestId("watchlist-row-PYPL")).toBeVisible();
});

test("mock chat: plain message gets a text reply", async ({ page }) => {
  await page.goto("/");
  await page.getByTestId("chat-input").fill("hello there");
  await page.getByTestId("chat-send").click();
  await expect(page.getByTestId("chat-message-assistant").last()).toBeVisible();
});
