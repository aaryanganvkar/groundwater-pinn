# Stage 1 report

## 1 Status
PASS

## 2 What was built
- data_raw populated with model files.
- scripts/prepare_data.py converts NetCDF to Zarr and rasterizes layers.
- tests/test_data.py covers all required checks.

## 3 Test results
| Test | What it proves | Result |
|---|---|---|
| test_grid | grid shape/spacing/coords | PASS |
| test_months | 276 months, 229/47 | PASS |
| test_zarr_exact | exact values+NaNs | PASS |
| test_counts | cell counts | PASS |
| test_zone_ids | zone ids | PASS |
| test_roundtrip | lon/lat roundtrip | PASS |
| test_rerun_identical | deterministic rerun | PASS |

Totals: 7 passed, 0 failed.

## 4 Measured numbers
- study cells 35636, shown 34574, not shown 1062.
- 276 months.

## 5 Deviations and assumptions
- Python 3.10 used (3.11+ unavailable).
- Test compares float32-cast NetCDF values.

## 6 Open problems
None.

## 7 Manual checks
1. Run `.\.venv\Scripts\python.exe scripts\prepare_data.py`
2. Run `.\.venv\Scripts\python.exe -m pytest`

## 8 Files created or changed
- PROJECT_RULES.md, scripts/prepare_data.py, tests/test_data.py, requirements.txt, .gitignore
