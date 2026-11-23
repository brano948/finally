---
phase: 05
review: 05-REVIEW.md
titles: json
findings:
  - id: WR-01
    severity: warning
    disposition: fixed
    title: "Static fallback still crashes with a 500 on over-long path segments (incomplete NUL fix)"
  - id: WR-02
    severity: warning
    disposition: fixed
    title: "Reset-failure banner is never cleared by anything except Retry/Reset, and it masks a concurrent load error"
  - id: WR-03
    severity: warning
    disposition: fixed
    title: "Backend tests do not cover the over-long-segment crash that the same code path has"
  - id: IN-01
    severity: info
    disposition: fixed
    title: "LoadBanner is not announced to assistive technology"
  - id: IN-02
    severity: info
    disposition: open
    title: "Index fallback also masks missing static assets with a 200 HTML response"
  - id: WR-04
    severity: warning
    disposition: open
    title: "`Home` is a 110-line component that mixes data loading, four mutations and layout"
  - id: IN-03
    severity: info
    disposition: open
    title: "Layout test asserts class strings, not layout"
  - id: IN-04
    severity: info
    disposition: open
    title: "`CHART_Y_WIDTH` is exported but unused outside its file"
  - id: IN-05
    severity: info
    disposition: open
    title: "The default ticker \"AAPL\" is hardcoded in two places"
  - id: IN-06
    severity: info
    disposition: open
    title: "Missing assets return the index page with status 200"
open: 6
total: 10
recorded: 2026-11-22T21:50:52.297Z
---

# Phase 05: Code Review Disposition

| Finding | Severity | Disposition | Source |
|---------|----------|-------------|--------|
| WR-01 | warning | fixed | fbf4f53 |
| WR-02 | warning | fixed | d51f5ca |
| WR-03 | warning | fixed | fbf4f53 |
| IN-01 | info | fixed | d51f5ca |
| IN-02 | info | open | - |
| WR-04 | warning | open | - (not in the current review) |
| IN-03 | info | open | - (not in the current review) |
| IN-04 | info | open | - (not in the current review) |
| IN-05 | info | open | - (not in the current review) |
| IN-06 | info | open | - (not in the current review) |

Dispositions: `open` (recorded, not yet triaged), `fixed`, `skipped`, `deferred`.
Set `deferred` by hand and put the reason in the Source cell; both are preserved. A `|` in the reason is kept as prose and escaped on the next run.
Re-running the gate keeps every row it can. A row the current review no longer reports is kept and its Source cell flagged, so a finding does not leave this record silently. ONE exception: when a finding id is REUSED by a different finding, the earlier decision cannot keep a row — the id is taken — and it is dropped. A RECORDED decision (anything but `open`) is named on the console when that happens; a row still at `open` is replaced silently, because `open` records no decision to lose.
