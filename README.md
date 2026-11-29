# Groundwater Level Map (Punjab & Haryana)

A free, open-source localhost website for exploring modelled groundwater depth. Click anywhere inside the 16-district Punjab & Haryana study area, choose a circle radius (1–20 km, default 5 km) and a month (2005-01 to 2027-12), and see a blue heatmap of modelled depth to water inside the circle. Darker blue = shallower water (higher water table).

The site reads **precomputed model output** (a 1 km monthly grid). It does **not** run the neural network live and **nothing on it is measured data**.

## Requirements

- Windows with PowerShell (scripts are `.ps1`), or any OS with Python 3.10+.
- Python 3.10 or newer (developed on 3.10).
- Node.js 18+ and npm (only to run the JavaScript unit tests and to reinstall vendored libs).
- The model input file `data_raw/water_level_monthly.nc` plus the GeoJSON/metadata files in `data_raw/`. These are the delivered model files and are expected to be present (they are not regenerated).

## Setup

```powershell
# 1. Create the virtual environment and install Python dependencies
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt

# 2. Install the browser for Playwright (end-to-end tests)
.\.venv\Scripts\python.exe -m playwright install chromium

# 3. Install JavaScript dependencies (for the JS unit tests)
npm install
```

## Preparing the data

The one-off converter reads `data_raw/water_level_monthly.nc` and writes the Zarr store, mask rasters and copied GeoJSON into `data_build/` and `web/data/`:

```powershell
.\.venv\Scripts\python.exe scripts\prepare_data.py
```

This only needs to be run once (or when the model output changes). `run.ps1` runs it automatically if `data_build/cube.zarr` is missing.

## Running

One command builds the data if needed and starts the app:

```powershell
.\run.ps1
```

Then open <http://127.0.0.1:8000>. Use `-Port` to change the port:

```powershell
.\run.ps1 -Port 9000
```

## Testing

One command runs the full suite (Python `pytest` + JavaScript `vitest`):

```powershell
.\test.ps1
```

Individual suites:

```powershell
.\.venv\Scripts\python.exe -m pytest -v      # Python + Playwright end-to-end
npx vitest run                                 # JavaScript unit tests
.\.venv\Scripts\python.exe scripts\contrast_check.py   # colour-contrast checks
```

## Troubleshooting

- **`ModuleNotFoundError` / import errors** — the virtual environment is missing or incomplete. Re-run the setup steps above.
- **`data_build/cube.zarr` not found** — run `scripts\prepare_data.py` (or just `run.ps1`, which does it automatically).
- **Playwright `Executable doesn't exist`** — run `.\.venv\Scripts\python.exe -m playwright install chromium`.
- **Port already in use** — pass a different port: `.\run.ps1 -Port 9001`.
- **No map tiles** — OpenStreetMap tiles need an internet connection; the tiles are the only outside request.
- **Tests slow on first run** — the session-scoped server fixture and Playwright startup take a few seconds; this is normal.

## Limitations (honest, from the model metadata)

- **Model estimate, not measured data and not a live feed.** The map is a physics-informed neural network (PINN) output, version `forecast-v1`.
- **Typical error is large.** About 4.85 m near monitored wells, about 9.42 m at places with no well, and about 10.32 m for forecasts 1–5 years ahead — against a median depth of about 20.9 m.
- **Estimate vs forecast.** Months up to 2024-01 are model estimates; the 47 months from 2024-02 are forecasts driven by observed rainfall to 2026-10-27 and average rainfall after that. Real rain will differ.
- **Detail is about 1 km.** Inputs are on a 1 km grid; the map is smooth below that (the raw-cells toggle shows the 1 km cells).
- **90% range is calibrated, not a guarantee.** On the untouched test set it held the true depth about 84% of the time in the training years and about 70% afterwards.
- **Shallow water table only, inside the 16-district study area.** No S, T or pumping values are shown.
- **Public OSM tiles are not for heavy traffic.** This build uses OpenStreetMap standard tiles for local use; a public launch needs a free tile provider whose terms allow it, or self-hosted tiles.

## Project layout

- `data_raw/` — delivered model files (untouched).
- `data_build/` — generated Zarr store, mask rasters, `grid.json` (git-ignored).
- `scripts/prepare_data.py` — one-off NetCDF → Zarr converter.
- `api/main.py` — FastAPI app (`/api/meta`, `/api/circle`, `/api/series`) serving `web/` at `/`.
- `web/` — front end (Leaflet, proj4js, Turf.js, Chart.js vendored in `web/vendor`).
- `tests/` — pytest (data, API, security) and Playwright end-to-end tests; `tests/*.test.js` vitest unit tests.
- `reports/` — per-stage reports and raw test output.