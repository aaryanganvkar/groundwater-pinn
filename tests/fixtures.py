"""Data-driven test points, found from the model data (no hand-picked coords)."""
import json
from pathlib import Path

import numpy as np
from pyproj import Transformer

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "data_build"

T_UTM_TO_WGS = Transformer.from_crs("EPSG:32643", "EPSG:4326", always_xy=True)
T_WGS_TO_UTM = Transformer.from_crs("EPSG:4326", "EPSG:32643", always_xy=True)

STUDY = np.load(BUILD / "study_area.npy").astype(bool)
NOTSHOWN = np.load(BUILD / "not_shown.npy").astype(bool)


def cell_to_lonlat(row, col):
    x = 484500.0 + col * 1000.0
    y = 3184500.0 + row * 1000.0
    lon, lat = T_UTM_TO_WGS.transform(x, y)
    return lon, lat


def interior_point(radius_cells=22):
    for row in range(radius_cells, 323 - radius_cells):
        for col in range(radius_cells, 271 - radius_cells):
            ok = True
            for rr in range(row - radius_cells, row + radius_cells + 1):
                for cc in range(col - radius_cells, col + radius_cells + 1):
                    if not STUDY[rr, cc] or NOTSHOWN[rr, cc]:
                        ok = False
                        break
                if not ok:
                    break
            if ok:
                lon, lat = cell_to_lonlat(row, col)
                return {"row": row, "col": col, "lon": lon, "lat": lat}
    raise RuntimeError("no interior point")


def outside_point():
    return {"lon": 72.0, "lat": 27.0}


def notshown_point():
    for row in range(323):
        for col in range(271):
            if STUDY[row, col] and NOTSHOWN[row, col]:
                lon, lat = cell_to_lonlat(row, col)
                return {"row": row, "col": col, "lon": lon, "lat": lat}
    raise RuntimeError("no not-shown point")