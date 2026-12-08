---
phase: 05-trading-terminal-frontend
reviewed: 2026-11-22T00:00:00Z
depth: standard
files_reviewed: 5
files_reviewed_list:
  - backend/app/frontend.py
  - backend/tests/api/test_frontend.py
  - frontend/__tests__/dashboard-errors.test.tsx
  - frontend/app/page.tsx
  - frontend/components/LoadBanner.tsx
findings:
  critical: 0
  warning: 3
  info: 2
  total: 5
  necessity: 0
status: issues_found
---

# Phase 5: Code Review Report

**Reviewed:** 2026-11-22
**Depth:** standard
**Files Reviewed:** 5
**Status:** issues_found

## Summary

Incremental review of the 05-09 / 05-10 gap-closure changes since `f68df1b`: the NUL-byte guard in the static fallback, the separate reset-failure banner, `loadError` now covering a rejected watchlist, and the new tests.

The NUL fix is correct for its stated case, but it is a one-off guard against one `resolve()` crash. The same call still raises on other inputs on the production runtime (Python 3.12, Linux). The reset and load banner logic is mostly sound, with a stale-banner state problem. The new tests are reasonable, with gaps.

## Warnings

### WR-01: Static fallback still crashes with a 500 on over-long path segments (incomplete NUL fix)

**File:** `backend/app/frontend.py:26-36`
**Issue:** `page_for` guards only the NUL character. `Path.resolve()` also raises `OSError` (`ENAMETOOLONG`, errno 36) when any path segment exceeds 255 bytes. I reproduced this in the project's runtime image, `python:3.12-slim` on Linux, with `(Path('/tmp').resolve() / ('a'*300)).resolve()`. That raised `OSError [Errno 36] File name too long`. `GET /<300 chars>` therefore raises inside the exception handler. The client gets a bare Starlette 500 instead of `index.html`, and the error contract breaks. It is the same defect class as the one the NUL guard fixes. The fix handles one symptom and not the cause, which is that `resolve()` and `is_file()` can raise `OSError` or `ValueError` on untrusted input. The handler already ran to get here, so the raise is unrecoverable. On Windows the same input does not raise, so local Windows test runs will not catch it.
**Fix:**
```python
def page_for(path: str) -> Path:
    """The static file the path names when it lies inside root, else the index."""
    try:
        candidate = (root / path.lstrip("/")).resolve()
        if candidate.is_relative_to(root) and candidate.is_file():
            return candidate
    except (OSError, ValueError):
        pass
    return index
```
This replaces the explicit `"\x00" in path` check, since `resolve()` raises `ValueError` for NUL and `OSError` for long names.

### WR-02: Reset-failure banner is never cleared by anything except Retry/Reset, and it masks a concurrent load error

**File:** `frontend/app/page.tsx:110-114`, `frontend/app/page.tsx:34-42`
**Issue:** `resetFailed` is cleared only inside `reset()`. If the reset fails and the user then trades, adds a ticker or removes one, `refresh()` runs and succeeds. The "Could not reset your portfolio." banner stays on screen indefinitely, stale and with a Retry that would wipe the account. The ternary also gives `resetFailed` priority over `loadError`. If a reset failure and a load failure coexist (for example the backend is down), the load error is hidden until the reset is retried. The second state is only partly misleading, but the stale banner is wrong. Retry on it re-runs a destructive reset the user may no longer intend.
**Fix:** Clear `resetFailed` on any successful refresh or any new user action, for example `setResetFailed(false)` at the top of `trade`, `addTicker` and `removeTicker`. Alternatively fold both into one state, `const [banner, setBanner] = useState<{message?: string; retry: () => void} | null>(null)`. The existing test "Retry on the reset message..." still passes with either approach.

### WR-03: Backend tests do not cover the over-long-segment crash that the same code path has

**File:** `backend/tests/api/test_frontend.py:106-118`
**Issue:** The NUL tests were added as regression cover, but no test exercises the other `resolve()` failure mode (WR-01). The test parametrisation is the only guard on the "any weird path serves index" behaviour. It leaves the neighbouring crash undetected, and it would pass on Windows regardless.
**Fix:** Add `"/" + "a" * 300` and `"/" + "/".join(["a" * 300] * 2)` to the parametrisation of `test_nul_byte_path_serves_index`. Rename the test, for example `test_unresolvable_path_serves_index`. It must run in the Linux container or CI to be meaningful.

## Info

### IN-01: LoadBanner is not announced to assistive technology

**File:** `frontend/components/LoadBanner.tsx:9-10`
**Issue:** The error text is a plain `div` and `span`, with no `role="alert"`. A screen-reader user is never told the load or reset failed. The button also lacks `type="button"`, which is harmless here but inconsistent if the banner is ever placed inside a form.
**Fix:** Add `role="alert"` to the wrapper `div` and `type="button"` to the button.

### IN-02: Index fallback also masks missing static assets with a 200 HTML response

**File:** `backend/app/frontend.py:40-41`
**Issue:** Every unknown non-API GET returns `index.html` with 200, including paths such as `/_next/static/chunks/missing.js` or `/foo.css`. A stale or missing asset then arrives as HTML with a 200 status, which causes confusing JS parse errors instead of a 404. The spec says unknown non-`/api` paths fall back to `index.html`, so this follows the spec. Restricting the fallback to extensionless paths is a cheap hardening that does not contradict it.
**Fix:** In `handler`, serve the index only when `Path(path).suffix == ""`. Otherwise fall through to `http_error_handler`. Note this changes the `/%00`-style test expectations, so treat it as optional.

---

_Reviewed: 2026-11-22_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
