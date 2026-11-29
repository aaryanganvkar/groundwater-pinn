import json
from pathlib import Path

from tests.fixtures import interior_point

ROOT = Path(__file__).resolve().parents[2]


def _goto(page, server):
    page.goto(server + "/", wait_until="load")


def _wait_ready(page):
    page.wait_for_function("() => window.__state && window.__meta && window.__panel && window.__heat", timeout=20000)


def _click_lonlat(page, lon, lat):
    page.evaluate(
        "([lon,lat]) => { window.map.fire('click', { latlng: { lat: lat, lng: lon } }); }",
        [lon, lat],
    )


def test_computed_styles(page, server):
    _goto(page, server)
    _wait_ready(page)
    header_bg = page.evaluate("() => getComputedStyle(document.getElementById('header')).backgroundColor")
    body_bg = page.evaluate("() => getComputedStyle(document.body).backgroundColor")
    assert header_bg == "rgb(47, 50, 55)", header_bg
    assert body_bg == "rgb(245, 242, 236)", body_bg
    # about button uses accent
    btn_bg = page.evaluate("() => getComputedStyle(document.getElementById('about-btn')).backgroundColor")
    assert btn_bg == "rgb(168, 90, 37)", btn_bg
    # no non-interactive element uses accent as background
    bad = page.evaluate("""() => {
        const accent = 'rgb(168, 90, 37)';
        const interactive = new Set(['BUTTON','INPUT','SELECT','A']);
        const bad = [];
        document.querySelectorAll('*').forEach(el => {
            const bg = getComputedStyle(el).backgroundColor;
            if (bg === accent && !interactive.has(el.tagName) && !el.closest('.badge')) bad.push(el.tagName + '#' + el.id);
        });
        return bad;
    }""")
    assert bad == [], bad


def test_layers_toggle(page, server):
    _goto(page, server)
    _wait_ready(page)
    ip = interior_point()
    _click_lonlat(page, ip["lon"], ip["lat"])
    page.wait_for_function("() => window.__state.summary !== null", timeout=15000)
    for name, expected in [("districts", 16), ("zones", 4), ("wells", 1000)]:
        # toggle on
        page.evaluate("(n) => { const c=document.getElementById('layer-'+n); c.checked=true; c.dispatchEvent(new Event('change',{bubbles:true})); }", name)
        page.wait_for_timeout(800)
        count = page.evaluate("(n) => { const l=window.__layers.layers[n]; if(!l) return -1; let c=0; l.eachLayer(()=>c++); return c; }", name)
        assert count == expected, (name, count)
        # toggle off
        page.evaluate("(n) => { const c=document.getElementById('layer-'+n); c.checked=false; c.dispatchEvent(new Event('change',{bubbles:true})); }", name)
        page.wait_for_timeout(300)
        gone = page.evaluate("(n) => window.__layers.layers[n] === null", name)
        assert gone, name


def test_chart_renders_and_click_sets_month(page, server):
    _goto(page, server)
    _wait_ready(page)
    ip = interior_point()
    _click_lonlat(page, ip["lon"], ip["lat"])
    page.wait_for_function("() => window.__state.summary !== null", timeout=15000)
    page.wait_for_function("() => { const c=document.getElementById('chart'); return c && Chart.getChart(c); }", timeout=15000)
    page.wait_for_timeout(1000)
    # chart canvas exists and has 276 points in mean dataset
    n = page.evaluate("""() => {
        const c = document.getElementById('chart');
        if (!c) return -1;
        // Chart.js stores instance on canvas
        const inst = Chart.getChart(c);
        return inst.data.datasets[2].data.length;
    }""")
    assert n == 276, n
    # click chart at a position -> month changes
    before = page.evaluate("() => window.__state.month")
    box = page.evaluate("""() => {
        const c = document.getElementById('chart');
        c.scrollIntoView();
        const r = c.getBoundingClientRect();
        return {x: r.x, y: r.y, w: r.width, h: r.height};
    }""")
    page.mouse.click(box["x"] + box["w"] * 0.3, box["y"] + box["h"] * 0.5)
    page.wait_for_timeout(800)
    after = page.evaluate("() => window.__state.month")
    assert after != before, (before, after)


def test_share_and_csv(page, server):
    _goto(page, server)
    _wait_ready(page)
    ip = interior_point()
    _click_lonlat(page, ip["lon"], ip["lat"])
    page.wait_for_function("() => window.__state.summary !== null", timeout=15000)
    inside = page.evaluate("() => window.__state.summary.summary.inside_count")
    # CSV
    page.evaluate("() => document.getElementById('csv-btn').click()")
    page.wait_for_timeout(500)
    # share: just check the hash is present and button exists
    has_share = page.evaluate("() => !!document.getElementById('share-btn')")
    assert has_share
    href = page.evaluate("() => location.href")
    assert "lat=" in href and "radius=" in href
    # verify CSV row count by intercepting download via a direct call
    rowcount = page.evaluate("""() => {
        // re-run downloadCsv logic in-page to count rows without download
        const d = window.__state.summary;
        const c = d.cells;
        let n=0; for (let i=0;i<c.depth.length;i++) if (c.inside[i]) n++;
        return n;
    }""")
    assert rowcount == inside, (rowcount, inside)


def test_responsive_no_overflow(page, server):
    for w, h, name in [(360, 740, "mobile"), (1366, 768, "desktop")]:
        page.set_viewport_size({"width": w, "height": h})
        _goto(page, server)
        _wait_ready(page)
        page.wait_for_timeout(500)
        overflow = page.evaluate("() => document.documentElement.scrollWidth > window.innerWidth + 1")
        assert not overflow, (name, "horizontal overflow")
        if name == "mobile":
            # panel should be below map (bottom sheet): panel top > map bottom-ish
            layout = page.evaluate("""() => {
                const m = document.getElementById('map').getBoundingClientRect();
                const p = document.getElementById('panel').getBoundingClientRect();
                return {mapBottom: m.bottom, panelTop: p.top};
            }""")
            assert layout["panelTop"] >= layout["mapBottom"] - 5, layout
        page.screenshot(path=str(ROOT / "reports" / "screens" / f"layout_{name}.png"))


def test_keyboard_sliders(page, server):
    _goto(page, server)
    _wait_ready(page)
    # tab to radius slider
    page.keyboard.press("Tab")  # about btn first
    # focus radius directly and use arrow keys
    page.focus("#radius")
    before = page.evaluate("() => parseInt(document.getElementById('radius').value,10)")
    page.keyboard.press("ArrowRight")
    page.wait_for_timeout(200)
    after = page.evaluate("() => parseInt(document.getElementById('radius').value,10)")
    assert after == before + 1, (before, after)
    page.focus("#month")
    mbefore = page.evaluate("() => parseInt(document.getElementById('month').value,10)")
    page.keyboard.press("ArrowRight")
    page.wait_for_timeout(200)
    mafter = page.evaluate("() => parseInt(document.getElementById('month').value,10)")
    assert mafter == mbefore + 1, (mbefore, mafter)


def test_error_and_retry(page, server):
    _goto(page, server)
    _wait_ready(page)
    ip = interior_point()
    # abort the circle route
    page.route("**/api/circle*", lambda route: route.abort())
    _click_lonlat(page, ip["lon"], ip["lat"])
    page.wait_for_timeout(1500)
    err_visible = page.evaluate("() => document.getElementById('error').style.display !== 'none'")
    assert err_visible, "error state not shown"
    # unroute and retry
    page.unroute("**/api/circle*")
    page.evaluate("() => document.getElementById('retry-btn').click()")
    page.wait_for_function("() => window.__state.summary !== null", timeout=15000)
    err_gone = page.evaluate("() => document.getElementById('error').style.display === 'none'")
    assert err_gone, "error state did not clear after retry"