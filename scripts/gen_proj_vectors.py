import json
from pathlib import Path

from pyproj import Transformer

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "tests" / "fixtures" / "proj_vectors.json"
OUT.parent.mkdir(parents=True, exist_ok=True)

t_wgs_to_utm = Transformer.from_crs("EPSG:4326", "EPSG:32643", always_xy=True)
t_utm_to_wgs = Transformer.from_crs("EPSG:32643", "EPSG:4326", always_xy=True)

# 20 points inside the study area bounding box
pts = []
lons = [74.9, 75.2, 75.5, 75.8, 76.1, 76.4, 76.7, 77.0, 77.3, 77.59]
lats = [28.9, 29.3, 29.7, 30.1, 30.5, 30.9, 31.3, 31.65]
i = 0
for la in lats:
    for lo in lons:
        if i >= 20:
            break
        x, y = t_wgs_to_utm.transform(lo, la)
        pts.append({"lon": lo, "lat": la, "easting": x, "northing": y})
        i += 1
    if i >= 20:
        break

OUT.write_text(json.dumps(pts, indent=2))
print(f"wrote {len(pts)} vectors to {OUT}")