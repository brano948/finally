---
phase: 07-container-scripts-and-e2e
plan: 03
status: complete
requirements: [TEST-05, TEST-06, TEST-07, TEST-08]
---

# Plan 07-03 Summary: E2E specs

## Delivered
- `test/e2e/nokey.spec.ts` (new): missing-token test against the no-token container. The chat error names `missing ANTHROPIC_AUTH_TOKEN`; prices stream and a buy still works.
- `test/e2e/app.spec.ts` (edited): `points` helper; reset response asserted ok; exact `$10,000.00` cash checks; all ten rows contain `$`; main-chart points grow; P&L points rise after buy and sell; sell asserts cash up and `pos`/`heat` rows gone; chat asserts `Buying 1 AAPL for you.`; reset asserts ten watchlist rows; held-ticker poll timeout 15 s; no `waitForTimeout`.
- SSE test rewritten as fulfil-then-block (call counter plus `blocked` flag, no `unroute`).

## Verification
- `--project=nokey`: 1 passed. Mock project: 9 tests. `--repeat-each=2` over both projects: 20 passed (final run).

## Deviations
- The plan asserted title `disconnected` with `toHaveAttribute`. The state is transient: `usePrices.ts` flips to `disconnected` at 5 s, then back to `reconnecting` about 110 ms later when the retry opens. The first run failed 1 of 2 and a pure baseline run failed 8 of 8, confirmed with a MutationObserver probe (probe file removed). The test now uses `page.waitForFunction` with `polling: "raf"` for `disconnected`. App code unchanged.
- Containers were left running between runs and removed with `e2e:down` at the end.

## Flagged assumptions
- A-07-04: chat messages are ASCII only.
- A-07-05: P&L point counts can also rise from the 30-second snapshot loop, so those assertions are "greater than", not exact.
