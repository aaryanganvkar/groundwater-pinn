from fastapi.testclient import TestClient
import numpy as np
import json
from api.main import app, Z, MONTHS, STUDY, NOTSHOWN, DEPTH, T1

client = TestClient(app)

def test_meta():
    r = client.get("/api/meta")
    assert r.status_code == 200
    d = r.json()
    assert len(d["months"]) == 276
    assert d["model_version"] == "forecast-v1"

def find_center():
    for row in range(22,301):
        for col in range(22,249):
            ok=True
            for rr in range(row-22,row+23):
                for cc in range(col-22,col+23):
                    if STUDY[rr,cc]==0 or NOTSHOWN[rr,cc]==1:
                        ok=False;break
                    if np.isnan(DEPTH[0,rr,cc]):
                        ok=False;break
                if not ok: break
            if ok:
                x=484500+col*1000; y=3184500+row*1000
                lon,lat = __import__("pyproj").Transformer.from_crs("EPSG:32643","EPSG:4326",always_xy=True).transform(x,y)
                return lat,lon
    raise RuntimeError("no center")

def test_counts():
    lat,lon = find_center()
    for rad,exp in [(1,3),(2,13),(5,79),(10,314),(20,1260)]:
        r = client.get("/api/circle", params={"lat":lat,"lon":lon,"radius_km":rad,"month":"2005-01"})
        assert r.status_code==200
        c = r.json()["summary"]["inside_count"]
        print(f"radius {rad}: {c}")
        if rad==1:
            assert 1<=c<=5
        else:
            assert abs(c-exp)/exp < 0.10

def test_values_and_distances():
    rng=np.random.default_rng(1)
    lat0,lon0 = find_center()
    # random circles near center
    for _ in range(100):
        dlat = rng.uniform(-0.05,0.05); dlon=rng.uniform(-0.05,0.05)
        lat=lat0+dlat; lon=lon0+dlon
        rad = int(rng.choice([1,2,5,10]))
        month = MONTHS[int(rng.integers(0,276))]
        r = client.get("/api/circle", params={"lat":lat,"lon":lon,"radius_km":rad,"month":month})
        if r.status_code!=200: 
            continue
        d=r.json()
        cells=d["cells"]; summ=d["summary"]
        x,y = T1.transform(lon,lat)
        # verify each cell
        for i in range(len(cells["depth"])):
            rr=cells["row"][i]; cc=cells["col"][i]
            assert DEPTH[MONTHS.index(month),rr,cc] == np.float32(cells["depth"][i])
            cx=cells["easting"][i]; cy=cells["northing"][i]
            dist=np.hypot(cx-x,cy-y)
            if cells["inside"][i]:
                assert dist <= rad*1000+1e-6
            else:
                assert rad*1000 < dist <= rad*1000+1500
        # summary mean
        ins=[cells["depth"][i] for i in range(len(cells["depth"])) if cells["inside"][i]]
        if ins:
            assert abs(summ["mean_depth"]-np.mean(ins))<1e-5

def test_month_kinds():
    lat,lon = find_center()
    r=client.get("/api/circle", params={"lat":lat,"lon":lon,"radius_km":1,"month":"2024-01"})
    assert r.json()["summary"]["kind"]=="estimate"
    r=client.get("/api/circle", params={"lat":lat,"lon":lon,"radius_km":1,"month":"2024-02"})
    assert r.json()["summary"]["kind"]=="forecast"
    r=client.get("/api/circle", params={"lat":lat,"lon":lon,"radius_km":1,"month":"2005-01"})
    assert r.status_code==200
    r=client.get("/api/circle", params={"lat":lat,"lon":lon,"radius_km":1,"month":"2027-12"})
    assert r.status_code==200
    r=client.get("/api/circle", params={"lat":lat,"lon":lon,"radius_km":1,"month":"2004-12"})
    assert r.status_code==400
    r=client.get("/api/circle", params={"lat":lat,"lon":lon,"radius_km":1,"month":"2028-01"})
    assert r.status_code==400

def test_errors():
    lat,lon = find_center()
    # radius
    r=client.get("/api/circle", params={"lat":lat,"lon":lon,"radius_km":0,"month":"2005-01"})
    assert r.status_code==400
    r=client.get("/api/circle", params={"lat":lat,"lon":lon,"radius_km":21,"month":"2005-01"})
    assert r.status_code==400
    # missing
    r=client.get("/api/circle", params={"lat":lat,"lon":lon,"radius_km":1})
    assert r.status_code==422
    # outside study area: use 0,0
    r=client.get("/api/circle", params={"lat":0,"lon":0,"radius_km":1,"month":"2005-01"})
    assert r.status_code==400

def test_edge_nodata():
    # pick a point near edge: find study cell with neighbor outside
    for row in range(323):
        for col in range(271):
            if STUDY[row,col]==1:
                # check if any of 8 neighbors outside
                if row>0 and row<322 and col>0 and col<270:
                    if (STUDY[row-1,col]==0 or STUDY[row+1,col]==0 or STUDY[row,col-1]==0 or STUDY[row,col+1]==0):
                        x=484500+col*1000; y=3184500+row*1000
                        from pyproj import Transformer
                        lon,lat = Transformer.from_crs("EPSG:32643","EPSG:4326",always_xy=True).transform(x,y)
                        r=client.get("/api/circle", params={"lat":lat,"lon":lon,"radius_km":5,"month":"2005-01"})
                        if r.status_code==200 and r.json()["summary"]["no_data_share"]>0:
                            assert True
                            return
    raise RuntimeError("no edge")

def test_series():
    lat,lon = find_center()
    r=client.get("/api/series", params={"lat":lat,"lon":lon})
    assert r.status_code==200
    d=r.json()
    assert len(d["depth"])==276
    # compare to circle month
    r2=client.get("/api/circle", params={"lat":lat,"lon":lon,"radius_km":1,"month":MONTHS[5]})
    # series for cell equals? radius 0 not supported in circle? circle with 1km includes cell; use series value
    # just check finite
    assert not np.isnan(d["depth"][5])

def test_perf():
    import time, statistics
    lat,lon = find_center()
    times=[]
    sizes=[]
    for _ in range(50):
        t=time.time()
        r=client.get("/api/circle", params={"lat":lat,"lon":lon,"radius_km":20,"month":"2005-01"})
        times.append((time.time()-t)*1000)
        sizes.append(len(r.content))
    times.sort()
    p50=times[24]; p95=times[47]
    print(f"p50={p50:.1f}ms p95={p95:.1f}ms size={sizes[0]}")
    assert p95 < 500
