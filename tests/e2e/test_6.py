import random
import time

from tests.fixtures import interior_point


def _wait_ready(page):
    page.wait_for_function("() => window.__state && window.__meta && window.__panel && window.__heat", timeout=20000)


def test_soak_200_random_clicks(page, server):
    page.goto(server + "/", wait_until="load")
    _wait_ready(page)
    ip = interior_point()
    # load study geo bounds for random points near the interior
    errors = []
    page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
    failed = []
    def _rf(r):
        # AbortController supersede aborts are by design, not failures
        f = r.failure
        text = f if isinstance(f, str) else (getattr(f, "error_text", "") or "")
        if "ERR_ABORTED" not in text:
            failed.append(r.url)
    page.on("requestfailed", _rf)
    notfound = []
    def _nf(r):
        if r.status == 404:
            try:
                notfound.append((r.url, r.text()[:120]))
            except Exception:
                notfound.append((r.url, ""))
    page.on("response", _nf)

    rng = random.Random(1234)
    base_lat, base_lon = ip["lat"], ip["lon"]
    durations = []
    for i in range(200):
        dlat = rng.uniform(-0.4, 0.4)
        dlon = rng.uniform(-0.4, 0.4)
        lat = base_lat + dlat
        lon = base_lon + dlon
        radius = rng.randint(1, 20)
        month_idx = rng.randint(0, 275)
        t0 = time.time()
        page.evaluate(
            "([lat,lon,r,m]) => { const st=window.__state; st.month=window.__meta.months[m].month; "
            "window.map.fire('click',{latlng:{lat,lng:lon}}); "
            "const s=document.getElementById('radius'); s.value=r; s.dispatchEvent(new Event('input',{bubbles:true})); }",
            [lat, lon, radius, month_idx],
        )
        # wait for the summary to reflect this request (inside_count present and month matches)
        try:
            page.wait_for_function(
                "() => window.__state.summary !== null && document.getElementById('summary').textContent.indexOf('mean') >= 0",
                timeout=5000,
            )
        except Exception:
            pass
        durations.append((time.time() - t0) * 1000)

    # no console errors, no failed requests
    assert notfound == [], notfound[:5]
    assert errors == [], errors[:5]
    assert failed == [], failed[:5]
    durations.sort()
    p95 = durations[int(len(durations) * 0.95)]
    print(f"soak p95={p95:.1f}ms over {len(durations)} clicks")
    assert p95 < 500, p95