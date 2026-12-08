---
phase: 07-container-scripts-and-e2e
review: 07-REVIEW.md
critical: 0
warning: 4
info: 6
---

# Phase 7 review disposition

All findings are open; none fixed in this phase run. Advisory gate, nothing blocks.

| ID | Severity | Disposition | Note |
|---|---|---|---|
| WR-01 | warning | open | No guard stops BASE_URL pointing at port 8000 (tests reset the portfolio) |
| WR-02 | warning | open | e2e-containers.mjs build paths depend on cwd being test/ |
| WR-03 | warning | open | Stop scripts print "stopped" even when podman fails |
| WR-04 | warning | open | Untracked test/compose.test.yml binds 8000:8000 on all interfaces; needs user consent to delete |
| IN-01 | info | open | Image runs as root, no HEALTHCHECK |
| IN-02 | info | open | .containerignore excludes only root .env |
| IN-03 | info | open | globalSetup health fetch has no timeout |
| IN-04 | info | open | E2E ports duplicated across three files |
| IN-05 | info | open | start_mac.sh ignores unknown flags |
| IN-06 | info | open | Position-price-change assertion is timing dependent |
