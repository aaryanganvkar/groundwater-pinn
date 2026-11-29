from fastapi.testclient import TestClient
from api.main import app

client = TestClient(app)


def test_radius_validation():
    for bad in (0, -1, 21, 100):
        r = client.get("/api/circle", params={"lat": 29.2, "lon": 76.8, "radius_km": bad, "month": "2005-01"})
        assert r.status_code == 400, bad
        assert "radius" in r.json()["detail"].lower()


def test_month_validation():
    for bad in ("2004-12", "2028-01", "garbage", "../etc/passwd"):
        r = client.get("/api/circle", params={"lat": 29.2, "lon": 76.8, "radius_km": 5, "month": bad})
        assert r.status_code == 400, bad


def test_lat_lon_out_of_range():
    for lat, lon in ((0, 0), (91, 0), (-91, 0), (29.2, 181), (29.2, -181)):
        r = client.get("/api/circle", params={"lat": lat, "lon": lon, "radius_km": 5, "month": "2005-01"})
        assert r.status_code == 400, (lat, lon)


def test_path_traversal_rejected():
    # traversal-style inputs on every parameter must not succeed
    r = client.get("/api/circle", params={"lat": "../../etc/passwd", "lon": 76.8, "radius_km": 5, "month": "2005-01"})
    assert r.status_code in (400, 422)
    r = client.get("/api/series", params={"lat": 29.2, "lon": "../../secret", "radius_km": 0})
    assert r.status_code in (400, 422)
    # static mount must not serve files outside web/
    r = client.get("/../../etc/passwd")
    assert r.status_code in (400, 404)
    r = client.get("/js/../../../../etc/passwd")
    assert r.status_code in (400, 404)


def test_no_stack_trace_on_error():
    r = client.get("/api/circle", params={"lat": 0, "lon": 0, "radius_km": 5, "month": "2005-01"})
    body = r.text.lower()
    assert "traceback" not in body
    assert "file \"" not in body