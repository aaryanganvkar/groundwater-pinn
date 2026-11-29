import json, hashlib, subprocess, sys
from pathlib import Path
import numpy as np
import xarray as xr
import zarr

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "data_build"
RAW = ROOT / "data_raw"

def test_grid():
    ds = xr.open_dataset(RAW/"water_level_monthly.nc")
    assert ds.sizes["y"]==323 and ds.sizes["x"]==271
    assert float(ds.res_m)==1000.0
    assert ds.x.values[0]==484500.0 and ds.y.values[0]==3184500.0
    assert ds.x.values[-1]==754500.0 and ds.y.values[-1]==3506500.0

def test_months():
    grid = json.loads((BUILD/"grid.json").read_text())
    months = grid["months"]
    assert len(months)==276
    est = sum(1 for m in months if m["kind"]=="estimate")
    fc = sum(1 for m in months if m["kind"]=="forecast")
    assert est==229 and fc==47

def test_zarr_exact():
    ds = xr.open_dataset(RAW/"water_level_monthly.nc")
    z = zarr.open(str(BUILD/"cube.zarr"), mode="r")
    rng = np.random.default_rng(0)
    for _ in range(200):
        t = int(rng.integers(0,276)); r=int(rng.integers(0,323)); c=int(rng.integers(0,271))
        for var_nc, var_z in [("depth_m","depth_m"),("head_m","head_m"),("spread_m","spread_m"),("range90_m","range90_m")]:
            a = np.float32(ds[var_nc].values[t,r,c])
            b = z[var_z][t,r,c]
            if np.isnan(a):
                assert np.isnan(b)
            else:
                assert a == b, (a,b)

def test_counts():
    study = np.load(BUILD/"study_area.npy")
    notshown = np.load(BUILD/"not_shown.npy")
    z = zarr.open(str(BUILD/"cube.zarr"), mode="r")
    depth = z["depth_m"][:]
    hasval = ~np.isnan(depth[0])  # any month? use first? better count cells with value in any month
    # cells with values: cells that have non-nan in at least one month
    hasval_any = ~np.isnan(depth).all(axis=0)
    n_val = int(hasval_any.sum())
    n_study = int(study.sum())
    n_notshown = int(notshown.sum())
    print("n_val",n_val,"n_study",n_study,"n_notshown",n_notshown)
    assert abs(n_val-34574)/34574 < 0.02
    assert abs(n_study-35636)/35636 < 0.02
    assert abs(n_notshown-1062)/1062 < 0.02

def test_zone_ids():
    zones = np.load(BUILD/"zone_id.npy")
    z = zarr.open(str(BUILD/"cube.zarr"), mode="r")
    depth = z["depth_m"][:]
    hasval_any = ~np.isnan(depth).all(axis=0)
    bad = []
    for idx in np.argwhere(hasval_any):
        r,c = idx
        zid = zones[r,c]
        if not (1<=zid<=4):
            bad.append((int(r),int(c),int(zid)))
    print("bad zone cells:", len(bad), bad[:10])
    assert len(bad)==0

def test_roundtrip():
    from pyproj import Transformer
    t1 = Transformer.from_crs("EPSG:4326","EPSG:32643",always_xy=True)
    t2 = Transformer.from_crs("EPSG:32643","EPSG:4326",always_xy=True)
    study = np.load(BUILD/"study_area.npy")
    # pick 20 points inside study area by scanning
    pts=[]
    for r in range(0,323,16):
        for c in range(0,271,16):
            if study[r,c]==1 and len(pts)<20:
                x=484500+c*1000; y=3184500+r*1000
                lon,lat = t2.transform(x,y)
                pts.append((lon,lat))
    assert len(pts)==20
    for lon,lat in pts:
        x,y = t1.transform(lon,lat)
        lon2,lat2 = t2.transform(x,y)
        # distance in meters approx
        import math
        # convert back diff
        dx = (lon-lon2)*111000*math.cos(math.radians(lat))
        dy = (lat-lat2)*111000
        assert math.hypot(dx,dy) < 1/111000*1  # within 1m approx? crude
    # better: check projected roundtrip within 1m
    for lon,lat in pts:
        x,y = t1.transform(lon,lat)
        lon2,lat2 = t2.transform(x,y)
        x2,y2 = t1.transform(lon2,lat2)
        assert math.hypot(x-x2,y-y2) < 1.0

def test_rerun_identical():
    import subprocess
    # hash outputs
    def hashes():
        h={}
        for p in [BUILD/"cube.zarr", BUILD/"grid.json", BUILD/"zone_id.npy"]:
            if p.is_dir():
                # hash file listing
                h[str(p)] = str(sorted(str(f) for f in p.rglob("*")))
            else:
                h[str(p)] = hashlib.md5(p.read_bytes()).hexdigest()
        return h
    before = hashes()
    subprocess.run([sys.executable, str(ROOT/"scripts/prepare_data.py")], check=True, cwd=ROOT)
    after = hashes()
    assert before == after
