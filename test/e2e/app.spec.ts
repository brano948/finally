import { expect, test, type Page } from "@playwright/test";

const money = async (page: Page, id: string) =>
  Number((await page.getByTestId(id).innerText()).replace(/[$,]/g, ""));

test.beforeEach(async ({ page, request }) => {
  await request.post("/api/portfolio/reset");
  await page.goto("/");
  await expect(page.getByTestId("status-dot")).toHaveAttribute("title", "connected");
});

async function buy(page: Page, ticker: string, qty: string) {
  await page.getByLabel("trade ticker").fill(ticker);
  await page.getByLabel("trade quantity").fill(qty);
  await page.getByRole("button", { name: "Buy" }).click();
}

test("fresh start: default watchlist, $10k, streaming prices", async ({ page }) => {
  for (const t of ["AAPL", "GOOGL", "MSFT", "AMZN", "TSLA", "NVDA", "META", "JPM", "V", "NFLX"]) {
    await expect(page.getByTestId(`watch-${t}`)).toBeVisible();
  }
  expect(await money(page, "cash")).toBe(10000);
  await expect(page.getByTestId("watch-AAPL")).toContainText("$");
});

test("add and remove a watchlist ticker", async ({ page }) => {
  await page.getByLabel("add ticker").fill("pypl");
  await page.getByRole("button", { name: "Add" }).click();
  await expect(page.getByTestId("watch-PYPL")).toBeVisible();
  await page.getByLabel("remove PYPL").click();
  await expect(page.getByTestId("watch-PYPL")).toHaveCount(0);
});

test("buy then sell shares", async ({ page }) => {
  await buy(page, "AAPL", "5");
  await expect(page.getByTestId("pos-AAPL")).toBeVisible();
  expect(await money(page, "cash")).toBeLessThan(10000);
  await page.getByRole("button", { name: "Sell" }).click();
  await expect(page.getByTestId("pos-AAPL")).toBeVisible();
  await page.getByLabel("trade ticker").fill("AAPL");
  await page.getByLabel("trade quantity").fill("5");
  await page.getByRole("button", { name: "Sell" }).click();
  await expect(page.getByTestId("pos-AAPL")).toHaveCount(0);
});

test("insufficient cash shows an error", async ({ page }) => {
  await buy(page, "AAPL", "1000000");
  await expect(page.getByTestId("trade-message")).toContainText("cash");
});

test("heatmap and P&L chart render after a trade", async ({ page }) => {
  await buy(page, "MSFT", "2");
  await expect(page.getByTestId("heat-MSFT")).toBeVisible();
  const fill = await page.getByTestId("heat-MSFT").getAttribute("data-fill");
  expect(fill).toMatch(/^rgba\((63,185,80|248,81,73),/);
  await expect
    .poll(async () => Number(await page.getByTestId("pnl-chart").getAttribute("data-points")))
    .toBeGreaterThan(1);
});

test("mock chat: trade and watchlist add appear inline", async ({ page }) => {
  await page.getByLabel("chat message").fill("please buy something");
  await page.getByRole("button", { name: "Send" }).click();
  await expect(page.getByTestId("chat-action").first()).toContainText("Executed: buy 1 AAPL");
  await expect(page.getByTestId("pos-AAPL")).toBeVisible();
  await page.getByLabel("chat message").fill("add PYPL");
  await page.getByRole("button", { name: "Send" }).click();
  await expect(page.getByTestId("watch-PYPL")).toBeVisible();
});

test("removing a watchlist ticker keeps its position and price", async ({ page, request }) => {
  await buy(page, "NVDA", "1");
  await expect(page.getByTestId("pos-NVDA")).toBeVisible();
  await page.getByLabel("remove NVDA").click();
  await expect(page.getByTestId("watch-NVDA")).toHaveCount(0);
  const first = await page.getByTestId("pos-NVDA").innerText();
  await expect.poll(async () => page.getByTestId("pos-NVDA").innerText()).not.toBe(first);
  expect((await (await request.get("/api/portfolio")).json()).positions).toHaveLength(1);
});

test("reset restores cash, positions and watchlist", async ({ page }) => {
  await buy(page, "AAPL", "1");
  await page.getByLabel("remove MSFT").click();
  await page.getByRole("button", { name: "Reset portfolio" }).click();
  await expect(page.getByTestId("pos-AAPL")).toHaveCount(0);
  await expect(page.getByTestId("watch-MSFT")).toBeVisible();
  expect(await money(page, "cash")).toBe(10000);
});

test("SSE reconnects after the connection drops", async ({ page }) => {
  await page.route("**/api/stream/prices", (route) => route.abort());
  await page.reload();
  await expect(page.getByTestId("status-dot")).not.toHaveAttribute("title", "connected");
  await page.unroute("**/api/stream/prices");
  await expect(page.getByTestId("status-dot")).toHaveAttribute("title", "connected", {
    timeout: 20_000,
  });
});
