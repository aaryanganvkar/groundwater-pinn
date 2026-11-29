import time
from pathlib import Path

from tests.fixtures import interior_point

ROOT = Path(__file__).resolve().parents[2]


def _goto(page, server):
    page.goto(server + "/", wait_until="load")


def _wait_ready(page):
    page.wait_for_function("() => window.__state && window.__meta && window.__panel && window.__heat", timeout=20000)


def _click_lonlat(page, lon, lat):
    page.evaluate(
        "([lon,lat]) => { const m = window.map; m.fire('click', { latlng: { lat: lat, lng: lon } }); }",
        [lon, lat],
    )


def test_overlay_exists_and_center_pixel_matches(page, server):
    _goto(page, server)
    _wait_ready(page)
    ip = interior_point()
    _click_lonlat(page, ip["lon"], ip["lat"])
    page.wait_for_function("() => window.__state.summary !== null", timeout=15000)
    page.wait_for_timeout(800)
    # overlay canvas exists and has non-transparent pixels
    info = page.evaluate("""() => {
        const h = window.__heat;
        const c = h.canvas;
        if (!c) return {ok:false};
        const ctx = c.getContext('2d');
        const d = ctx.getImageData(0,0,c.width,c.height).data;
        let nonT = 0;
        for (let i=3;i<d.length;i+=4) if (d[i]>0) nonT++;
        return {ok:true, w:c.width, h:c.height, nonT};
    }""")
    assert info["ok"], info
    assert info["nonT"] > 0, "overlay has no non-transparent pixels"

    # centre pixel colour matches API depth at centre
    api_depth = page.evaluate("() => window.__state.summary.summary.mean_depth")
    centre_rgb = page.evaluate("""() => {
        const c = window.__heat.canvas;
        const ctx = c.getContext('2d');
        const h = c.height;
        const d = ctx.getImageData(Math.floor(c.width/2), Math.floor(h/2), 1, 1).data;
        return [d[0],d[1],d[2]];
    }""")
    # compute expected colour from heatmap-core via page
    page.evaluate(
        "(depth) => { const m = window.__heat; return null; }", api_depth
    )
    # Instead, read the depthToColour through a fresh import
    colour = page.evaluate(
        "async (depth) => { const m = await import('/js/heatmap-core.js'); return m.depthToColour(depth); }",
        api_depth,
    )
    assert colour is not None
    # tolerance: each channel within 40 (canvas is 256px over ~42km, centre pixel ~ nearest)
    for i in range(3):
        assert abs(centre_rgb[i] - colour[i]) <= 40, (centre_rgb, colour, api_depth)


def test_edge_circle_no_data_share(page, server):
    _goto(page, server)
    _wait_ready(page)
    # find an edge point via API: use a point near the boundary
    edge = page.evaluate(
        """async () => {
        const meta = window.__meta;
        // scan a few points near the west edge of study area
        for (let lat = 29.0; lat < 31.5; lat += 0.1) {
            for (let lon = 74.9; lon < 75.5; lon += 0.05) {
                const r = await fetch('/api/circle?lat='+lat+'&lon='+lon+'&radius_km=5&month=2005-01');
                if (r.ok) {
                    const d = await r.json();
                    if (d.summary.no_data_share > 0) return {lat, lon};
                }
            }
        }
        return null;
    }"""
    )
    assert edge is not None, "no edge point found"
    _click_lonlat(page, edge["lon"], edge["lat"])
    page.wait_for_function("() => window.__state.summary !== null", timeout=15000)
    page.wait_for_timeout(800)
    nd = page.evaluate("() => window.__state.summary.summary.no_data_share")
    assert nd > 0
    # overlay still has some non-transparent pixels (valid part drawn)
    nonT = page.evaluate("""() => {
        const c = window.__heat.canvas; if(!c) return -1;
        const d = c.getContext('2d').getImageData(0,0,c.width,c.height).data;
        let n=0; for(let i=3;i<d.length;i+=4) if(d[i]>0) n++; return n;
    }""")
    assert nonT > 0, "edge circle drew nothing"


def test_draw_perf_radius20(page, server):
    _goto(page, server)
    _wait_ready(page)
    ip = interior_point()
    _click_lonlat(page, ip["lon"], ip["lat"])
    page.wait_for_function("() => window.__state.summary !== null", timeout=15000)
    # set radius 20
    page.evaluate("() => { const s=document.getElementById('radius'); s.value=20; s.dispatchEvent(new Event('input',{bubbles:true})); }")
    page.wait_for_timeout(1000)
    times = page.evaluate(
        """async () => {
        const h = window.__heat; const st = window.__state;
        const arr = [];
        for (let i=0;i<30;i++){
            const t0 = performance.now();
            h.draw(st.summary, st.lat, st.lon, st.radius);
            arr.push(performance.now()-t0);
        }
        arr.sort((a,b)=>a-b);
        return {p50: arr[15], p95: arr[28]};
    }"""
    )
    print(f"draw p50={times['p50']:.1f}ms p95={times['p95']:.1f}ms")
    assert times["p95"] < 200, times


def test_visual_screenshots_deep_zone(page, server):
    screens = ROOT / "reports" / "screens"
    screens.mkdir(parents=True, exist_ok=True)
    _goto(page, server)
    _wait_ready(page)
    # find deep central zone cell: max depth in 2027-11
    deep = page.evaluate(
        """async () => {
        // use API series at a few central points, pick deepest mean in 2027-11
        let best = null;
        for (let lat=29.6; lat<=30.6; lat+=0.4){
            for (let lon=75.8; lon<=76.8; lon+=0.4){
                const r = await fetch('/api/series?lat='+lat+'&lon='+lon);
                if(!r.ok) continue;
                const d = await r.json();
                const idx = d.months.indexOf('2027-11');
                const v = d.depth[idx];
                if (v!==null && !isNaN(v) && (best===null || v>best.v)) best={lat,lon,v};
            }
        }
        return best;
    }"""
    )
    assert deep is not None
    means = {}
    for m in ("2005-11", "2018-11", "2027-11"):
        page.evaluate(
            "([lat,lon,m]) => { const s=document.getElementById('month-select'); s.value=m; s.dispatchEvent(new Event('change',{bubbles:true})); }",
            [deep["lat"], deep["lon"], m],
        )
        # click the deep point
        _click_lonlat(page, deep["lon"], deep["lat"])
        page.wait_for_function("() => window.__state.summary !== null", timeout=15000)
        page.wait_for_timeout(1000)
        means[m] = page.evaluate("() => window.__state.summary.summary.mean_depth")
        shot = screens / f"deep_{m}.png"
        for attempt in range(5):
            try:
                page.screenshot(path=str(shot))
                break
            except OSError:
                if attempt == 4:
                    raise
                time.sleep(0.5)
    print("MEANS", means)
    # deeper over time (mean depth increases)
    assert means["2005-11"] < means["2027-11"], means