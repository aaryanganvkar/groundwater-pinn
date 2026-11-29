import json
from pathlib import Path

import numpy as np
import zarr
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from pyproj import Transformer

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "data_build"

app = FastAPI()
app.add_middleware(GZipMiddleware, minimum_size=1000)
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost","http://127.0.0.1","http://localhost:3000","http://127.0.0.1:3000","http://localhost:5173","http://127.0.0.1:5173"], allow_methods=["*"], allow_headers=["*"])

Z = zarr.open(str(BUILD / "cube.zarr"), mode="r")
GRID = json.loads((BUILD / "grid.json").read_text())
META = json.loads((ROOT/"data_raw"/"metadata.json").read_text())
STUDY = np.load(BUILD / "study_area.npy").astype(bool)
NOTSHOWN = np.load(BUILD / "not_shown.npy").astype(bool)
ZONES = np.load(BUILD / "zone_id.npy").astype(np.int32)
DEPTH = Z["depth_m"]
RANGE = Z["range90_m"]
SPREAD = Z["spread_m"]

T1 = Transformer.from_crs("EPSG:4326","EPSG:32643",always_xy=True)

MONTHS = [m["month"] for m in GRID["months"]]
KIND = {m["month"]:m["kind"] for m in GRID["months"]}
MONTH_INDEX = {m:i for i,m in enumerate(MONTHS)}

# precompute grid coords
XS = (np.arange(271)*1000 + 484500.0).astype(np.float64)
YS = (np.arange(323)*1000 + 3184500.0).astype(np.float64)
XX, YY = np.meshgrid(XS, YS)  # shape (323,271)

def month_index(m):
    if m not in MONTH_INDEX:
        raise HTTPException(status_code=400, detail="month out of range")
    return MONTH_INDEX[m]

@app.get("/api/meta")
def meta():
    return {
        "model_version": META["model_version"],
        "accuracy": META["accuracy"],
        "disclaimers": META["disclaimers"],
        "months": GRID["months"],
        "grid": {"origin":{"x":GRID["origin"]["x"],"y":GRID["origin"]["y"]},"cell_m":GRID["cell_m"],"shape":GRID["shape"],"crs":GRID["crs"]},
    }

@app.get("/api/circle")
def circle(lat: float = Query(...), lon: float = Query(...), radius_km: float = Query(...), month: str = Query(...)):
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        raise HTTPException(status_code=400, detail="lat/lon out of range")
    if radius_km < 1 or radius_km > 20:
        raise HTTPException(status_code=400, detail="radius must be 1..20 km")
    mi = month_index(month)
    x,y = T1.transform(lon,lat)
    col = round((x - 484500.0)/1000.0)
    row = round((y - 3184500.0)/1000.0)
    if not (0 <= row < 323 and 0 <= col < 271) or not STUDY[row,col]:
        raise HTTPException(status_code=400, detail="click outside study area")
    if NOTSHOWN[row,col]:
        raise HTTPException(status_code=400, detail="cell not shown: foothills or water above ground")
    r_m = radius_km*1000.0
    margin = r_m + 1500.0
    # bounding box indices
    c0 = max(0, col - int(np.ceil(margin/1000)+1))
    c1 = min(271, col + int(np.ceil(margin/1000)+2))
    r0 = max(0, row - int(np.ceil(margin/1000)+1))
    r1 = min(323, row + int(np.ceil(margin/1000)+2))
    # slice
    sl = (slice(r0,r1), slice(c0,c1))
    dist = np.hypot(XX[sl]-x, YY[sl]-y)
    mask_window_study = STUDY[sl]
    mask_window_notshown = NOTSHOWN[sl]
    depth_window = np.asarray(DEPTH[mi][sl], dtype=np.float32)
    range_window = np.asarray(RANGE[mi][sl], dtype=np.float32)
    spread_window = np.asarray(SPREAD[mi][sl], dtype=np.float32)
    zone_window = ZONES[sl]
    # valid cells: study, not notshown, not nan, within margin
    valid = mask_window_study & (~mask_window_notshown) & (~np.isnan(depth_window)) & (dist <= margin)
    # dropped count: study cells in window within margin that are notshown or nan
    dropped = int((mask_window_study & (dist <= margin) & (mask_window_notshown | np.isnan(depth_window))).sum())
    inside_mask = valid & (dist <= r_m)
    valid & (dist > r_m)
    # build arrays
    rows_idx, cols_idx = np.where(valid)
    rows_idx = rows_idx + r0
    cols_idx = cols_idx + c0
    dist_valid = dist[valid]
    inside_flags = dist_valid <= r_m
    # gather
    easting = (484500.0 + cols_idx*1000.0).tolist()
    northing = (3184500.0 + rows_idx*1000.0).tolist()
    rowl = rows_idx.tolist()
    coll = cols_idx.tolist()
    depthl = depth_window[valid].tolist()
    rangel = range_window[valid].tolist()
    spreadl = spread_window[valid].tolist()
    zonel = zone_window[valid].tolist()
    inside_list = inside_flags.tolist()

    inside_depths = depth_window[valid & (dist <= r_m)]
    if inside_depths.size:
        mean_d = float(inside_depths.mean())
        min_d = float(inside_depths.min())
        max_d = float(inside_depths.max())
        inside_ranges = range_window[valid & (dist <= r_m)]
        mean_r = float(inside_ranges.mean())
    else:
        mean_d=min_d=max_d=mean_r=0.0
    zones_present = sorted({int(zonel[i]) for i in range(len(zonel)) if inside_list[i]})
    # valid area approx
    valid_cells_inside = int(inside_mask.sum())
    circle_area = np.pi*r_m*r_m
    valid_area = valid_cells_inside*1e6
    no_data_share = float(max(0.0, min(1.0, 1.0 - valid_area/circle_area)))
    summary = {
        "mean_depth": mean_d,
        "min_depth": min_d,
        "max_depth": max_d,
        "mean_range90": mean_r,
        "inside_count": int(inside_mask.sum()),
        "dropped_count": dropped,
        "no_data_share": no_data_share,
        "zones": zones_present,
        "month": month,
        "kind": KIND[month],
    }
    return {
        "cells": {
            "easting": easting, "northing": northing, "row": rowl, "col": coll,
            "depth": depthl, "range90": rangel, "spread": spreadl,
            "zone": zonel, "inside": inside_list,
        },
        "summary": summary,
    }

@app.get("/api/series")
def series(lat: float = Query(...), lon: float = Query(...), radius_km: float = Query(0)):
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        raise HTTPException(status_code=400, detail="lat/lon out of range")
    x,y = T1.transform(lon,lat)
    col = round((x - 484500.0)/1000.0)
    row = round((y - 3184500.0)/1000.0)
    if not (0 <= row < 323 and 0 <= col < 271) or not STUDY[row,col]:
        raise HTTPException(status_code=400, detail="click outside study area")
    if NOTSHOWN[row,col]:
        raise HTTPException(status_code=400, detail="cell not shown: foothills or water above ground")
    if radius_km==0:
        cells=[(row,col)]
    else:
        r_m=radius_km*1000.0
        # bounding box
        rr0=max(0,row-25); rr1=min(323,row+26); cc0=max(0,col-25); cc1=min(271,col+26)
        rows,cols=[],[]
        for rr in range(rr0,rr1):
            for cc in range(cc0,cc1):
                cx=484500.0+cc*1000.0; cy=3184500.0+rr*1000.0
                if np.hypot(cx-x,cy-y)<=r_m and STUDY[rr,cc] and not NOTSHOWN[rr,cc]:
                    rows.append(rr); cols.append(cc)
        cells=list(zip(rows,cols))
    if not cells:
        return {"depth":[float('nan')]*276,"range90":[float('nan')]*276,"months":MONTHS}
    rr_arr = np.array([c[0] for c in cells])
    cc_arr = np.array([c[1] for c in cells])
    # orthogonal selection: all months x the chosen rows x the chosen cols
    dsub = np.asarray(DEPTH.get_orthogonal_selection((slice(None), rr_arr, cc_arr)), dtype=np.float32)
    rsub = np.asarray(RANGE.get_orthogonal_selection((slice(None), rr_arr, cc_arr)), dtype=np.float32)
    # dsub shape (276, ncells) when rows==cols length; if duplicates, take diagonal
    if dsub.ndim == 3:
        # orthogonal gives (276, nrr, ncc); pick matching pairs
        dsub = dsub[np.arange(276)[:,None], np.arange(len(cells))[None,:], np.arange(len(cells))[None,:]]
        rsub = rsub[np.arange(276)[:,None], np.arange(len(cells))[None,:], np.arange(len(cells))[None,:]]
    valid = ~np.isnan(dsub)
    depths = np.where(valid, dsub, np.nan)
    ranges = np.where(valid, rsub, np.nan)
    with np.errstate(invalid='ignore'):
        mean_d = np.nanmean(depths, axis=1)
        mean_r = np.nanmean(ranges, axis=1)
    return {"depth":mean_d.tolist(),"range90":mean_r.tolist(),"months":MONTHS}


from fastapi.staticfiles import StaticFiles

app.mount("/", StaticFiles(directory=str(ROOT/"web"), html=True), name="static")
