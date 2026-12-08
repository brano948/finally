# Phase 5 — UI Review

**Audited:** 2026-11-22
**Baseline:** 05-UI-SPEC.md (approved 2026-11-20)
**Screenshots:** not captured (no dev server on 3000, 5173, 8080 or 8000; code-only audit)
**Interaction captures:** off (workflow.ui_interaction_capture is false); all interaction findings are code-derived

---

## Pillar Scores

| Pillar | Score | Key Finding |
|--------|-------|-------------|
| 1. Copywriting | 2/4 | Positions empty state reuses heatmap copy; main chart placeholders deviate from contract |
| 2. Visuals | 3/4 | Hierarchy and test hooks solid; positions rows not keyboard reachable, tooltips unstyled to Label size |
| 3. Color | 3/4 | Token use and accent reservation correct; hardcoded hex duplicates tokens in charts and heatmap |
| 4. Typography | 3/4 | Exactly 4 sizes and 2 weights (plus one stray font-normal); tooltips fall back to 14px |
| 5. Spacing | 2/4 | Panel empty states use 12px padding (p-3); rows not 32px; touch-target rule missed on Add/remove; mobile order wrong |
| 6. Experience Design | 3/4 | Load, error, reset, in-flight states well covered; layout order bug and missing narrow-screen contract |

**Overall: 16/24**

---

## Top 3 Priority Fixes

1. **Trade bar and Positions are in the wrong order** (`app/page.tsx:132-133`) — DOM is `PositionsTable` then `TradeBar`, with `lg:grid-rows-[2fr_1.2fr_1fr_auto]`. The contract says rows `[2fr_1.2fr_auto_1fr]` with the trade bar above Positions, and the same order on narrow screens. As built, the trade bar sits at the very bottom on desktop and after Positions when stacked. This is a BLOCKER-level contract deviation. Fix: swap the two elements and change the row template to `lg:grid-rows-[2fr_1.2fr_auto_1fr]`.
2. **Positions empty state shows the wrong copy** (`components/PositionsTable.tsx:26-27`) — it renders "No positions yet / Buy a ticker with the trade bar and it appears here." (the heatmap copy). The contract requires "No open positions / Enter a ticker and quantity in the trade bar, then press Buy." Both panels show identical text side by side. Fix: use the contract strings. Heatmap needs no change.
3. **Main chart empty and placeholder states deviate** (`components/MainChart.tsx:22-24`) — empty state triggers at 0 points, not fewer than 2, so a single point renders a lone dot instead of the empty state. Copy is a bare "Waiting for prices" with no heading and body. The no-ticker text is "Select a ticker from the watchlist to see its chart" but the contract says "Select a ticker to see its chart." Fix: show the heading "Waiting for prices" and body "The chart fills in as live prices arrive." when `points.length < 2`, and correct the no-ticker string.

Further fixes (4 to 8):
4. Touch targets below 1024px: the watchlist Add button (`Watchlist.tsx:159-165`) and the remove `x` (`Watchlist.tsx:63-72`) lack `min-h-11` and `min-w-11`. Only Reset, Buy, Sell and Retry have them.
5. Rows are not 32px: watchlist and positions cells use `py-1` (about 28px with 14px text and 1.5 line height) instead of `h-8`. The Add input and button are not `h-8` either.
6. Panel empty states use `p-3` (12px), which violates the "no 12px values remain" rule (`Heatmap.tsx:58`, `PositionsTable.tsx:25`, `MainChart.tsx:13`). Use `p-4`.
7. Main chart y-axis width is 64 (`MainChart.tsx:8`, contract 56). Tooltips on Main chart, P&L and Heatmap do not set a 12px font; Recharts defaults to 14px. The P&L tooltip also shows the value as whole dollars where the contract asks for local time plus value.
8. Positions rows are clickable but have no `tabIndex` or key handler (`PositionsTable.tsx:47-52`), so they are mouse-only. The `font-normal` class on `<th>` is the only third weight in use.

---

## Detailed Findings

### Pillar 1: Copywriting (2/4)
- WARNING `PositionsTable.tsx:26-27`: wrong empty heading and body (see fix 2).
- WARNING `MainChart.tsx:22-24`: no-ticker string and waiting state differ from the contract; no body line (see fix 3).
- PASS: `Loading watchlist...`, `No tickers on the watchlist` with its body, heatmap and P&L empty copy, `Reset portfolio`, status words, `market closed`, `Could not load your portfolio.` with `Retry`, and the network, 502 and 500 strings in `lib/api.ts:10-22` all match.
- Reset failure copy "Could not reset your portfolio." (`app/page.tsx:19`) is not in the contract but is reasonable and consistent.
- No generic "Submit/OK/Cancel" labels. Buy, Sell and Add are bare verbs by deliberate contract.

### Pillar 2: Visuals (3/4)
- Clear hierarchy: accent Display wordmark, Display total, Heading cash, uppercase muted panel titles; main chart gets the biggest row (2fr) and acts as focal point.
- Status dot is paired with a word and `title`. The remove control is a text `x` with `aria-label`. Test hooks (`watch-`, `heat-` with `data-fill`, `pnl-chart` with `data-points`, `main-chart`, `trade-message`, `status-dot`, `cash`, `total-value`, `positions`, `pos-`) are all present.
- WARNING: the positions table and heatmap empty states look identical when both are empty (same copy).
- WARNING: positions rows have no keyboard access or focus ring (fix 8). Sparkline and watchlist keyboard selection are implemented correctly.
- Layout order bug in fix 1 degrades the visual flow of the trade workflow.
- Visual checks for flash peak, heatmap label contrast and 1024/768 clipping could not be verified without a browser (spec backstops remain open).

### Pillar 3: Color (3/4)
- Accent use matches the reserved list: wordmark (`Header.tsx:22`), reconnecting dot, `market closed`, P&L line. Primary: main chart line, selected row tint and indicator, focus outlines (11 `primary` class uses in components). Purple only on Buy and Add. ChatPanel is not rendered (`grep` finds no use in `app/`).
- WARNING: raw hex values bypass tokens: `#0d1117` stroke (`Heatmap.tsx:26`), `#e6edf3` label (`Heatmap.tsx:28`), `#161b22` and `#30363d` tooltip styles (`MainChart.tsx:35`, `PnlChart.tsx:46`), `#3fb950`/`#f85149` in `Sparkline.tsx`, `#ecad0a`, `#209dd7`, `#8b949e` constants. They match the token values, so no visual drift, but a theme change would miss them. The `rgba(...)` heatmap fill is required by the contract and lives in `lib/`.
- Heatmap label contrast on tinted tiles unverified (spec flags it as a browser-pass item).

### Pillar 4: Typography (3/4)
- Distribution: `text-sm` x18, `text-xs` x12, `text-base` x4, `text-xl` x2. This is exactly the four declared sizes. Weights: `font-semibold` x11 and a single `font-normal` (positions headers). No `font-bold`.
- Numerals use `font-mono` with a global `tabular-nums` rule (`globals.css:24-26`). Tickers are semibold sans.
- WARNING: Recharts tooltip contents render at the library default (about 14px) rather than the 12px Label size (`MainChart.tsx:35`, `PnlChart.tsx:45`). The trade message is 12px as specified.
- Header label spans are `text-xs` while values are Display/Heading as specified.

### Pillar 5: Spacing (2/4)
- PASS: panel gap `gap-1`, outer `p-1`, header `px-4`, panel title `px-4`, trade bar `px-4`, status dot `h-3 w-3`, grid `minmax(320px,380px)_1fr`.
- WARNING: `p-3` (12px) on three empty states (fix 6); `px-3` on the Add button (`Watchlist.tsx:161`).
- WARNING: no `h-8` on table rows, the Add input and Add button (fix 5); Buy, Sell, and trade inputs are correct.
- WARNING: touch target rule incomplete for Add and remove (fix 4).
- WARNING: no per-panel minimum heights (Watchlist 320, Main chart 280, Heatmap 240, P&L 240, Positions 160) and no 720px minimum page height; only `min-h-32` and `min-h-40` on chart bodies. Below 1024px the `contents` wrapper plus `min-h-0` can let panels collapse. Header wrap is handled via `flex-wrap`.
- BLOCKER-level order issue from fix 1 (rows and stacking order).
- No arbitrary pixel values beyond the contract's sparkline size.

### Pillar 6: Experience Design (3/4)
- PASS: loading (`Loading watchlist...`, `--` in header), partial price (`--`), load-failure banner with Retry, separate reset failure banner, Reset disabled in flight, trade buttons disabled in flight with duplicate guard, 4s success message with timer cleanup, trade message `role="status"` and `aria-live`, add error cleared on keystroke, select-next on removing the selected ticker, trade bar remounted after reset (`key={resetCount}`), 30s history refetch, flash with 100ms hold and reduced-motion path, P&L chart baseline with `extendDomain` and dots under 3 points.
- WARNING: the add form's disabled state is correct, but the remove button has no pending guard, so rapid double clicks send two DELETEs (the second returns `not_in_watchlist` and shows an error).
- WARNING: `refresh()` sets `loadError` on any watchlist or portfolio failure but a history failure is silent (acceptable per contract).
- WARNING: positions not keyboard operable (fix 8).
- Stream state machine lives in `lib/usePrices.ts` (not deeply audited here); the three spec backstops (flash peak, stream drop, 1024/768 screenshots) remain unverified because no server was running.
- Registry audit: not applicable (no `components.json`, no third-party registry).

---

## Files Audited
- frontend/app/page.tsx, globals.css
- frontend/components/Header.tsx, Watchlist.tsx, Sparkline.tsx, Heatmap.tsx, PnlChart.tsx, MainChart.tsx, PositionsTable.tsx, TradeBar.tsx, Panel.tsx, LoadBanner.tsx
- frontend/lib/api.ts, flash.ts (via grep and partial read)
- 05-UI-SPEC.md (baseline)
