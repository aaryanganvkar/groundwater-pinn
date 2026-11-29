"""Stage 6 measurements: API p95, heatmap draw, page weight, cold start."""
import json
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

import numpy as np
from pyproj import Transformer

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def free_port():
    s = socket.socket(); s.bind(("127.0.0.1", 0)); p = s.getsockname()[1]; s.close(); return p


def api_p95():
    from fastapi.testclient import TestClient
    from api.main import app
    STUDY = np.load(ROOT / "data_build/study_area.npy")
    NOT = np.load(ROOT / "data_build/not_shown.npy")
    t2 = Transformer.from_crs("EPSG:32643", "EPSG:4326", always_xy=True)
    for r in range(22, 300):
        for c in range(22, 249):
            if all(STUDY[rr, cc] and not NOT[rr, cc] for rr in range(r - 22, r + 23) for cc in range(c - 22, c + 23)):
                lon, lat = t2.transform(484500 + c * 1000, 3184500 + r * 1000)
                break
        else:
            continue
        break
    cl = TestClient(app)
    times = []
    for _ in range(50):
        t = time.time()
        cl.get("/api/circle", params={"lat": lat, "lon": lon, "radius_km": 20, "month": "2005-01"})
        times.append((time.time() - t) * 1000)
    times.sort()
    return {"p50": round(times[24], 1), "p95": round(times[47], 1)}


def cold_start():
    port = free_port()
    t0 = time.time()
    p = subprocess.Popen([sys.executable, "-m", "uvicorn", "api.main:app", "--host", "127.0.0.1", "--port", str(port), "--log-level", "warning"],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    base = f"http://127.0.0.1:{port}"
    while time.time() - t0 < 60:
        try:
            with urllib.request.urlopen(base + "/api/meta", timeout=1) as r:
                if r.status == 200:
                    return round((time.time() - t0) * 1000, 1)
        except Exception:
            time.sleep(0.1)
    p.terminate()
    return None


def page_weight_and_draw():
    port = free_port()
    p = subprocess.Popen([sys.executable, "-m", "uvicorn", "api.main:app", "--host", "127.0.0.1", "--port", str(port), "--log-level", "warning"],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    base = f"http://127.0.0.1:{port}"
    t0 = time.time()
    while time.time() - t0 < 60:
        try:
            with urllib.request.urlopen(base + "/api/meta", timeout=1) as r:
                if r.status == 200:
                    break
        except Exception:
            time.sleep(0.1)
    from playwright.sync_api import sync_playwright
    import sys as _s
    _s.path.insert(0, str(ROOT))
    from tests.fixtures import interior_point
    ip = interior_point()
    with sync_playwright() as pw:
        b = pw.chromium.launch(); pg = b.new_page()
        weights = []
        def on_resp(r):
            if "tile.openstreetmap.org" in r.url:
                return
            try:
                weights.append(len(r.body()))
            except Exception:
                pass
        pg.on("response", on_resp)
        pg.goto(base + "/", wait_until="load")
        pg.wait_for_function("() => window.__heat", timeout=20000)
        pg.evaluate("([lon,lat]) => { window.map.fire('click',{latlng:{lat,lng:lon}}); }", [ip["lon"], ip["lat"]])
        pg.wait_for_function("() => window.__state.summary !== null", timeout=15000)
        pg.wait_for_timeout(800)
        # heatmap draw perf at radius 20 (cache miss then hits)
        draw = pg.evaluate("""async () => {
            const h = window.__heat; const st = window.__state;
            const s=document.getElementById('radius'); s.value=20; s.dispatchEvent(new Event('input',{bubbles:true}));
            await new Promise(r=>setTimeout(r,800));
            const arr=[];
            for(let i=0;i<30;i++){const t0=performance.now();h.draw(st.summary,st.lat,st.lon,st.radius);arr.push(performance.now()-t0);}
            arr.sort((a,b)=>a-b);return {p50:arr[15],p95:arr[28]};
        }""")
        b.close()
    p.terminate()
    return {"page_bytes": sum(weights), "requests": len(weights), "draw": draw}


if __name__ == "__main__":
    out = {}
    out["api_p95_20km"] = api_p95()
    out["cold_start_ms"] = cold_start()
    out["page"] = page_weight_and_draw()
    print(json.dumps(out, indent=2))