import json
import shutil
from pathlib import Path

import geopandas as gpd
import numpy as np
import xarray as xr
import zarr
from rasterio.features import rasterize
from rasterio.transform import Affine

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data_raw"
BUILD = ROOT / "data_build"
WEB = ROOT / "web"

def main():
    BUILD.mkdir(exist_ok=True)
    WEB.mkdir(exist_ok=True)
    (WEB / "data").mkdir(exist_ok=True)

    ds = xr.open_dataset(RAW / "water_level_monthly.nc")
    assert ds.dims == {"time":276,"y":323,"x":271} or tuple(ds.dims.values()) == (276,323,271)
    assert float(ds.res_m) == 1000.0
    x = ds.x.values; y = ds.y.values
    assert x[0] == 484500.0 and y[0] == 3184500.0
    assert x[-1] == 754500.0 and y[-1] == 3506500.0

    # Zarr
    zpath = BUILD / "cube.zarr"
    if zpath.exists():
        shutil.rmtree(zpath)
    # cast
    for v in ["depth_m","head_m","spread_m","range90_m"]:
        pass
    ds2 = ds[["depth_m","head_m","spread_m","range90_m"]].astype("float32")
    # rename? keep names
    ds2.to_zarr(zpath, mode="w", encoding={
        "depth_m":{"chunks":(12,64,64)},
        "head_m":{"chunks":(12,64,64)},
        "spread_m":{"chunks":(12,64,64)},
        "range90_m":{"chunks":(12,64,64)},
    })

    # rasterize layers
    transform = Affine(1000,0,484000,0,-1000,3507000)
    shape = (323,271)
    def rast(gjson_path, value_col=None, fill=1):
        gdf = gpd.read_file(gjson_path).to_crs("EPSG:32643")
        if value_col:
            shapes = [(geom, val) for geom, val in zip(gdf.geometry, gdf[value_col])]
        else:
            shapes = [(geom, fill) for geom in gdf.geometry]
        arr = rasterize(shapes, out_shape=shape, transform=transform, fill=0, dtype="int32")
        arr = np.flipud(arr)
        return arr

    zones = rast(RAW/"zones.geojson", value_col="zone")
    study = rast(RAW/"study_area.geojson", fill=1)
    notshown = rast(RAW/"not_shown.geojson", fill=1)

    np.save(BUILD/"zone_id.npy", zones.astype("int32"))
    np.save(BUILD/"study_area.npy", study.astype("int8"))
    np.save(BUILD/"not_shown.npy", notshown.astype("int8"))

    # store in zarr as arrays
    z = zarr.open(str(zpath), mode="a")
    z.create_dataset("zone_id", data=zones, overwrite=True)
    z.create_dataset("study_area", data=study, overwrite=True)
    z.create_dataset("not_shown", data=notshown, overwrite=True)

    # grid.json
    with open(RAW/"metadata.json") as f:
        meta = json.load(f)
    months = [str(t)[:7] for t in ds.time.values.astype("datetime64[M]")]
    kind_map = meta["time"]["kind"]
    month_list = [{"month":m, "kind": kind_map.get(m,"estimate")} for m in months]
    grid = {
        "origin": {"x":484000.0,"y":3184000.0},
        "cell_m": 1000,
        "shape": [323,271],
        "crs": "EPSG:32643",
        "months": month_list,
        "metadata": meta,
    }
    with open(BUILD/"grid.json","w") as f:
        json.dump(grid, f, indent=2)

    # copy geojson + metadata to web/data
    for name in ["zones.geojson","study_area.geojson","not_shown.geojson","districts.geojson","wells.geojson","metadata.json"]:
        shutil.copy2(RAW/name, WEB/"data"/name)

    print("done")

if __name__ == "__main__":
    main()
