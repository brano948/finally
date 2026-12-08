# Deferred Items - Phase 02

## Flaky test: test_latest_snapshot_matches_valuation (found during 02-05)

- **File:** `backend/tests/services/test_valuation.py:87`
- **Symptom:** fails about 1 run in 5 with `Obtained: 10200.0, Expected: 9600.0`.
- **Pre-existing:** failed once on the HEAD bb14559 baseline before any 02-05 edit, and once more after Task 3.
- **Probable root cause (evidence):** the test reads the latest snapshot with `ORDER BY recorded_at DESC LIMIT 1`. `now()` is `datetime.now(UTC).isoformat()`, and on this Windows host 200,000 consecutive calls produced only 455 distinct timestamps (clock resolution about 15 ms). Three trades in quick succession can share a `recorded_at`, so the "latest" row is not deterministic. 10200.0 is the value after the second buy (cash 7800 plus 20 shares at 120 is 10200), which is the middle snapshot.
- **Not fixed:** outside the scope of 02-05 (no code in this plan changed snapshot timestamps or ordering). A fix would add a tie-breaker to the query or a monotonic timestamp. Same ordering assumption exists in `get_history` and in the 02-01 snapshot tests.
  status: acknowledged
