import json
import time

import pytest

from tests.fixtures import interior_point, outside_point, notshown_point


def _goto(page, server):
    page.goto(server + "/", wait_until="load")


def _wait_ready(page):
    page.wait_for_function("() => window.__state && window.__meta && window.__panel", timeout=20000)


def _click_lonlat(page, lon, lat):
    page.evaluate(
        "([lon,lat]) => { const m = window.map; const pt = m.latLngToContainerPoint([lat,lon]); "
        "m.fire('click', { latlng: { lat: lat, lng: lon } }); }",
        [lon, lat],
    )


def test_load_no_console_errors_and_tiles(page, server):
    errors = []
    page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
    tiles = []
    page.on("request", lambda r: tiles.append(r.url) if "tile.openstreetmap.org" in r.url else None)
    _goto(page, server)
    _wait_ready(page)
    page.wait_for_timeout(2500)
    assert errors == [], errors
    assert len(tiles) >= 1, "no OSM tiles requested"
    has_outline = page.evaluate("() => window.map._layers && Object.values(window.map._layers).some(l => l instanceof L.GeoJSON)")
    assert has_outline


def test_click_interior_marker_and_circle_radius(page, server):
    _goto(page, server)
    _wait_ready(page)
    ip = interior_point()
    _click_lonlat(page, ip["lon"], ip["lat"])
    page.wait_for_function("() => window.__state.marker !== null", timeout=10000)
    radius = page.evaluate("() => window.__state.circle.getRadius()")
    assert radius == 5000
    slider = page.evaluate("() => parseInt(document.getElementById('radius').value,10)")
    assert radius == slider * 1000
    page.wait_for_function("() => document.getElementById('summary').textContent.indexOf('mean') >= 0", timeout=15000)


def test_slider_updates_circle_and_count(page, server):
    _goto(page, server)
    _wait_ready(page)
    ip = interior_point()
    _click_lonlat(page, ip["lon"], ip["lat"])
    page.wait_for_function("() => window.__state.marker !== null", timeout=10000)
    results = {}
    for r in (1, 5, 20):
        page.evaluate("(r) => { const s=document.getElementById('radius'); s.value=r; s.dispatchEvent(new Event('input',{bubbles:true})); }", r)
        page.wait_for_timeout(1200)
        results[r] = {
            "radius": page.evaluate("() => window.__state.circle.getRadius()"),
            "count": page.evaluate("() => window.__state.summary ? window.__state.summary.summary.inside_count : -1"),
            "summary": page.evaluate("() => document.getElementById('summary').textContent"),
        }
    assert results[1]["radius"] == 1000
    assert results[5]["radius"] == 5000
    assert results[20]["radius"] == 20000
    assert 1 <= results[1]["count"] <= 5, results[1]
    assert abs(results[5]["count"] - 79) / 79 < 0.10, results[5]
    assert abs(results[20]["count"] - 1260) / 1260 < 0.10, results[20]
    print("COUNTS", results[1]["count"], results[5]["count"], results[20]["count"])


def test_click_outside_shows_message_no_marker(page, server):
    errors = []
    page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
    _goto(page, server)
    _wait_ready(page)
    op = outside_point()
    _click_lonlat(page, op["lon"], op["lat"])
    page.wait_for_timeout(500)
    assert page.evaluate("() => window.__state.marker === null")
    toast = page.evaluate("() => { const t=document.getElementById('toast'); return t ? t.textContent : ''; }")
    assert "Outside" in toast
    assert errors == [], errors


def test_click_notshown_shows_api_message(page, server):
    _goto(page, server)
    _wait_ready(page)
    np_ = notshown_point()
    _click_lonlat(page, np_["lon"], np_["lat"])
    page.wait_for_timeout(1500)
    toast = page.evaluate("() => { const t=document.getElementById('toast'); return t ? t.textContent : ''; }")
    assert "not shown" in toast.lower() or "not shown" in toast.lower(), toast


def test_fast_drag_no_stale_result(page, server):
    _goto(page, server)
    _wait_ready(page)
    ip = interior_point()
    _click_lonlat(page, ip["lon"], ip["lat"])
    page.wait_for_function("() => window.__state.marker !== null", timeout=10000)
    page.evaluate("() => { const s=document.getElementById('radius'); for (let r=1;r<=20;r++){ s.value=r; s.dispatchEvent(new Event('input',{bubbles:true})); } }")
    page.wait_for_timeout(1500)
    final_radius = page.evaluate("() => window.__state.summary.summary ? window.__state.radius : -1")
    summary_radius = page.evaluate("() => window.__state.summary ? window.__state.summary.summary : null")
    assert final_radius == 20
    assert "mean" in page.evaluate("() => document.getElementById('summary').textContent")


def test_month_badges(page, server):
    _goto(page, server)
    _wait_ready(page)
    ip = interior_point()
    _click_lonlat(page, ip["lon"], ip["lat"])
    page.wait_for_function("() => window.__state.marker !== null", timeout=10000)

    def set_month(m):
        page.evaluate("(m) => { const s=document.getElementById('month-select'); s.value=m; s.dispatchEvent(new Event('change',{bubbles:true})); }", m)
        page.wait_for_timeout(900)

    set_month("2024-01")
    badge = page.evaluate("() => document.getElementById('month-badge').textContent")
    assert "estimate" in badge.lower()
    set_month("2024-02")
    badge = page.evaluate("() => document.getElementById('month-badge').textContent")
    assert "forecast" in badge.lower()


def test_reload_with_hash_restores(page, server):
    ip = interior_point()
    h = f"#lat={ip['lat']}&lon={ip['lon']}&radius=7&month=2018-11"
    page.goto(server + "/" + h, wait_until="load")
    _wait_ready(page)
    page.wait_for_function("() => window.__state.marker !== null", timeout=10000)
    st = page.evaluate("() => ({lat:window.__state.lat, lon:window.__state.lon, radius:window.__state.radius, month:window.__state.month})")
    assert abs(st["lat"] - ip["lat"]) < 1e-6
    assert abs(st["lon"] - ip["lon"]) < 1e-6
    assert st["radius"] == 7
    assert st["month"] == "2018-11"
    r = page.evaluate("() => window.__state.circle.getRadius()")
    assert r == 7000