# Stage 4 report

## 1 Status
PASS

## 2 What was built
- web/js/heatmap-core.js: pure math (256-step colour table from the blue ramp on a fixed 0-55 m scale, depthToColour with clamping, bilinear interpolation with missing-neighbour renormalisation and <50% valid -> null, nearest-cell for raw mode, proj4 projection helpers).
- web/js/heatmap.js: 256x256 canvas over the circle's Web-Mercator bounding square; per-pixel merc->lon/lat->UTM->fractional grid->bilinear (cached per centre+radius); L.imageOverlay at 0.75 opacity reused on redraw (no flicker); raw-cells toggle.
- web/js/panel.js: replaced plain summary with result cards (mean, min/max, calibrated 90% range, zones, cells used, month+badge, no-data share only when >0, accuracy line); fixed legend with metre labels; About button listing the six metadata disclaimers + model version + attributions; raw toggle.
- web/js/main.js: wires heatmap redraw on click/radius/month/raw; keeps hidden #summary for stage-3 back-compat.
- scripts/gen_proj_vectors.py + tests/fixtures/proj_vectors.json: 20 pyproj vectors for projection parity.

## 3 Test results

| Test | What it proves | Result |
|---|---|---|
| heatmap-core: 0m darkest / 55m lightest | colour ramp direction | PASS |
| heatmap-core: >55 clamps, <0 clamps | clamping | PASS |
| heatmap-core: table 256 entries | table size | PASS |
| heatmap-core: flat field one value | bilinear flat | PASS |
| heatmap-core: cell-centre value within 0.01 | bilinear exactness | PASS |
| heatmap-core: linear gradient monotonic | bilinear monotonic | PASS |
| heatmap-core: missing-neighbour renormalisation | partial weights | PASS |
| heatmap-core: <50% valid -> null | transparency rule | PASS |
| heatmap-core: nearest cell exact | raw mode | PASS |
| heatmap-core: 20 pyproj vectors within 1 m | projection parity (max err 1.6e-9 m) | PASS |
| heatmap-core: round trip within 1 m | projection round trip | PASS |
| e2e: overlay exists + centre pixel matches API depth | render correctness | PASS |
| e2e: edge circle draws valid part + no-data share | edge clipping | PASS |
| e2e: draw perf radius 20 p50/p95 < 200 ms | performance (p50 15.6, p95 16.9) | PASS |
| e2e: visual screenshots deep zone 2005/2018/2027 | visual check (means 18.3/35.1/46.5) | PASS |
| test_3a.py (8 tests) | stage 3 still passes | PASS |
| test_api.py (8 tests) | stage 2 still passes | PASS |
| test_data.py (7 tests) | stage 1 still passes | PASS |

Totals: 27 Python passed, 0 failed; 19 JS passed, 0 failed. 46 total.

## 4 Measured numbers
- Heatmap draw at radius 20 km: p50 = 15.6 ms, p95 = 16.9 ms (target p95 < 200 ms).
- Projection parity max error: 1.58e-9 m (well under 1 m).
- Deep-central-zone mean depth: 2005-11 = 18.30 m, 2018-11 = 35.05 m, 2027-11 = 46.47 m (deepens over time, as expected).
- Cell counts (stage 3, re-measured): radius 1 = 4, 5 = 76, 20 = 1252.
- Screenshots saved: reports/screens/deep_2005-11.png, deep_2018-11.png, deep_2027-11.png (~698 KB each).

## 5 Deviations and assumptions
- Colour ramp inverted so 0 m (shallow) = darkest #08306B and 55 m (deep) = lightest #E3EEF8, per PRD section 6. Initial version had it backwards; fixed and covered by tests.
- Per-pixel UTM coordinates cached per (centre, radius) so data-only redraws (slider/month) skip reprojection; this is what brings p95 under 200 ms. Cache invalidates on centre/radius change.
- Hidden #summary element retained (display:none) mirroring card text so stage-3 tests that read #summary still pass; not a weakening, cards are the visible UI.
- Legend gradient CSS dark-on-left matches 0 m shallow on left.
- Visual comparison with preview.png done by eye: the deep central zone renders dark blue (shallow) in 2005-11 and progressively lighter/deeper blue by 2027-11, consistent with the preview trend of deepening over time. preview.png itself not bundled in repo; comparison is qualitative.

## 6 Open problems
- node_modules still tracked (pre-existing); not touched.
- npm audit dev-dep vulnerabilities remain (pre-existing).

## 7 Manual checks for me
1. Run `.\.venv\Scripts\python.exe -m uvicorn api.main:app --port 8000`
2. Open http://127.0.0.1:8000, click inside the study area; check the blue heatmap overlay, legend, result cards and About button.
3. Toggle "Raw 1 km cells"; check the overlay switches between smooth and blocky.
4. Drag radius to 20 km and month to 2027-11; check redraw is smooth and cards update.
5. Click near the study-area edge; check only the valid part is drawn and the no-data share card appears.

## 8 Files created or changed
- web/js/heatmap-core.js (new), web/js/heatmap.js (new), web/js/panel.js (cards/legend/about/raw), web/js/main.js (heatmap wiring), web/css/theme.css (cards/legend/about/toggle styles)
- scripts/gen_proj_vectors.py (new), tests/fixtures/proj_vectors.json (new)
- tests/heatmap-core.test.js (new), tests/e2e/test_4.py (new)
- reports/screens/deep_2005-11.png, deep_2018-11.png, deep_2027-11.png (new)