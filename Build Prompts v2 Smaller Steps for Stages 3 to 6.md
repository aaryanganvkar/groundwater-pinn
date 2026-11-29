# Build Prompts v2: Smaller Steps for Stages 3 to 6

The original prompts for stages 3 to 6 were too big for one agent session. This version cuts them into 13 short prompts (3a to 6b), each doing one job with its own tests and report. Stages 1 and 2 are already built and are not repeated here.

## How to use

- First finish the stage 2 fix and get a PASS report for it. Stage 3 builds on stage 2.
- Run the prompts in the order they appear. Wait for each report before starting the next.
- Prompt 3a adds new rules to PROJECT\_RULES.md, including a stricter status rule: PASS only when every listed test exists and passes. Anything unbuilt is INCOMPLETE.
- Each prompt is committed and tagged by its own name (stage-3a, stage-3b, and so on). The resume prompt I gave you earlier still works: write the interrupted prompt as 4b, for example, instead of a number.
- If a report is not PASS, paste it to me with the error text.
- If the agent says a prompt is still too large, tell me which one and I will split it again.

## Stage 3: map, click, circle, controls

### Prompt 3a: Map shell

```text
Re-read PROJECT_RULES.md, the PRD and the plan. This is stage 3a: the map shell only. No clicking yet.

First, append these rules to PROJECT_RULES.md:
- Environment: Windows with PowerShell, Python 3.10, virtual environment in .venv. Use forward slashes in commands (.venv/Scripts/python.exe). No bash-only tools and no Makefiles; use PowerShell scripts or Python scripts.
- Status rule: PASS only if every test listed in the prompt exists and passes and nothing listed is left unbuilt. Use INCOMPLETE when something listed is unbuilt or untested, PASS WITH ISSUES only when everything is built and tested but you found a minor problem (list it), and BLOCKED when you cannot continue. Never use PASS WITH ISSUES to cover missing work.
- Do only the current prompt. If you are running out of room, stop at a clean point, commit, and say exactly what remains.
- Timeouts: every pytest test 60 seconds, every Playwright test 30 seconds, so a hang fails instead of freezing.
- Substage routine, to run at the end of every prompt: run this prompt's tests plus a quick check of the earlier ones, save the raw output to reports/stage_Xx_tests.txt (use 2>&1 | Tee-Object so errors are captured), write reports/stage_Xx_report.md in the standard report format (keep it short, section 4 must hold the real numbers the prompt asks for), commit with the message 'stage Xx: <summary>', tag stage-Xx, print the report, and stop.

Then build:
1. Tooling. Report the node and npm versions. Run pip install pytest-playwright pytest-timeout, then playwright install chromium, and add both to the requirements. Add a pytest fixture that starts uvicorn on a free port in a subprocess, waits until /api/meta answers, and stops it afterwards.
2. Vendor Leaflet, proj4 and Turf into web/vendor (download with npm, copy the browser builds, the Leaflet CSS and its images). Report the file sizes.
3. Make the FastAPI app serve web/ at /. Create index.html, css/theme.css (basic colour tokens from section 6 of the plan) and js/main.js.
4. A Leaflet map with OpenStreetMap tiles and the OSM attribution. It opens on the study-area bounds, panning is limited to the region plus a margin, and the study-area outline is drawn from web/data/study_area.geojson.

Tests (tests/e2e/test_3a.py, Playwright):
- The page loads with no console errors.
- At least one OSM tile request is made.
- No request goes to any host except localhost and the OSM tile servers.
- The outline layer exists and its bounds match the GeoJSON bounds.
- The panning limit holds: try to drag far away and check that the map centre stays inside the limit.

Then do the substage routine.
```

### Prompt 3b: Clicking, marker and circle

```text
Re-read PROJECT_RULES.md. This is stage 3b: clicking. The radius is fixed at 5 km and there is no side panel yet.

Build:
- A click handler. Check the click against the study area with Turf. Outside: show a small message (toast) and place nothing. Inside: place a marker and an L.circle (radius in metres, 5000). A second click moves both instead of adding new ones.
- On a valid click, call /api/circle with lat, lon, radius_km=5 and month=2026-11, using an AbortController so a newer request cancels an older one. Keep the response in js/state.js. For a not-shown cell or any API error, show the message from the API in the toast.
- Show the raw summary as plain text in a box under the map for now.
- Create tests/fixtures.py that finds test points from the data, not by hand: an interior point whose neighbours within 22 km all have values, a point clearly outside the outline, and a not-shown cell.

Tests (tests/e2e/test_3b.py):
- An interior click shows a marker and a circle of 5000 m (read the layer radius), and the summary text appears.
- An outside click shows a toast and creates no marker.
- A not-shown click shows the API message.
- Two quick clicks leave only the second click's result on screen, and only one marker exists.
- The 3a tests still pass.

Then do the substage routine.
```

### Prompt 3c: Radius and month controls

```text
Re-read PROJECT_RULES.md. This is stage 3c: the side panel controls.

Build a 340 px side panel containing:
- A radius slider, 1 to 20 km, step 1, default 5. Show the radius, the diameter, and the live model-cell count (the inside count from the API).
- A month slider plus a dropdown, 2005-01 to 2027-12, default 2026-11, kept in sync. Show a badge: Model estimate for months up to 2024-01 and Forecast from 2024-02, taken from the month list in /api/meta.
- Dragging a slider updates the circle immediately, and the API call follows after a 300 ms debounce. The plain summary text stays.

Tests (tests/e2e/test_3c.py):
- Radius 1, 5 and 20 change the circle radius and the cell count (about 3 with 1 to 5 accepted, about 79 and about 1260, within 10 percent). Report the measured counts.
- Dragging fast from 1 to 20 leaves no stale result: the radius in the final API response is 20 and the summary matches it.
- Month 2024-01 shows the estimate badge and 2024-02 shows the forecast badge. 2005-01 and 2027-12 both work.
- The month slider and dropdown stay in sync.
- The 3a and 3b tests still pass.

Then do the substage routine.
```

### Prompt 3d: URL state and stage 3 wrap-up

```text
Re-read PROJECT_RULES.md. This is stage 3d: shareable state, then the stage 3 wrap-up.

Build:
- Write lat, lon, radius and month to the URL hash (for example #lat=..&lon=..&r=..&m=..) after every change, using history.replaceState. Restore on load: place the marker and circle, set both sliders and fetch the data. Garbage or out-of-range hash values must be ignored or clamped safely, with no console errors.

Tests:
- Node unit tests for hash parsing and serialising, including garbage input.
- End-to-end: reloading with a hash restores the point, radius and month. Out-of-range values are clamped or ignored without console errors.
- Then the full stage 3 run: every 3a to 3d test plus the stage 1 and 2 tests. The report must give the totals and the number of tests per prompt.

Then do the substage routine.
```

## Stage 4: heatmap

### Prompt 4a: Heatmap maths (no map yet)

```text
Re-read PROJECT_RULES.md and plan Phase 4. This is stage 4a: the heatmap maths only, as pure functions with no DOM and no Leaflet.

Create web/js/heatmap-core.js as an ES module that also runs in node:
- A colour table of 256 entries built from the ramp #E3EEF8 (deep water), #93BCE0, #3A78B8, #08306B (shallow water) on a fixed 0 to 55 m scale, clamped at both ends. Darker means shallower water.
- depthToColour(depth).
- Projection helpers with proj4: lon/lat to UTM 43N (EPSG:32643) and back, and Web Mercator to and from lon/lat.
- bilinearAt(easting, northing, cells): cells are the API parallel arrays. Find the fractional grid position (cell centres sit at half-cell offsets), interpolate from the four surrounding cells, renormalise the weights over the valid neighbours, and return null if less than 50 percent of the weight is valid.

Tests (node:test or vitest):
- A flat field gives one colour.
- A linear gradient gives monotonic lightness.
- At a cell centre the result equals that cell within 0.01.
- Missing-neighbour renormalisation works, and less than 50 percent valid weight gives null.
- 0 m is the darkest colour, 55 m is the lightest, and values above 55 or below 0 clamp.
- Projection parity: first generate tests/fixtures/proj_vectors.json with 20 points inside the study area using pyproj, then check that proj4 matches within 1 m. Report the maximum error. Round trips are within 1 m.

Then do the substage routine.
```

### Prompt 4b: Draw the heatmap on the map

```text
Re-read PROJECT_RULES.md and plan Phase 4. This is stage 4b: the overlay.

Build web/js/heatmap.js using heatmap-core.js:
- A canvas of about 256 x 256 px covering the circle's bounding square in Web Mercator. For each pixel inside the circle: pixel to lon/lat, to UTM, then bilinearAt, then the colour. Pixels outside the circle, or where the result is null, stay transparent.
- Add it as an L.imageOverlay at about 0.75 opacity, with the square's corner latitudes and longitudes as bounds. Reuse the same overlay on redraw so nothing flickers.
- A fixed legend in the panel: 0 to 55 m, labels in metres, with the note darker blue means shallower water.
- A raw-cells toggle that paints each pixel with its nearest cell's colour instead of interpolating.
- Redraw after every API response.

Tests (tests/e2e/test_4b.py):
- The overlay canvas exists and has non-transparent pixels.
- The overlay bounds equal the circle's bounding box in lat/lon.
- The pixel at the circle centre matches the colour for the API depth at the nearest cell, within tolerance (read the canvas).
- A pixel outside the circle is transparent.
- A circle near the study-area edge (find one) leaves some transparent pixels inside its bounds.
- With the raw toggle on, the centre pixel is exactly the nearest cell's colour.
- Draw time at radius 20 km: p50 and p95 over 30 draws (target p95 under 200 ms).
- No console errors, and the 3a to 3d tests still pass.

Then do the substage routine.
```

### Prompt 4c: Results cards, About, visual check

```text
Re-read PROJECT_RULES.md and the PRD sections 5 and 9. This is stage 4c.

Build:
- Replace the plain summary with result cards: mean, minimum and maximum depth; the mean plus or minus range, labelled calibrated 90% range; the zones in the circle; the cells used; the month with its badge; the share of the circle with no data (only when above 0); and the accuracy line: typical error about 9 m at places without a well and about 10 m for forecasts.
- An About button that opens a panel listing the six disclaimers from the metadata, the model version, and the data and OSM attributions.

Tests (tests/e2e/test_4c.py):
- The card values equal the API summary, rounded.
- The no-data share shows only when it is above 0.
- The accuracy line is present.
- The About panel opens and lists exactly six disclaimers.
- Visual check: find the cell with the greatest depth in 2027-11 (the deep central zone). With radius 20 km, take screenshots centred there for 2005-11, 2018-11 and 2027-11, and save them to reports/screens/. Report the API mean depth at that centre for the three months (it should deepen over time). Compare with preview.png by eye and describe what you see.
- Then run everything from stages 1 to 4 and report totals per prompt.

Then do the substage routine.
```

## Stage 5: finishing the interface

### Prompt 5a: Theme

```text
Re-read PROJECT_RULES.md and PRD section 6. This is stage 5a: theme only.

Apply the palette exactly: background #F5F2EC, main #2F3237 (header bar and text), secondary text #5C6068, borders #DAD5CA, accent #A85A25 (buttons, slider handles, circle outline, marker, focus ring), hover #8F4B1D, soft #EAD9C9, text on accent #F5F2EC. Use CSS variables from one place. The accent appears only on interactive elements, and blue appears only in the heatmap and its legend. Add a dark-grey header with the title and the About button, and a footer with the model version forecast-v1, the OSM attribution, and the note: model estimate, not measured data. Remove temporary styles.

Tests:
- A contrast script that checks accent text on the background, text on accent on the accent, and main grey on the background are each at least 4.5:1. Report the values.
- A computed-style test: the header background is #2F3237, the page background is #F5F2EC, buttons use the accent, and a list of non-interactive selectors does not use the accent colour.
- A desktop screenshot saved to reports/screens/.
- All earlier tests still pass.

Then do the substage routine.
```

### Prompt 5b: Time-series chart and layer toggles

```text
Re-read PROJECT_RULES.md and PRD FR-10 and FR-17. This is stage 5b.

Build:
- Vendor Chart.js into web/vendor. A time-series chart from /api/series: the circle's mean depth for all 276 months, the forecast period shaded, the 90% range as a band, and a marker on the current month. The depth axis points downward, so a high water table appears higher. Clicking the chart sets the month.
- Toggles for the districts, zones and wells layers from web/data. Use muted zone colours that do not clash with the heatmap.

Tests:
- The chart renders 276 points, the forecast shading starts at 2024-02, and the marker follows the month.
- Clicking the chart sets the month and the map updates.
- Each layer toggles on and off, and the number of drawn features matches the GeoJSON (16 districts, 4 zones, about 1,000 wells).
- No console errors, and all earlier tests still pass.

Then do the substage routine.
```

### Prompt 5c: Edge cases, errors, share and CSV

```text
Re-read PROJECT_RULES.md and PRD FR-14 to FR-16, FR-18 and FR-19. This is stage 5c.

Build:
- Friendly messages for a click outside the area, on a not-shown cell, and a circle partly outside or masked (state the share with no data).
- A loading indicator while data is fetched, and an error state with a retry button when the API fails.
- A share-link button that copies the URL.
- A CSV download of the circle's inside cells (easting, northing, lon, lat, depth, range90, spread, zone, month).

Tests:
- Each edge-case message appears in the right situation.
- Aborting the API route shows the error state, and retry then succeeds.
- The share link, opened in a fresh page, restores the same state.
- The CSV row count equals the inside cell count, and its values match the API.
- All earlier tests still pass.

Then do the substage routine.
```

### Prompt 5d: Responsive layout and accessibility

```text
Re-read PROJECT_RULES.md and PRD sections 6 and 7. This is stage 5d.

Build:
- Responsive layout: the panel becomes a bottom sheet under 768 px, and the page works at 360 px wide with no horizontal scrolling.
- Accessibility: both sliders work from the keyboard with a visible focus, aria labels on controls, all numbers also given as text, and reduced motion respected.

Tests:
- At 360 x 740 and 1366 x 768 there is no horizontal overflow, and the bottom sheet appears on the small screen. Save screenshots of both to reports/screens/.
- The tab order reaches both sliders, and the arrow keys change their values.
- Controls have accessible names (check with the Playwright accessibility snapshot).
- Then run every test from stages 1 to 5 and report totals per prompt.

Then do the substage routine.
```

## Stage 6: packaging and acceptance

### Prompt 6a: Packaging and quality

```text
Re-read PROJECT_RULES.md. This is stage 6a. Add no features.

Do:
- run.ps1 to start everything and test.ps1 to run all tests (Python and JavaScript), both working from a fresh PowerShell window.
- README.md covering what the site is, requirements, setup, preparing the data, running, testing, troubleshooting, and an honest limitations section copied from the metadata (error sizes, estimate versus forecast, not measured data).
- Remove dead code, pin versions, add a .gitignore (ignore data_build and the Zarr store), and lint with ruff for Python and eslint for JavaScript with zero errors.
- Security basics: validated inputs, no path traversal, no stack traces in error responses, limited CORS. Run pip-audit and npm audit and report the findings.

Tests: run test.ps1 end to end and report the totals. Check that the API rejects a path-traversal style input on every parameter.

Then do the substage routine.
```

### Prompt 6b: Final acceptance

```text
Re-read PROJECT_RULES.md, the PRD section 8 and section 5. This is stage 6b: the final acceptance run. Add no features.

Do:
- Run each acceptance criterion 1 to 7 from PRD section 8, one line each with evidence (numbers, test names, screenshots).
- Performance numbers: API p95 at 20 km, heatmap draw time, first-load page weight in bytes (excluding map tiles) and cold start time.
- Fresh-clone test: in a temporary folder, clone the repo, follow only the README, and confirm the app runs and the full test suite passes. Report every step the README was missing.
- Soak test: 200 random clicks with random radius and month through Playwright, with no console errors, no failed requests, and p95 under 500 ms.
- A table of PRD requirements FR-1 to FR-19, each marked Done, Partial or Not done, with one line of reason.

Then do the substage routine. This is the final report.
```
