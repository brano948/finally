# Deferred items, phase 03

## Flaky test: tests/services/test_valuation.py::test_latest_snapshot_matches_valuation

- Found during: 03-02 Task 1 (full-suite run).
- Evidence it is pre-existing and unrelated to reset: fails 3/30 runs in isolation, 2/6 full-suite runs with `tests/api/test_reset_api.py` ignored, 2/6 with it. Neither the test nor `app/services/portfolio.py` / `snapshots.py` was modified by this phase.
- Symptom: `latest["total_value"]` (from `ORDER BY recorded_at DESC LIMIT 1`) is an earlier snapshot value (obtained 10200.0) instead of the final trade's snapshot.
- Hypothesis, not proven: consecutive snapshots in one test can share an identical `recorded_at` string (coarse Windows clock), so the DESC ordering is a tie and SQLite returns an arbitrary row. A fix would add a `rowid DESC` tiebreak to the query in the test, or to the history read in the service if it shares the ordering.
- Not fixed here: out of scope for 03-02 (scope boundary). Needs its own root-cause proof first.
  status: acknowledged
