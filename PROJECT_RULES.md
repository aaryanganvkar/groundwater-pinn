# PROJECT_RULES

- Stack: Python 3.11+, FastAPI, xarray, Zarr, pyproj, rasterio, geopandas, numpy, pytest. Front end: Leaflet, proj4js, Turf.js, Chart.js, plain node or vitest unit tests, and Playwright for end-to-end tests. Free and open-source only. Vendor every JS library into web/vendor so nothing loads from a CDN. OpenStreetMap tiles are the only outside request.
- No mock or placeholder data anywhere. Real model data only.
- Do only the current stage. Do not start later stages.
- Never skip, delete or weaken a test to make it pass. If a test expectation looks wrong, say so in the report and leave the test failing.
- If something is ambiguous, pick the simplest option consistent with the PRD, record it under Deviations and assumptions, and continue. Ask me only if you are blocked.
- At the end of every stage: run the full test suite so far, save the raw output to reports/stage_N_tests.txt, write reports/stage_N_report.md in the report format below, commit with the message 'stage N: <summary>', tag it stage-N, print the report in full, and stop.
- Report format, exactly these sections: 1 Status (PASS, PASS WITH ISSUES or BLOCKED). 2 What was built (max 8 lines). 3 Test results (a table of test name, what it proves, result; then totals; then the full error output of every failure). 4 Measured numbers (counts, timings, sizes). 5 Deviations and assumptions. 6 Open problems. 7 Manual checks for me (3 to 6 short steps, including the exact command to run the app). 8 Files created or changed.

- Environment: Windows with PowerShell, Python 3.10, virtual environment in .venv. Use forward slashes in commands (.venv/Scripts/python.exe). No bash-only tools and no Makefiles; use PowerShell scripts or Python scripts.
- Status rule: PASS only if every test listed in the prompt exists and passes and nothing listed is left unbuilt. Use INCOMPLETE when something listed is unbuilt or untested, PASS WITH ISSUES only when everything is built and tested but you found a minor problem (list it), and BLOCKED when you cannot continue. Never use PASS WITH ISSUES to cover missing work.
- Do only the current prompt. If you are running out of room, stop at a clean point, commit, and say exactly what remains.
- Timeouts: every pytest test 60 seconds, every Playwright test 30 seconds, so a hang fails instead of freezing.
- Substage routine, to run at the end of every prompt: run this prompt's tests plus a quick check of the earlier ones, save the raw output to reports/stage_Xx_tests.txt (use 2>&1 | Tee-Object so errors are captured), write reports/stage_Xx_report.md in the standard report format (keep it short, section 4 must hold the real numbers the prompt asks for), commit with the message 'stage Xx: <summary>', tag stage-Xx, print the report, and stop.
