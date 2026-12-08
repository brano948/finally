---
phase: 03
review: 03-REVIEW.md
titles: json
findings:
  - id: WR-01
    severity: warning
    disposition: open
    title: "`GET /api/watchlist` is a sync `def`, so it uses the shared reader connection from a worker thread"
  - id: WR-02
    severity: warning
    disposition: open
    title: "After reset on the Massive source, restored watchlist tickers have no price until the next poll"
  - id: WR-03
    severity: warning
    disposition: open
    title: "Unauthenticated, body-less destructive endpoint is triggerable cross-site"
  - id: IN-01
    severity: info
    disposition: open
    title: "`remove_ticker` takes a `cache` argument it never uses"
  - id: IN-02
    severity: info
    disposition: open
    title: "After reset the P&L history stays empty until the next 30 s tick"
  - id: IN-03
    severity: info
    disposition: open
    title: "`reset_portfolio` writes through `db.conn` implicitly, bypassing the yielded `conn`"
  - id: IN-04
    severity: info
    disposition: open
    title: "Lifespan shutdown skips `db.close()` if `source.stop()` raises"
  - id: IN-05
    severity: info
    disposition: open
    title: "Several tests are tautological or duplicated"
open: 8
total: 8
recorded: 2026-11-19T16:12:25.342Z
---

# Phase 03: Code Review Disposition

| Finding | Severity | Disposition | Source |
|---------|----------|-------------|--------|
| WR-01 | warning | open | - |
| WR-02 | warning | open | - |
| WR-03 | warning | open | - |
| IN-01 | info | open | - |
| IN-02 | info | open | - |
| IN-03 | info | open | - |
| IN-04 | info | open | - |
| IN-05 | info | open | - |

Dispositions: `open` (recorded, not yet triaged), `fixed`, `skipped`, `deferred`.
Set `deferred` by hand and put the reason in the Source cell; both are preserved. A `|` in the reason is kept as prose and escaped on the next run.
Re-running the gate keeps every row it can. A row the current review no longer reports is kept and its Source cell flagged, so a finding does not leave this record silently. ONE exception: when a finding id is REUSED by a different finding, the earlier decision cannot keep a row — the id is taken — and it is dropped. A RECORDED decision (anything but `open`) is named on the console when that happens; a row still at `open` is replaced silently, because `open` records no decision to lose.
