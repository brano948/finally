import { test as base, expect, APIRequestContext, Page } from "@playwright/test";

export const DEFAULT_TICKERS = [
  "AAPL", "GOOGL", "MSFT", "AMZN", "TSLA", "NVDA", "META", "JPM", "V", "NFLX",
];

export async function resetPortfolio(request: APIRequestContext) {
  const res = await request.post("/api/portfolio/reset");
  expect(res.ok()).toBeTruthy();
}

/** Test fixture that resets the portfolio before every test. */
export const test = base.extend<{ reset: void }>({
  reset: [
    async ({ request }, use) => {
      await resetPortfolio(request);
      await use();
    },
    { auto: true },
  ],
});

export { expect };

export function parseUsd(text: string | null): number {
  return Number((text ?? "").replace(/[$,]/g, ""));
}

async function trade(page: Page, button: string, ticker: string, qty: string) {
  await page.getByTestId("trade-ticker").fill(ticker);
  await page.getByTestId("trade-quantity").fill(qty);
  await page.getByTestId(button).click();
}

export const buy = (page: Page, ticker: string, qty: string) =>
  trade(page, "trade-buy", ticker, qty);

export const sell = (page: Page, ticker: string, qty: string) =>
  trade(page, "trade-sell", ticker, qty);
