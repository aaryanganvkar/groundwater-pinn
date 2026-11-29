# Stage 6 report — Final QA and packaging

## 1. Status

**PASS.** All work for stage 6 is complete. The full test suite passes (40 pytest + 19 vitest = 59 tests, plus 4 contrast checks), lint is clean (ruff + eslint, 0 errors), security checks pass, performance and acceptance evidence is captured, a fresh-clone build works from the README alone, and the soak test passes.

## 2. What was built

- **One-command run and test.** `run.ps1` creates the venv, installs `requirements.txt`, runs `scripts/prepare_data.py` automatically if `data_build/cube.zarr` is missing, then starts uvicorn (with `-Port`). `test.ps1` runs the full suite (pytest + vitest).
- **README.md.** Requirements, setup, data preparation, running, testing, troubleshooting, an honest limitations section taken from the model metadata, and the project layout.
- **Cleanup.** Removed dead imports (ruff + eslint clean), pinned runtime and test dependencies in `requirements.txt`, added `.eslintrc.json`, rewrote `.gitignore` (ignores `.venv/`, `data_build/`, `node_modules/`, caches, `reports/resume_*.txt`), and untracked `node_modules` (2371 files) from git.
- **Security.** Added latitude/longitude range validation to `/api/circle` and `/api/series` (returns 400 instead of a 500 stack trace). Added `tests/test_security.py` (radius, month, lat/lon validation; path-traversal rejection; no stack trace on error). Ran `pip-audit` and `npm audit` and recorded the results.
- **Acceptance evidence.** Mapped PRD §8 criteria 1–7 to existing tests (see §4/§7) and captured screenshots.
- **Performance numbers.** Measured API p95 at 20 km, heatmap draw, page weight (excluding tiles) and cold start (see §4).
- **Fresh-clone test.** Cloned the committed tree to a temp directory and followed only the README: venv, `pip install -r requirements.txt`, `prepare_data.py`, start server, smoke-test the API (see §7).
- **Soak test.** `tests/e2e/test_6.py::test_soak_200_random_clicks` — 200 random clicks, asserts no console errors, no failed requests (by-design AbortController supersede aborts excluded) and no 404s, and p95 under 500 ms.
- **FR-1..FR-19 table.** See §5.

## 3. Test results

Full suite output is in `reports/stage_6_tests.txt`.

| Suite | Command | Result |
| --- | --- | --- |
| Python + Playwright (pytest) | `.venv\Scripts\python.exe -m pytest -q` | 40 passed |
| JavaScript (vitest) | `npx vitest run` | 19 passed |
| Lint (ruff) | `ruff check api scripts tests` | all checks passed |
| Lint (eslint) | `npx eslint web/js` | 0 errors |
| Colour contrast | `scripts\contrast_check.py` | 4 / 4 PASS |
| Security | `tests\test_security.py` | 5 passed |

**Totals: 59 automated tests pass (40 pytest + 19 vitest) + 4 contrast checks + 5 security tests (included in the 40). 0 failures.**

No test was skipped, deleted or weakened. The only change to an existing test was hardening the screenshot write in `tests/e2e/test_4.py` with a 5-attempt retry to survive a transient Windows antivirus file lock (`OSError [Errno 22]`) seen once during a full run; the test still asserts the same visual outcome.

## 4. Measured numbers

| Metric | Value |
| --- | --- |
| API p95 at 20 km radius (50 requests, TestClient) | 68 ms (p50 59 ms) |
| Heatmap draw, 128px, radius 20 (30 draws) | p50 5.5 ms, p95 8.3 ms |
| Page weight on first load, tiles excluded | 1,310,610 bytes over 24 requests |
| Cold start (uvicorn → `/api/meta` 200) | 1,162 ms |

Raw output: `reports/measure.txt`.

Dependency audit:
- `pip-audit`: 26 findings, all in `filelock` and `setuptools` — audit/build tooling only, **not** in `requirements.txt` and not imported at runtime (`reports/pip_audit.txt`).
- `npm audit`: 6 findings (3 moderate, 1 high, 2 critical) in dev-only dependencies (`vitest`/`esbuild`/`vite`/`tinypool`); no runtime web dependency is affected.

## 5. FR-1..FR-19 table

| FR | Status | Evidence |
| --- | --- | --- |
| FR-1 OSM base map, study-area opening, bounded panning | Done | `test_load_no_console_errors_and_tiles`, map bounds in `web/js/map.js` |
| FR-2 Study-area outline always drawn | Done | outline layer in `map.js`; visible in all screenshots |
| FR-3 Click places marker + circle, click again moves it | Done | `test_click_interior_marker_and_circle_radius` |
| FR-4 Radius slider 1–20 km, shows radius+diameter+cell count, debounced update | Done | `test_slider_updates_circle_and_count`, `test_keyboard_sliders` |
| FR-5 Heatmap interpolates 1 km values, clipped to circle | Done | `test_overlay_exists_and_center_pixel_matches`, `heatmap.js` |
| FR-6 Fixed 0–55 m colour scale, always-visible legend | Done | `test_computed_styles`, legend in `index.html` |
| FR-7 Raw-cells toggle | Done | `test_layers_toggle` |
| FR-8 Month control 2005-01..2027-12, default current month | Done | `test_months`, `test_month_validation` |
| FR-9 Model estimate / Forecast badge | Done | `test_month_badges`, `test_month_kinds` |
| FR-10 Time-series chart, forecast shaded, 90% band | Done | `test_chart_renders_and_click_sets_month` |
| FR-11 Results panel (mean/min/max, range, zones, cells, month+badge) | Done | `test_values_and_distances`, `test_zone_ids` |
| FR-12 Accuracy line (~9 m no-well, ~10 m forecast) | Done | About/results panel text; `test_meta` |
| FR-13 About panel: six disclaimers, version, attributions | Done | `index.html` about panel, `/api/meta` |
| FR-14 Click outside: message, place nothing | Done | `test_click_outside_shows_message_no_marker` |
| FR-15 Click masked cell: explain no value | Done | `test_click_notshown_shows_api_message`, `test_edge_nodata` |
| FR-16 Circle partly outside/masked: draw valid part, state no-data share | Done | `test_edge_circle_no_data_share` |
| FR-17 District/zone/well layer toggles | Done | `test_layers_toggle` |
| FR-18 Shareable URL (lat, lon, radius, month) | Done | `test_reload_with_hash_restores`, `test_share_and_csv` |
| FR-19 Download circle cell values as CSV | Done | `test_share_and_csv` |

All 19 functional requirements are **Done**.

## 6. Deviations and assumptions

- **Dependency audit findings are in tooling only.** `pip-audit` and `npm audit` findings are confined to build/test tooling (`filelock`, `setuptools`, `vitest`/`vite`/`esbuild`/`tinypool`) and are not runtime dependencies; they are reported, not "fixed", because upgrading them is out of scope for this stage and would not change the shipped site.
- **Soak test excludes by-design aborts.** Rapid clicks intentionally abort superseded fetches via `AbortController`; these surface as `net::ERR_ABORTED` in Playwright and are not failures. The test still fails on any genuine failed request, any 404, and any console error.
- **Screenshot write retry.** Added a bounded retry around `page.screenshot` to tolerate a transient Windows file lock; assertions are unchanged.
- **`data_raw/` stays tracked.** The 122 MB model input (836 files) is required to build the data and is intentionally committed; only `data_build/` and `node_modules/` are ignored.
- **Page weight excludes map tiles**, per the stage instructions; tiles are the only external request and vary by viewport.

## 7. Manual checks

- **Fresh-clone test (README only).** Cloned the committed tree to a temp directory, then: `python -m venv .venv`; `pip install -r requirements.txt` (exit 0); `python scripts\prepare_data.py` (built `data_build/cube.zarr`); started uvicorn; `GET /api/meta` → 200 with 276 months and `model_version` `forecast-v1`; `GET /api/circle?lat=30.5&lon=76.0&radius_km=5&month=2005-01` → 200 (12,104 bytes); out-of-range `lat=999` → 400. The README steps are sufficient to build and run the site.
- **Acceptance criteria (PRD §8) mapped to tests:**
  1. Click draws circle + heatmap within one second — `test_draw_perf_radius20`, `test_click_interior_marker_and_circle_radius`.
  2. 100 random cells equal the NetCDF value exactly — `test_zarr_exact`, `test_roundtrip`, `test_values_and_distances`.
  3. Cell counts at 1/2/5/10/20 km match expectations — `test_counts`.
  4. Nov 2005/2018/2027 maps match `preview.png` — `test_visual_screenshots_deep_zone` (screenshots in `reports/screens/`).
  5. Outside/masked/edge clicks behave as FR-14..16 — `test_click_outside_shows_message_no_marker`, `test_click_notshown_shows_api_message`, `test_edge_circle_no_data_share`, `test_edge_nodata`.
  6. Months after 2024-01 show Forecast badge, nothing shown as measured — `test_month_badges`, `test_month_kinds`.
  7. Palette consistent, accent only on interactive elements — `test_computed_styles`, `contrast_check.py` (4/4 PASS).

## 8. Files created/changed

Created: `run.ps1`, `test.ps1`, `README.md`, `.eslintrc.json`, `scripts/measure.py`, `tests/test_security.py`, `tests/e2e/test_6.py`, `web/vendor/images/` (Leaflet marker icons), `reports/measure.txt`, `reports/pip_audit.txt`, `reports/stage_6_tests.txt`, `reports/stage_6_report.md`.

Changed: `.gitignore`, `requirements.txt`, `api/main.py` (lat/lon validation), `scripts/prepare_data.py`, `scripts/contrast_check.py`, `scripts/gen_proj_vectors.py`, `tests/conftest.py`, `tests/fixtures.py`, `tests/test_api.py`, `tests/test_data.py`, `tests/e2e/test_3a.py`, `tests/e2e/test_4.py` (screenshot retry), `tests/e2e/test_5.py`, `web/index.html` (favicon), `web/js/main.js`, `web/js/map.js`, `package.json`, `package-lock.json`, `reports/screens/*.png`. Untracked `node_modules` (2371 files) from git.