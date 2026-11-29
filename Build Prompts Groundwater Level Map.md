# Build Prompts: Groundwater Level Map

Six prompts that build the whole site when run in order inside a coding agent (such as Claude Code) opened on your project folder. Every prompt includes its own tests and ends with a standard report that you can paste back to me.

## How to use

- Run one prompt at a time, in order, and wait for its report before starting the next.
- If the report status is PASS, go on. If it says PASS WITH ISSUES or BLOCKED, paste the whole report and any error text to me and I will write a fix prompt.
- Every stage is committed and tagged (stage-1 to stage-6), so you can roll back with git if a later stage goes wrong.
- Prompt 1 writes a PROJECT\_RULES.md file that the other prompts rely on. If the agent's session is reset, start the next prompt with: Read PROJECT\_RULES.md and the files in reports/ first, then continue.
- When you paste a report to me, add one line saying what you saw that looked wrong, if anything.

## Prompt 1: Setup, rules and data preparation

```text
You are building the Groundwater Level Map website. Work in the current project folder.

Step 0, orient. List the project folder. Find and read: the PRD and the implementation plan files, metadata.json, and the model folder contents (water_level_monthly.nc, the five GeoJSON files, preview.png, the method summary PDF). Treat the PRD and the plan as the source of truth. Do not modify any original file. Copy the model files into data_raw/ and work from the copies.

Step 1, write PROJECT_RULES.md in the project root with these rules and follow them in every stage:
- Stack: Python 3.11+, FastAPI, xarray, Zarr, pyproj, rasterio, geopandas, numpy, pytest. Front end: Leaflet, proj4js, Turf.js, Chart.js, plain node or vitest unit tests, and Playwright for end-to-end tests. Free and open-source only. Vendor every JS library into web/vendor so nothing loads from a CDN. OpenStreetMap tiles are the only outside request.
- No mock or placeholder data anywhere. Real model data only.
- Do only the current stage. Do not start later stages.
- Never skip, delete or weaken a test to make it pass. If a test expectation looks wrong, say so in the report and leave the test failing.
- If something is ambiguous, pick the simplest option consistent with the PRD, record it under Deviations and assumptions, and continue. Ask me only if you are blocked.
- At the end of every stage: run the full test suite so far, save the raw output to reports/stage_N_tests.txt, write reports/stage_N_report.md in the report format below, commit with the message 'stage N: <summary>', tag it stage-N, print the report in full, and stop.
- Report format, exactly these sections: 1 Status (PASS, PASS WITH ISSUES or BLOCKED). 2 What was built (max 8 lines). 3 Test results (a table of test name, what it proves, result; then totals; then the full error output of every failure). 4 Measured numbers (counts, timings, sizes). 5 Deviations and assumptions. 6 Open problems. 7 Manual checks for me (3 to 6 short steps, including the exact command to run the app). 8 Files created or changed.

Step 2, set up: git init if needed, a virtual environment, a pinned requirements.txt, and the folder layout from the plan (data_raw, data_build, scripts, api, web, tests, reports).

Step 3, write scripts/prepare_data.py following Phase 1 of the plan:
- Load the NetCDF. Confirm 271 x 323 cells, 1000 m spacing, EPSG:32643 and 276 months from 2005-01 to 2027-12. Remember that y ascends (row 0 is the south edge) and that x and y are cell centres.
- Convert depth_m, head_m, spread_m and range90_m to float32 and write data_build/cube.zarr with chunks of about 12 months x 64 x 64.
- Rasterize onto the same grid, matching the y order: zone id (zones.geojson), a study-area flag (study_area.geojson) and a not-shown flag (not_shown.geojson). Store them in the Zarr or as .npy files.
- Write data_build/grid.json holding the origin, cell size, shape, CRS, the month list with its kind (estimate up to 2024-01, forecast from 2024-02) and the metadata the site needs (accuracy, disclaimers, model version).
- Copy the GeoJSON layers and metadata.json into web/data/.
- Make the script safe to re-run.

Step 4, write tests/test_data.py (pytest). They must check:
1. Grid shape, spacing, and the first and last cell-centre coordinates.
2. 276 months, of which 229 are estimate and 47 are forecast.
3. For 200 random (month, row, col) picks, the Zarr value equals the NetCDF value exactly for all four variables, and the NaNs match.
4. The number of cells with values is 34,574. Study-area cells are about 35,636. The not-shown raster accounts for the difference (about 1,062: 623 too high plus 439 water above ground). Report the actual numbers and fail only if they are off by more than 2 percent.
5. Every cell with a value has a zone id from 1 to 4. Report any that do not.
6. A round trip from lon/lat to UTM and back is within 1 m for 20 points inside the study area.
7. Running the script twice gives identical output.

Then do the stage-end routine from the rules.
```

## Prompt 2: API

```text
Re-read PROJECT_RULES.md, the PRD and the plan. This is stage 2, the API only. Do not touch the front end.

Build api/ with FastAPI, run by uvicorn on localhost:8000. It reads only data_build, and opens the Zarr lazily once at startup.
- GET /api/meta: model version, accuracy, disclaimers, the month list with kinds, and the grid info.
- GET /api/circle with lat, lon, radius_km and month (YYYY-MM). Convert to UTM with pyproj (always_xy). Select the cells inside the radius (inside set) and the cells from the radius to radius + 1.5 km (margin set). Drop cells without values. Return for each cell: easting, northing, row, col, depth, range90, spread, zone and an inside flag, as parallel arrays to keep the response small. Also return a summary: mean, min and max depth over the inside cells, mean range90, the count of inside cells, the count of dropped cells, the share of the circle area with no data, the zones present, and the month with its kind.
- GET /api/series with lat, lon and optional radius_km (default 0, meaning the clicked cell only): the mean depth and mean range90 for all 276 months.
- Validation with clear JSON error messages and correct status codes: radius outside 1 to 20, a month that is malformed or out of range, a click outside the study area (say so), a click on a not-shown cell (say why: foothills or water above ground), and missing parameters.
- gzip responses, long cache headers on data endpoints, CORS limited to localhost origins, and no file access driven by user input.

Write tests/test_api.py (pytest with TestClient):
1. /api/meta has all fields and 276 months.
2. Find a test centre programmatically where every cell within 22 km has a value. For radii 1, 2, 5, 10 and 20 km, the inside counts are about 3, 13, 79, 314 and 1260 (within 10 percent, except radius 1 where 1 to 5 is accepted). Report the actual counts.
3. For 100 random circles and months, every returned value equals the direct Zarr value, every inside cell is truly within the radius, and every margin cell is between the radius and radius + 1.5 km.
4. The summary mean equals the numpy mean of the inside depths.
5. 2024-01 is estimate and 2024-02 is forecast. 2005-01 and 2027-12 work. 2004-12 and 2028-01 return an error.
6. Every error case above returns the right status code and message.
7. A circle that crosses the study-area edge returns a non-zero no-data share and still works.
8. The series has 276 values, and its value for a month equals the circle value for that month.
9. Performance: 50 requests at radius 20 km. Report p50 and p95 (target p95 under 500 ms) and the response size with and without gzip.

Then do the stage-end routine.
```

## Prompt 3: Map, click, circle and radius slider

```text
Re-read PROJECT_RULES.md, the PRD and the plan. This is stage 3: the map shell. No heatmap yet.

Build a static front end in web/, served by the FastAPI app at / so one command runs everything.
- index.html, css/theme.css and JS modules for state, map, api and panel. Vendor Leaflet, proj4 and Turf into web/vendor.
- A Leaflet map with OpenStreetMap tiles and the OSM attribution. It opens on the study-area bounds, panning is limited to the region plus a margin, and the minimum zoom lets the region fill the screen.
- The study-area outline from web/data/study_area.geojson.
- Click handling. Check the click against the study area with Turf. Outside: show a short message and place nothing. Inside: place a marker and an L.circle (radius in metres) at the chosen radius. Clicking again moves them. Call /api/circle with an AbortController so a newer request cancels an older one. For a not-shown cell, show the message the API returns.
- A 340 px side panel with the radius slider (1 to 20 km, step 1, default 5) showing radius, diameter and the live model-cell count from the API, plus a month slider and dropdown (2005-01 to 2027-12, default 2026-11) with an estimate or forecast badge. Dragging a slider updates the circle at once and the data after a 300 ms debounce.
- State written to the URL hash (lat, lon, radius, month) and restored on load.
- Use the theme tokens from section 6 of the plan, a basic look for now.
- Show the raw API summary as plain text in the panel (mean, min, max, range, zones).

Write tests (start the server automatically). Use Playwright for the end-to-end ones:
1. The page loads with no console errors, tiles are requested, and the outline is visible.
2. Clicking a known interior point shows a marker and a circle, and the circle radius in metres matches the slider.
3. Moving the slider to 1, 5 and 20 updates the circle and cell count (about 3, 79 and 1260; 1 to 5 accepted for radius 1).
4. Clicking a point clearly outside the outline shows the message and creates no marker.
5. Clicking a not-shown cell (find one from the API) shows the message.
6. Dragging the slider quickly leaves no stale result: the final summary matches the final radius.
7. Month 2024-01 shows the estimate badge, and 2024-02 shows the forecast badge.
8. Reloading with a hash URL restores the point, radius and month.
9. Unit tests for hash parsing and serialising.

Then do the stage-end routine.
```

## Prompt 4: Heatmap renderer and results panel

```text
Re-read PROJECT_RULES.md, the PRD and the plan. This is stage 4: the heatmap. Follow Phase 4 of the plan precisely.

Build web/js/heatmap.js.
- Input: the API cell arrays (inside and margin), the radius and the centre. Output: a canvas added as an L.imageOverlay, clipped to the circle.
- The canvas is about 256 x 256 px over the circle's bounding square in Web Mercator. For each pixel inside the circle: pixel to lon/lat, then to UTM with proj4, then to a fractional grid position, then bilinear interpolation of depth from the four surrounding cell centres (cell centres sit at half-cell offsets). If a neighbour has no value, renormalise the weights over the valid ones, and make the pixel transparent if less than 50 percent of the weight is valid.
- Colour: a 256-step lookup built from the ramp #E3EEF8 (deep water), #93BCE0, #3A78B8, #08306B (shallow water), on a fixed 0 to 55 m scale, so darker blue means shallower water and a higher water table. Opacity about 0.75. A fixed legend with labels in metres.
- A raw-cells toggle that colours each pixel with its nearest cell instead of interpolating.
- Redraw on slider, month and click without flicker (reuse the overlay).

Replace the plain-text summary with result cards: mean, min and max depth; the mean plus or minus range, labelled calibrated 90% range; zones in the circle; cells used; the month with its badge; the share of the circle with no data (only when above 0); and the accuracy line (typical error about 9 m at places without a well, about 10 m for forecasts). Add an About button that opens the six disclaimers from the metadata.

Write tests:
1. Node unit tests for the heatmap math: a flat field gives one colour; a linear gradient gives a monotonic colour; at a pixel exactly on a cell centre the value equals that cell within 0.01; missing-neighbour renormalisation works; a pixel is transparent below 50 percent valid weight; pixels outside the circle are fully transparent.
2. Projection parity: generate 20 test vectors with pyproj into a JSON file, and check the browser proj4 code matches them within 1 m.
3. Colour scale: 0 m is the darkest, 55 m is the lightest, and values above 55 clamp.
4. End-to-end: after a click, the overlay canvas exists and has non-transparent pixels, and the pixel at the circle centre has the colour that matches the API depth there (within tolerance).
5. End-to-end: a circle near the study-area edge draws only the valid area and shows the no-data share.
6. Visual check: with Playwright, take screenshots at a centre in the deep central zone, radius 20 km, for 2005-11, 2018-11 and 2027-11, and save them to reports/screens/. Also report the mean depth the API gives for those three months at that centre (it should get deeper over time). Compare by eye with preview.png and describe what you see.
7. Performance: the heatmap draw time at radius 20 km, p50 and p95 over 30 draws (target p95 under 200 ms).

Then do the stage-end routine.
```

## Prompt 5: Theme, chart, layers and edge cases

```text
Re-read PROJECT_RULES.md, the PRD and the plan. This is stage 5: finish the interface per sections 5 to 7 of the PRD.

- Theme, applied exactly: background #F5F2EC, main #2F3237 (header bar and text), secondary text #5C6068, borders #DAD5CA, accent #A85A25 (buttons, slider handles, circle outline, marker, focus ring), hover #8F4B1D, soft #EAD9C9, text on accent #F5F2EC. The accent appears only on interactive elements, and blue appears only in the heatmap and its legend. A dark-grey header with the title and the About button.
- A time-series chart (Chart.js) from /api/series: the circle's mean depth for all 276 months, the forecast period shaded, the 90% range as a band, and a marker on the current month. The depth axis points downward so a high water table is visually higher. Clicking the chart sets the month.
- Layer toggles for districts, zones and wells (from web/data), with muted zone colours that do not clash with the heatmap.
- Friendly messages for the edge cases FR-14 to FR-16, a loading indicator, and an error state with a retry button if the API fails.
- A share-link button that copies the URL, and a CSV download of the circle's inside cell values.
- Responsive layout: the panel becomes a bottom sheet under 768 px, and the page works at 360 px wide with no horizontal scrolling.
- Accessibility: both sliders work from the keyboard with a visible focus, aria labels, numbers always given as text, and reduced motion respected.
- A footer with the model version forecast-v1, the OSM attribution and a short note: model estimate, not measured data.

Write tests:
1. A contrast script: accent text on the off-white background, off-white text on the accent, and main grey on the background must each be at least 4.5:1. Report the values.
2. A computed-style test: the header background is #2F3237, the page background is #F5F2EC, buttons use the accent, and no non-interactive element uses the accent colour.
3. End-to-end: each layer toggles on and off; the chart renders 276 points; clicking the chart sets the month and updates the map; the share link restores the state; the CSV row count equals the inside cell count and its values match the API.
4. End-to-end at 360 x 740 and at 1366 x 768: no horizontal overflow, a bottom sheet on mobile. Save screenshots of both to reports/screens/.
5. Keyboard: the tab order reaches both sliders and the arrow keys change their values.
6. Error handling: simulate an API failure (abort the route). The error state shows, and retry works.
7. Re-run every earlier test.

Then do the stage-end routine.
```

## Prompt 6: Final QA, packaging and acceptance

```text
Re-read PROJECT_RULES.md, the PRD and the plan. This is stage 6: final QA and packaging. Add no new features.

- One command to run everything (make run or run.sh) and one command to run all tests (make test). Write README.md covering what the site is, requirements, setup, preparing the data, running, testing and troubleshooting, plus an honest limitations section copied from the metadata (typical error sizes, estimate versus forecast, not measured data).
- Clean up: remove dead code, pin versions, add a .gitignore (ignore data_build and the Zarr store), and lint with ruff for Python and eslint for JavaScript with zero errors.
- Security basics: validated inputs, no path traversal, no stack traces in responses, limited CORS, and a dependency audit with pip-audit and npm audit (report the findings).
- A full acceptance run against section 8 of the PRD, one line per criterion (1 to 7) with evidence: numbers, test names, screenshots.
- Performance numbers: API p95 at 20 km, heatmap draw time, page weight on first load (bytes transferred, excluding map tiles) and the cold start time.
- A fresh-clone test: in a temporary directory, clone the repo, follow only the README, and confirm that the app runs and the full test suite passes. Report any step the README was missing.
- A soak test: 200 random clicks with random radius and month through Playwright, with no console errors, no failed requests and p95 under 500 ms.

The final report must also include a table of PRD requirements FR-1 to FR-19, marked Done, Partial or Not done, with one line of reason each.

Then do the stage-end routine.
```

## When something fails

Paste the full report and the exact error text into this chat, along with what you did to trigger it. I will reply with a short fix prompt for the agent. Please do not edit the tests or the PRD to make a failure go away, because the reports depend on them being honest.
