import json
from pathlib import Path
import numpy as np
import zarr
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from pyproj import Transformer
import time

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "data_build"

app = FastAPI()
app.add_middleware(GZipMiddleware, minimum_size=1000)
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost","http://127.0.0.1","http://localhost:3000","http://127.0.0.1:3000","http://localhost:5173","http://127.0.0.1:5173"], allow_methods=["*"], allow_headers=["*"])

# load once
Z = zarr.open(str(BUILD / "cube.zarr"), mode="r")
GRID = json.loads((BUILD / "grid.json").read_text())
import json as _j
META = _j.loads((ROOT/"data_raw"/"metadata.json").read_text())
STUDY = np.load(BUILD / "study_area.npy")
NOTSHOWN = np.load(BUILD / "not_shown.npy")
ZONES = np.load(BUILD / "zone_id.npy")
DEPTH = Z["depth_m"]
RANGE = Z["range90_m"]
SPREAD = Z["spread_m"]

T1 = Transformer.from_crs("EPSG:4326","EPSG:32643",always_xy=True)
T2 = Transformer.from_crs("EPSG:32643","EPSG:4326",always_xy=True)

MONTHS = [m["month"] for m in GRID["months"]]
KIND = {m["month"]:m["kind"] for m in GRID["months"]}

def month_index(m):
    if m not in MONTHS:
        raise HTTPException(status_code=400, detail="month out of range")
    return MONTHS.index(m)

@app.get("/api/meta")
def meta():
    return {
        "model_version": META["model_version"],
        "accuracy": META["accuracy"],
        "disclaimers": META["disclaimers"],
        "months": GRID["months"],
        "grid": GRID["grid"] if "grid" in GRID else {"origin":{"x":GRID["origin"]["x"],"y":GRID["origin"]["y"]},"cell_m":GRID["cell_m"],"shape":GRID["shape"],"crs":GRID["crs"]},
    }

@app.get("/api/circle")
def circle(lat: float = Query(...), lon: float = Query(...), radius_km: float = Query(...), month: str = Query(...)):
    if radius_km < 1 or radius_km > 20:
        raise HTTPException(status_code=400, detail="radius must be 1..20 km")
    mi = month_index(month)
    x,y = T1.transform(lon,lat)
    # cell coords
    col = int(round((x - 484500.0)/1000.0))
    row = int(round((y - 3184500.0)/1000.0))
    if not (0 <= row < 323 and 0 <= col < 271):
        raise HTTPException(status_code=400, detail="click outside study area")
    if STUDY[row,col]==0:
        raise HTTPException(status_code=400, detail="click outside study area")
    if NOTSHOWN[row,col]==1:
        # determine reason
        # we don't have per-cell reason; infer from metadata rule
        raise HTTPException(status_code=400, detail="cell not shown: foothills or water above ground")
    r_m = radius_km*1000.0
    margin = r_m + 1500.0
    # bounding box
    c0 = max(0, col - int((margin/1000)+2))
    c1 = min(271, col + int((margin/1000)+2))
    r0 = max(0, row - int((margin/1000)+2))
    r1 = min(323, row + int((margin/1000)+2))
    inside_e=[]; inside_n=[]; inside_row=[]; inside_col=[]; inside_depth=[]; inside_range=[]; inside_spread=[]; inside_zone=[]; inside_flag=[]
    margin_e=[]; margin_n=[]; margin_row=[]; margin_col=[]; margin_depth=[]; margin_range=[]; margin_spread=[]; margin_zone=[]; margin_flag=[]
    dropped=0
    circle_area = np.pi*r_m*r_m
    valid_area=0.0
    for rr in range(r0,r1):
        for cc in range(c0,c1):
            cx = 484500.0 + cc*1000.0
            cy = 3184500.0 + rr*1000.0
            d = np.hypot(cx-x, cy-y)
            if d > margin:
                continue
            if STUDY[rr,cc]==0:
                continue
            if NOTSHOWN[rr,cc]==1:
                dropped += 1
                continue
            val = DEPTH[mi,rr,cc]
            if np.isnan(val):
                dropped += 1
                continue
            is_inside = d <= r_m
            # area contribution approx cell area
            if is_inside:
                valid_area += 1000*1000
            entry = (cx,cy,rr,cc,float(val),float(RANGE[mi,rr,cc]),float(SPREAD[mi,rr,cc]),int(ZONES[rr,cc]))
            if is_inside:
                inside_e.append(cx); inside_n.append(cy); inside_row.append(rr); inside_col.append(cc)
                inside_depth.append(float(val)); inside_range.append(float(RANGE[mi,rr,cc]))
                inside_spread.append(float(SPREAD[mi,rr,cc])); inside_zone.append(int(ZONES[rr,cc])); inside_flag.append(True)
            else:
                margin_e.append(cx); margin_n.append(cy); margin_row.append(rr); margin_col.append(cc)
                margin_depth.append(float(val)); margin_range.append(float(RANGE[mi,rr,cc]))
                margin_spread.append(float(SPREAD[mi,rr,cc])); margin_zone.append(int(ZONES[rr,cc])); margin_flag.append(False)
    # combine parallel arrays: inside then margin, with inside flag
    all_e = inside_e + margin_e
    all_n = inside_n + margin_n
    all_row = inside_row + margin_row
    all_col = inside_col + margin_col
    all_depth = inside_depth + margin_depth
    all_range = inside_range + margin_range
    all_spread = inside_spread + margin_spread
    all_zone = inside_zone + margin_zone
    all_inside = [True]*len(inside_e) + [False]*len(margin_e)

    depths = np.array(inside_depth, dtype=float)
    if depths.size:
        mean_d = float(depths.mean())
        min_d = float(depths.min())
        max_d = float(depths.max())
        mean_r = float(np.mean(inside_range)) if inside_range else 0.0
    else:
        mean_d=min_d=max_d=mean_r=0.0
    zones_present = sorted(set(inside_zone))
    no_data_share = 1.0 - (valid_area / circle_area) if circle_area>0 else 0.0
    no_data_share = float(max(0.0,min(1.0,no_data_share)))
    summary = {
        "mean_depth": mean_d,
        "min_depth": min_d,
        "max_depth": max_d,
        "mean_range90": mean_r,
        "inside_count": len(inside_depth),
        "dropped_count": dropped,
        "no_data_share": no_data_share,
        "zones": zones_present,
        "month": month,
        "kind": KIND[month],
    }
    return {
        "cells": {
            "easting": all_e, "northing": all_n, "row": all_row, "col": all_col,
            "depth": all_depth, "range90": all_range, "spread": all_spread,
            "zone": all_zone, "inside": all_inside,
        },
        "summary": summary,
    }

@app.get("/api/series")
def series(lat: float = Query(...), lon: float = Query(...), radius_km: float = Query(0)):
    x,y = T1.transform(lon,lat)
    col = int(round((x - 484500.0)/1000.0))
    row = int(round((y - 3184500.0)/1000.0))
    if not (0 <= row < 323 and 0 <= col < 271) or STUDY[row,col]==0:
        raise HTTPException(status_code=400, detail="click outside study area")
    if NOTSHOWN[row,col]==1:
        raise HTTPException(status_code=400, detail="cell not shown: foothills or water above ground")
    if radius_km==0:
        cells=[(row,col)]
    else:
        r_m=radius_km*1000.0
        cells=[]
        for rr in range(max(0,row-22),min(323,row+22)):
            for cc in range(max(0,col-22),min(271,col+22)):
                cx=484500.0+cc*1000.0; cy=3184500.0+rr*1000.0
                if np.hypot(cx-x,cy-y)<=r_m and STUDY[rr,cc]==1 and NOTSHOWN[rr,cc]==0:
                    cells.append((rr,cc))
    depths=[]; ranges=[]
    for mi in range(276):
        ds=[DEPTH[mi,rr,cc] for rr,cc in cells if not np.isnan(DEPTH[mi,rr,cc])]
        rs=[RANGE[mi,rr,cc] for rr,cc in cells if not np.isnan(DEPTH[mi,rr,cc])]
        depths.append(float(np.mean(ds)) if ds else float('nan'))
        ranges.append(float(np.mean(rs)) if rs else float('nan'))
    return {"depth":depths,"range90":ranges,"months":MONTHS}
