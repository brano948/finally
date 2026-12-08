---
phase: 01
review: 01-REVIEW.md
titles: json
findings:
  - id: WR-01
    severity: warning
    disposition: fixed
    title: "write() leaves the connection stuck in a transaction if COMMIT fails"
  - id: WR-02
    severity: warning
    disposition: fixed
    title: "Reads on the shared connection see uncommitted data from an in-flight write() block"
  - id: IN-01
    severity: info
    disposition: open
    title: "Empty DB_PATH resolves to the current directory"
  - id: IN-02
    severity: info
    disposition: open
    title: "Connection leaks if db.init() raises"
  - id: IN-03
    severity: info
    disposition: open
    title: "basicConfig runs at import time of app.main"
  - id: IN-04
    severity: info
    disposition: open
    title: "Schema allows states the domain forbids"
  - id: IN-05
    severity: info
    disposition: open
    title: "users_profile has both id and user_id"
  - id: IN-06
    severity: info
    disposition: open
    title: "Tests of low value or brittle by design"
  - id: IN-07
    severity: info
    disposition: open
    title: "Minor documentation and hygiene items"
open: 7
total: 9
---

# Phase 01: Code Review Disposition

| Finding | Severity | Disposition | Source |
|---------|----------|-------------|--------|
| WR-01 | warning | fixed | commit fix(01) COMMIT moved into try; two regression tests |
| WR-02 | warning | fixed | separate WAL read connection; regression test |
| IN-01 | info | open | - |
| IN-02 | info | open | - |
| IN-03 | info | open | - |
| IN-04 | info | open | - |
| IN-05 | info | open | - |
| IN-06 | info | open | - |
| IN-07 | info | open | - |

Dispositions: `open` (recorded, not yet triaged), `fixed`, `skipped`, `deferred`.
