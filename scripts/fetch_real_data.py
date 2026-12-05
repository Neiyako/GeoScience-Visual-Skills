"""Fetch the real datasets used by ``examples/real``.

Writes a self-contained cache under ``data/real/`` so the plotting scripts
never touch the network:

    data/real/east-china/boundaries/east_china_provinces.geojson
    data/real/east-china/boundaries/rivers.geojson
    data/real/east-china/boundaries/lakes.geojson
    data/real/east-china/cities/<slug>.json      (Open-Meteo / ERA5 daily, 2024)
    data/real/global/gistemp/GLB.Ts+dSST.csv
    data/real/global/co2/co2_mm_mlo.csv
    data/real/SOURCES.json

Run: .venv/bin/python scripts/fetch_real_data.py
"""
from __future__ import annotations

import json
import ssl
import sys
import urllib.request
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "real"
EAST = DATA / "east-china"
GLOBAL = DATA / "global"

# 华东六省一市
PROVINCES = {
    "CN-SH": "上海",
    "CN-JS": "江苏",
    "CN-ZJ": "浙江",
    "CN-AH": "安徽",
    "CN-FJ": "福建",
    "CN-JX": "江西",
    "CN-SD": "山东",
}

CITIES = [
    ("shanghai", "上海", 31.2304, 121.4737),
    ("nanjing", "南京", 32.0603, 118.7969),
    ("hangzhou", "杭州", 30.2741, 120.1551),
    ("hefei", "合肥", 31.8206, 117.2272),
    ("fuzhou", "福州", 26.0745, 119.2965),
    ("nanchang", "南昌", 28.6820, 115.8579),
    ("jinan", "济南", 36.6512, 117.1201),
    ("qingdao", "青岛", 36.0671, 120.3826),
]

OPEN_METEO = (
    "https://archive-api.open-meteo.com/v1/archive"
    "?latitude={lat}&longitude={lon}"
    "&start_date=2024-01-01&end_date=2024-12-31"
    "&daily=temperature_2m_mean,temperature_2m_max,temperature_2m_min,"
    "precipitation_sum&models=era5&timezone=Asia%2FShanghai"
)

GISTEMP_URL = "https://data.giss.nasa.gov/gistemp/tabledata_v4/GLB.Ts+dSST.csv"
CO2_URL = "https://gml.noaa.gov/webdata/ccgg/trends/co2/co2_mm_mlo.csv"

DEM_ZOOM = 7
DEM_BBOX = (113.0, 22.9, 123.6, 39.6)  # lon0, lat0, lon1, lat1
TERRARIUM = "https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png"


def fetch(url: str) -> bytes:
    ctx = ssl.create_default_context()
    opener = urllib.request.build_opener(
        urllib.request.ProxyHandler({}), urllib.request.HTTPSHandler(context=ctx)
    )
    req = urllib.request.Request(url, headers={"User-Agent": "gsvi-realdata/1.0"})
    with opener.open(req, timeout=90) as resp:
        if resp.status != 200:
            raise RuntimeError(f"{url}: HTTP {resp.status}")
        return resp.read()


def write_bytes(path: Path, payload: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(payload)


def fetch_cities() -> None:
    for slug, name, lat, lon in CITIES:
        url = OPEN_METEO.format(lat=lat, lon=lon)
        payload = json.loads(fetch(url))
        payload["_request"] = {
            "city": name,
            "slug": slug,
            "query_latitude": lat,
            "query_longitude": lon,
            "model": "ERA5",
            "url": url,
            "retrieved": date.today().isoformat(),
        }
        path = EAST / "cities" / f"{slug}.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(payload, indent=1) + "\n", encoding="utf-8")
        n = len(payload["daily"]["time"])
        print(f"city {name}: {n} days -> {path.relative_to(ROOT)}")


def fetch_boundaries() -> None:
    import geopandas as gpd
    import cartopy.io.shapereader as shpreader

    admin1 = shpreader.natural_earth(
        resolution="10m", category="cultural", name="admin_1_states_provinces"
    )
    provinces = gpd.read_file(admin1)
    east = provinces[provinces["iso_3166_2"].isin(PROVINCES)].copy()
    if len(east) != len(PROVINCES):
        raise RuntimeError(f"expected {len(PROVINCES)} provinces, got {len(east)}")
    east["name_zh"] = east["iso_3166_2"].map(PROVINCES)
    out = east[["iso_3166_2", "name", "name_zh", "geometry"]].to_crs(4326)
    target = EAST / "boundaries" / "east_china_provinces.geojson"
    target.parent.mkdir(parents=True, exist_ok=True)
    out.to_file(target, driver="GeoJSON", encoding="utf-8")
    print(f"provinces: {len(out)} -> {target.relative_to(ROOT)}")

    # 中国其余省级单元作淡灰底图；仅作地图上下文，不参与着色。
    country = provinces[provinces["adm0_a3"] == "CHN"].copy()
    if country.empty:
        raise RuntimeError("no China admin-1 units found")
    context = country[["name", "geometry"]].to_crs(4326)
    ctx_path = EAST / "boundaries" / "china_provinces.geojson"
    context.to_file(ctx_path, driver="GeoJSON", encoding="utf-8")
    print(f"china context: {len(context)} -> {ctx_path.relative_to(ROOT)}")

    bbox = (114.0, 23.0, 123.0, 39.5)
    for name, layer in (("rivers", "rivers_lake_centerlines"), ("lakes", "lakes")):
        path = shpreader.natural_earth(resolution="10m", category="physical", name=layer)
        frame = gpd.read_file(path).to_crs(4326)
        frame = frame.cx[bbox[0]:bbox[2], bbox[1]:bbox[3]].copy()
        if frame.empty:
            raise RuntimeError(f"{name}: clip produced no features")
        keep = [c for c in ("name", "geometry") if c in frame.columns]
        clipped = EAST / "boundaries" / f"{name}.geojson"
        frame[keep].to_file(clipped, driver="GeoJSON", encoding="utf-8")
        print(f"{name}: {len(frame)} features -> {clipped.relative_to(ROOT)}")


def fetch_global() -> None:
    gistemp = GLOBAL / "gistemp" / "GLB.Ts+dSST.csv"
    write_bytes(gistemp, fetch(GISTEMP_URL))
    print(f"gistemp -> {gistemp.relative_to(ROOT)}")
    co2 = GLOBAL / "co2" / "co2_mm_mlo.csv"
    write_bytes(co2, fetch(CO2_URL))
    print(f"co2 -> {co2.relative_to(ROOT)}")


def _tile_xy(lon: float, lat: float, zoom: int) -> tuple[int, int]:
    import math

    n = 2 ** zoom
    x = int((lon + 180.0) / 360.0 * n)
    y = int((1.0 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2.0 * n)
    return x, y


def _tile_bounds(x: int, y: int, zoom: int) -> tuple[float, float, float, float]:
    import math

    n = 2 ** zoom
    lon0 = x / n * 360.0 - 180.0
    lon1 = (x + 1) / n * 360.0 - 180.0
    lat0 = math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * (y + 1) / n))))
    lat1 = math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * y / n))))
    return lon0, lat0, lon1, lat1


def fetch_dem() -> None:
    """Terrarium elevation tiles (Mapzen/AWS Open Data) for East China."""
    import io

    import numpy as np
    from PIL import Image

    lon0, lat0, lon1, lat1 = DEM_BBOX
    x0, y0 = _tile_xy(lon0, lat1, DEM_ZOOM)
    x1, y1 = _tile_xy(lon1, lat0, DEM_ZOOM)
    rows = []
    for y in range(y0, y1 + 1):
        row = []
        for x in range(x0, x1 + 1):
            payload = fetch(TERRARIUM.format(z=DEM_ZOOM, x=x, y=y))
            rgb = np.asarray(Image.open(io.BytesIO(payload)).convert("RGB"),
                             dtype=np.float32)
            elev = (rgb[..., 0] * 256.0 + rgb[..., 1] + rgb[..., 2] / 256.0) - 32768.0
            row.append(elev)
        rows.append(np.concatenate(row, axis=1))
    stacked = np.flipud(np.concatenate(rows, axis=0))  # south row first

    left, bottom, _, top = _tile_bounds(x0, y1, DEM_ZOOM)
    _, _, right, _ = _tile_bounds(x1, y0, DEM_ZOOM)
    height, width = stacked.shape
    c0 = max(0, int(round((lon0 - left) / (right - left) * width)))
    c1 = min(width, int(round((lon1 - left) / (right - left) * width)))
    r0 = max(0, int(round((lat0 - bottom) / (top - bottom) * height)))
    r1 = min(height, int(round((lat1 - bottom) / (top - bottom) * height)))
    crop = stacked[r0:r1, c0:c1]

    target = EAST / "dem" / "east_china_dem.npz"
    target.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(
        target,
        elevation=crop.astype(np.float32),
        extent=np.array([lon0, lon1, lat0, lat1], dtype=np.float64),
    )
    meta = {
        "source": "Terrarium elevation tiles (Mapzen terrain, AWS Open Data)",
        "url": "https://registry.opendata.aws/terrain-tiles/",
        "zoom": DEM_ZOOM,
        "tiles": [x1 - x0 + 1, y1 - y0 + 1],
        "bbox": list(DEM_BBOX),
        "shape": [int(crop.shape[1]), int(crop.shape[0])],
        "approximate_resolution_m": 1000,
        "vertical_units": "m (ellipsoidal-ish DEM, no vertical datum correction)",
        "license": "Terrarium tiles: Mapzen/AWS Open Data; see registry page",
        "retrieved": date.today().isoformat(),
        "note": "Elevation only; coastlines are not authoritative. Negative values are sea floor.",
    }
    (EAST / "dem" / "east_china_dem.json").write_text(
        json.dumps(meta, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(f"dem: {crop.shape[1]}x{crop.shape[0]} -> {target.relative_to(ROOT)}")


def write_sources() -> None:
    payload = {
        "retrieved": date.today().isoformat(),
        "datasets": {
            "east_china_boundaries": {
                "source": "Natural Earth 1:10m admin_1_states_provinces",
                "url": "https://www.naturalearthdata.com/",
                "license": "Public domain (Natural Earth terms of use)",
                "note": "示意性省界，非中国官方标准地图；仅用于方法演示，不得作为行政边界依据。",
            },
            "rivers_lakes": {
                "source": "Natural Earth 1:10m rivers_lake_centerlines, lakes",
                "url": "https://www.naturalearthdata.com/",
                "license": "Public domain (Natural Earth terms of use)",
            },
            "city_climate": {
                "source": "Open-Meteo Historical Weather API, model=ERA5",
                "url": "https://open-meteo.com/en/docs/historical-weather-api",
                "license": "Copernicus Climate Change Service (C3S) / ERA5, CC BY 4.0",
                "note": "9 km 网格再分析值，不是城市气象站观测；日值按城市查询坐标提取。",
                "period": "2024-01-01..2024-12-31 (Asia/Shanghai)",
            },
            "gistemp": {
                "source": "NASA GISS Surface Temperature Analysis (GISTEMP v4), GLB.Ts+dSST",
                "url": "https://data.giss.nasa.gov/gistemp/",
                "license": "NASA data, public use with attribution",
                "note": "Anomalies relative to the 1951-1980 base period.",
            },
            "mauna_loa_co2": {
                "source": "NOAA Global Monitoring Laboratory, Mauna Loa monthly CO2",
                "url": "https://gml.noaa.gov/ccgg/trends/",
                "license": "NOAA / US Government, public domain",
                "station": "Mauna Loa, Hawaii (MLO)",
            },
            "east_china_dem": {
                "source": "Terrarium elevation tiles (Mapzen terrain, AWS Open Data)",
                "url": "https://registry.opendata.aws/terrain-tiles/",
                "license": "Mapzen / AWS Open Data; see registry page",
                "note": "约 1 km 网格 DEM；负值为海底；无垂直基准改正，仅用于地形可视化。",
            },
        },
    }
    out = DATA / "SOURCES.json"
    out.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"sources -> {out.relative_to(ROOT)}")


def main() -> None:
    fetch_boundaries()
    fetch_cities()
    fetch_global()
    fetch_dem()
    write_sources()
    print("done")


if __name__ == "__main__":
    sys.exit(main())
