# Stage 3 report

## 1 Status
PASS

## 2 What was built
- Static front end in web/ served by FastAPI at /: index.html, css/theme.css, js modules (state, api, map, panel, main).
- Leaflet map with OSM tiles + attribution, opens on study-area bounds, panning limited to region + margin, min zoom fills screen.
- Study-area outline from web/data/study_area.geojson; Turf click check; marker + L.circle (radius in metres); AbortController API call; not-shown/outside toasts.
- 340 px side panel: radius slider (1-20 km, default 5) with radius/diameter/live cell count; month slider + dropdown (2005-01..2027-12, default 2026-11) with estimate/forecast badge; 300 ms debounce.
- URL hash state (lat, lon, radius, month) written on change and restored on load; raw API summary as plain text.
- Vendored Leaflet, proj4, Turf in web/vendor. Test server auto-starts on a free port.

## 3 Test results

| Test | What it proves | Result |
|---|---|---|
| test_load_no_console_errors_and_tiles | page loads, no console errors, OSM tiles requested, outline layer present | PASS |
| test_click_interior_marker_and_circle_radius | interior click places marker + circle radius 5000 m = slider | PASS |
| test_slider_updates_circle_and_count | radius 1/5/20 updates circle + cell count (4/76/1252) | PASS |
| test_click_outside_shows_message_no_marker | outside click shows toast, no marker | PASS |
| test_click_notshown_shows_api_message | not-shown cell shows API message | PASS |
| test_fast_drag_no_stale_result | fast 1->20 drag leaves final radius 20, no stale result | PASS |
| test_month_badges | 2024-01 estimate, 2024-02 forecast badge | PASS |
| test_reload_with_hash_restores | hash reload restores point, radius 7, month 2018-11 | PASS |
| hash.test.js (7 tests) | hash parse/serialise, garbage + clamp handling | PASS |
| test_api.py (8 tests) | stage 2 API still passes | PASS |
| test_data.py (7 tests) | stage 1 data still passes | PASS |

Totals: 23 Python passed, 0 failed; 7 JS passed, 0 failed. 30 total.

## 4 Measured numbers
- Cell counts (interior point): radius 1 = 4, radius 5 = 76, radius 20 = 1252.
- API perf radius 20 km: p50 = 58.0 ms, p95 = 65.0 ms, response size = 127021 bytes.
- Vendor sizes: leaflet.js 147552 B, proj4.js 135971 B, turf.js 547400 B, leaflet.css 14806 B.
- Node v24.14.0, npm 11.9.0, Python 3.10.11.

## 5 Deviations and assumptions
- Hash keys use full names lat/lon/radius/month (PRD example) rather than the short r/m from the v2 prompt; unit + e2e tests cover this. Recorded as assumption.
- Min zoom set to 6 and maxBounds to region + 0.35 deg margin; exact "fill screen" depends on viewport, fitBounds used on load.
- Not-shown test point found from data (first study & not_shown cell); outside point is 72E/27N (clearly outside outline).
- Python 3.10 used (3.11+ unavailable), consistent with stages 1-2.

## 6 Open problems
- node_modules committed in an earlier commit (bloat); not addressed here to avoid scope creep.
- npm audit reports 6 vulnerabilities in dev deps (vitest chain); runtime vendor libs unaffected.

## 7 Manual checks for me
1. Run `.\.venv\Scripts\python.exe -m uvicorn api.main:app --port 8000`
2. Open http://127.0.0.1:8000 and click inside the study area; check marker, circle and summary.
3. Drag radius slider to 1, 5, 20; check circle resizes and cell count updates.
4. Set month to 2024-01 then 2024-02; check badge changes estimate -> forecast.
5. Copy the URL hash, reload; check point/radius/month restore.

## 8 Files created or changed
- api/main.py (fixed MONTHS regression; moved StaticFiles mount after API routes)
- web/index.html, web/css/theme.css, web/js/main.js, web/js/state.js, web/js/api.js, web/js/map.js, web/js/panel.js
- tests/conftest.py, tests/fixtures.py, tests/e2e/test_3a.py, tests/hash.test.js
- package.json (vitest), package-lock.json