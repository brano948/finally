---
phase: 06
review: 06-REVIEW.md
titles: json
findings:
  - id: WR-01
    severity: warning
    disposition: fixed
    title: "Reset does not take the chat lock, so an in-flight chat turn can write after the reset"
  - id: WR-02
    severity: warning
    disposition: fixed
    title: "A non-finite quantity from the model can make `GET /api/chat` fail permanently"
  - id: WR-03
    severity: warning
    disposition: open
    title: "`attempt` only handles `AppError`, so one unexpected failure loses already-executed actions"
  - id: WR-04
    severity: warning
    disposition: open
    title: "Production client retries, contradicting the \"one request then stop\" behaviour the tests lock in"
  - id: WR-05
    severity: warning
    disposition: open
    title: "Stale or out-of-order history responses can overwrite newer state in ChatPanel"
  - id: WR-06
    severity: warning
    disposition: open
    title: "Stored history gives the model no record of executed or failed actions"
  - id: IN-01
    severity: info
    disposition: open
    title: "Chat-driven watchlist removal can leave a removed ticker selected"
  - id: IN-02
    severity: info
    disposition: open
    title: "Action records echo raw LLM input, not the normalised values that were executed"
  - id: IN-03
    severity: info
    disposition: open
    title: "Layout and duplication nits"
  - id: IN-04
    severity: info
    disposition: open
    title: "The dev-proxy timeout is shorter than the worst-case backend chat time"
open: 8
total: 10
recorded: 2026-11-23T09:10:33.127Z
---

# Phase 06: Code Review Disposition

| Finding | Severity | Disposition | Source |
|---------|----------|-------------|--------|
| WR-01 | warning | fixed | 831a1dd |
| WR-02 | warning | fixed | 0c487f8 |
| WR-03 | warning | open | - |
| WR-04 | warning | open | - |
| WR-05 | warning | open | - |
| WR-06 | warning | open | - |
| IN-01 | info | open | - |
| IN-02 | info | open | - |
| IN-03 | info | open | - |
| IN-04 | info | open | - |

Dispositions: `open` (recorded, not yet triaged), `fixed`, `skipped`, `deferred`.
Set `deferred` by hand and put the reason in the Source cell; both are preserved. A `|` in the reason is kept as prose and escaped on the next run.
Re-running the gate keeps every row it can. A row the current review no longer reports is kept and its Source cell flagged, so a finding does not leave this record silently. ONE exception: when a finding id is REUSED by a different finding, the earlier decision cannot keep a row — the id is taken — and it is dropped. A RECORDED decision (anything but `open`) is named on the console when that happens; a row still at `open` is replaced silently, because `open` records no decision to lose.
