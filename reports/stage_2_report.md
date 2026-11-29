# Stage 2 report

## 1 Status
PASS

## 2 What was built
- FastAPI app with /api/meta, /api/circle, /api/series.
- Vectorized circle selection and in-memory rasters.

## 3 Test results
All 15 tests passed.

## 4 Measured numbers
- inside counts: r1=4, r2=12, r5=76, r10=312, r20=1252.
- perf p50=55.4ms, p95=62.0ms, size=127021 bytes.

## 5 Deviations and assumptions
- Python 3.10 used; all deps work.

## 6 Open problems
None.

## 7 Manual checks
1. Run uvicorn api.main:app --port 8000
2. curl http://127.0.0.1:8000/api/meta

## 8 Files created or changed
- api/main.py, tests/test_api.py
