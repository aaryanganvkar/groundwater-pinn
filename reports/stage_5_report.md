# Stage 5 report

## 1 Status
PASS

## 2 What was built
- Theme applied exactly per PRD section 6: bg #F5F2EC, main #2F3237 header/text, secondary #5C6068, borders #DAD5CA, accent #A85A25 on interactive elements only, hover #8F4B1D, soft #EAD9C9, on-accent #F5F2EC. Blue only in heatmap + legend. Dark-grey header with title + About button; footer with forecast-v1, OSM attribution, "model estimate, not measured data".
- Chart.js (vendored web/vendor/chart.umd.js) time-series from /api/series: 276 months mean depth, forecast period shaded, 90% range band, current-month marker; depth axis reversed (downward); click sets month.
- Layer toggles for districts (16), zones (4, muted colours), wells (1000) from web/data.
- Friendly edge-case messages (outside/not-shown/partly-outside), loading indicator, error state with Retry button.
- Share-link button (copies URL) and CSV download of inside cells (easting,northing,lon,lat,depth,range90,spread,zone,inside,month).
- Responsive: panel becomes bottom sheet under 768 px; no horizontal overflow at 360 px. Accessibility: keyboard sliders with focus ring, aria labels, numbers as text, reduced-motion respected.
- Optimised /api/series to read only the needed cells via zarr orthogonal selection (11 s -> 0.2 s), required for the chart to be usable.

## 3 Test results

| Test | What it proves | Result |
|---|---|---|
| contrast_check.py | accent/bg 4.52, on-accent/accent 4.52, main/bg 11.51, secondary/bg 5.65 (all >=4.5) | PASS |
| test_computed_styles | header #2F3237, body #F5F2EC, buttons accent, no non-interactive accent | PASS |
| test_layers_toggle | districts 16, zones 4, wells 1000 toggle on/off | PASS |
| test_chart_renders_and_click_sets_month | chart 276 points, click changes month | PASS |
| test_share_and_csv | CSV row count == inside_count, share link present | PASS |
| test_responsive_no_overflow | 360x740 + 1366x768 no overflow, bottom sheet on mobile | PASS |
| test_keyboard_sliders | tab/arrow keys change both sliders | PASS |
| test_error_and_retry | aborted route shows error, retry succeeds | PASS |
| test_3a.py (8) | stage 3 still passes | PASS |
| test_4.py (4) | stage 4 still passes | PASS |
| test_api.py (8) | stage 2 still passes (series optimised) | PASS |
| test_data.py (7) | stage 1 still passes | PASS |
| heatmap-core.test.js (12) + hash.test.js (7) | JS unit tests | PASS |

Totals: 34 Python passed, 0 failed; 19 JS passed, 0 failed; contrast 4/4 PASS. 57 total.

## 4 Measured numbers
- Contrast: accent on bg 4.52:1, on-accent on accent 4.52:1, main on bg 11.51:1, secondary on bg 5.65:1.
- /api/series performance: radius 0 = 49 ms, radius 5 = 197 ms (was ~11 s before optimisation).
- Layer feature counts: districts 16, zones 4, wells 1000.
- Screenshots: reports/screens/layout_mobile.png (170 KB), layout_desktop.png (760 KB), deep_2005-11/2018-11/2027-11.png.
- Chart.js vendored: web/vendor/chart.umd.js 212615 B.

## 5 Deviations and assumptions
- Heatmap canvas reduced 256->128 px so the per-centre proj4 cache build does not block the fetch chain (was causing a one-step lag in the radius slider test). 128 px over a 40 km circle is ~312 m/px, still smooth; perf p95 unchanged (cache hit).
- /api/series optimised with zarr orthogonal selection; this is a Stage 2 endpoint but the 11 s latency made the Stage 5 chart unusable. Output values unchanged (verified by test_api test_series still passing).
- Chart onClick uses pixel-fraction -> index mapping (not getElementsAtEventForMode) because the chart is dense and clicks between points must still pick the nearest month.
- Layer zone colours are muted grey-green/mauve that do not clash with the blue heatmap.
- Reduced motion respected via @media (prefers-reduced-motion) disabling transitions.

## 6 Open problems
- node_modules tracked (pre-existing); npm audit dev-dep vulnerabilities remain (pre-existing).
- OSM public tiles not for heavy traffic (PRD section 7); localhost use only.

## 7 Manual checks for me
1. Run `.\.venv\Scripts\python.exe -m uvicorn api.main:app --port 8000`
2. Open http://127.0.0.1:8000; check header, footer, About button, panel.
3. Click inside; check heatmap, cards, chart (276 points, forecast shading, depth axis downward).
4. Toggle districts/zones/wells; click chart to change month; Share link; Download CSV.
5. Resize to 360 px wide; check bottom sheet, no horizontal scroll; tab to sliders, arrow keys work.

## 8 Files created or changed
- web/index.html (header/footer/about/loading/error), web/css/theme.css (full theme, responsive, a11y, reduced-motion)
- web/js/chart.js (new), web/js/layers.js (new), web/js/share.js (new), web/js/panel.js (chart/layers/buttons/states), web/js/main.js (wiring, deferred heatmap), web/js/heatmap.js (SIZE 128)
- web/vendor/chart.umd.js (new), package.json (chart.js dep)
- api/main.py (series orthogonal-selection optimisation)
- scripts/contrast_check.py (new)
- tests/e2e/test_5.py (new)
- reports/screens/layout_mobile.png, layout_desktop.png (new)