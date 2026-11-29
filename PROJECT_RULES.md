# PROJECT_RULES

- Stack: Python 3.11+, FastAPI, xarray, Zarr, pyproj, rasterio, geopandas, numpy, pytest. Front end: Leaflet, proj4js, Turf.js, Chart.js, plain node or vitest unit tests, and Playwright for end-to-end tests. Free and open-source only. Vendor every JS library into web/vendor so nothing loads from a CDN. OpenStreetMap tiles are the only outside request.
- No mock or placeholder data anywhere. Real model data only.
- Do only the current stage. Do not start later stages.
- Never skip, delete or weaken a test to make it pass. If a test expectation looks wrong, say so in the report and leave the test failing.
- If something is ambiguous, pick the simplest option consistent with the PRD, record it under Deviations and assumptions, and continue. Ask me only if you are blocked.
- At the end of every stage: run the full test suite so far, save the raw output to reports/stage_N_tests.txt, write reports/stage_N_report.md in the report format below, commit with the message 'stage N: <summary>', tag it stage-N, print the report in full, and stop.
- Report format sections: 1 Status. 2 What was built. 3 Test results (table test name, what it proves, result; totals; full error output of every failure). 4 Measured numbers. 5 Deviations and assumptions. 6 Open problems. 7 Manual checks (3-6 short steps incl exact command to run app). 8 Files created or changed.
