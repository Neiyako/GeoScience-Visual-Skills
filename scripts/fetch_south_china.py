"""Fetch the real datasets used by ``examples/south-china``.

Writes a self-contained cache under ``data/real/south-china/`` so the plotting
scripts never touch the network:

    data/real/south-china/boundaries/south_china_provinces.geojson
    data/real/south-china/boundaries/china_provinces.geojson
    data/real/south-china/boundaries/countries.geojson
    data/real/south-china/boundaries/rivers.geojson
    data/real/south-china/boundaries/lakes.geojson
    data/real/south-china/cities/<slug>.json      (Open-Meteo / ERA5 daily, 2025)
    data/real/south-china/dem/south_china_dem.npz
    data/real/south-china/dem/south_china_dem.json

Run: .venv/bin/python scripts/fetch_south_china.py
"""
from __future__ import annotations

import json
import ssl
import urllib.request
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "real"
SOUTH = DATA / "south-china"

# 华南四省区（广东、广西、海南、福建）
PROVINCES = {
    "CN-GD": "广东省",
    "CN-GX": "广西壮族自治区",
    "CN-HI": "海南省",
    "CN-FJ": "福建省",
}

# Natural Earth 不含港澳台同级单元；香港、澳门按城市点处理，不画省界。
CITIES = [
    ("guangzhou", "广州", 23.1291, 113.2644),
    ("shenzhen", "深圳", 22.5431, 114.0579),
    ("nanning", "南宁", 22.8170, 108.3665),
    ("haikou", "海口", 20.0440, 110.1999),
    ("fuzhou", "福州", 26.0745, 119.2965),
    ("xiamen", "厦门", 24.4798, 118.0894),
    ("guilin", "桂林", 25.2736, 110.2900),
    ("shantou", "汕头", 23.3540, 116.6819),
    ("zhanjiang", "湛江", 21.2707, 110.3594),
    ("sanya", "三亚", 18.2528, 109.5119),
]

YEAR = 2025
BBOX = (104.5, 17.5, 120.5, 27.5)  # lon0, lat0, lon1, lat1

OPEN_METEO = (
    "https://archive-api.open-meteo.com/v1/archive"
    "?latitude={lat}&longitude={lon}"
    "&start_date={year}-01-01&end_date={year}-12-31"
    "&daily=temperature_2m_mean,temperature_2m_max,temperature_2m_min,"
    "precipitation_sum&models=era5&timezone=Asia%2FShanghai"
)

DEM_ZOOM = 7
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
        url = OPEN_METEO.format(lat=lat, lon=lon, year=YEAR)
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
        path = SOUTH / "cities" / f"{slug}.json"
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
    south = provinces[provinces["iso_3166_2"].isin(PROVINCES)].copy()
    if len(south) != len(PROVINCES):
        raise RuntimeError(f"expected {len(PROVINCES)} provinces, got {len(south)}")
    south["name_zh"] = south["iso_3166_2"].map(PROVINCES)
    out = south[["iso_3166_2", "name", "name_zh", "geometry"]].to_crs(4326)
    target = SOUTH / "boundaries" / "south_china_provinces.geojson"
    target.parent.mkdir(parents=True, exist_ok=True)
    out.to_file(target, driver="GeoJSON", encoding="utf-8")
    print(f"provinces: {len(out)} -> {target.relative_to(ROOT)}")

    country = provinces[provinces["adm0_a3"] == "CHN"].copy()
    if country.empty:
        raise RuntimeError("no China admin-1 units found")
    context = country[["name", "geometry"]].to_crs(4326)
    ctx_path = SOUTH / "boundaries" / "china_provinces.geojson"
    context.to_file(ctx_path, driver="GeoJSON", encoding="utf-8")
    print(f"china context: {len(context)} -> {ctx_path.relative_to(ROOT)}")

    countries_path = shpreader.natural_earth(
        resolution="10m", category="cultural", name="admin_0_countries"
    )
    countries = gpd.read_file(countries_path).to_crs(4326)
    countries = countries.cx[BBOX[0]:BBOX[2], BBOX[1]:BBOX[3]].copy()
    name_col = "NAME_EN" if "NAME_EN" in countries.columns else "NAME"
    countries[[name_col, "geometry"]].rename(
        columns={name_col: "name"}
    ).to_file(SOUTH / "boundaries" / "countries.geojson",
              driver="GeoJSON", encoding="utf-8")
    print(f"countries: {len(countries)} -> countries.geojson")

    clip = (BBOX[0] - 0.1, BBOX[1] - 0.1, BBOX[2] + 0.1, BBOX[3] + 0.1)
    for name, layer in (("rivers", "rivers_lake_centerlines"), ("lakes", "lakes")):
        path = shpreader.natural_earth(resolution="10m", category="physical", name=layer)
        frame = gpd.read_file(path).to_crs(4326)
        frame = frame.cx[clip[0]:clip[2], clip[1]:clip[3]].copy()
        if frame.empty:
            raise RuntimeError(f"{name}: clip produced no features")
        keep = [c for c in ("name", "geometry") if c in frame.columns]
        frame[keep].to_file(SOUTH / "boundaries" / f"{name}.geojson",
                            driver="GeoJSON", encoding="utf-8")
        print(f"{name}: {len(frame)} features -> {name}.geojson")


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
    """Terrarium elevation tiles (Mapzen/AWS Open Data) for South China."""
    import io

    import numpy as np
    from PIL import Image

    lon0, lat0, lon1, lat1 = BBOX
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

    target = SOUTH / "dem" / "south_china_dem.npz"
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
        "bbox": list(BBOX),
        "shape": [int(crop.shape[1]), int(crop.shape[0])],
        "approximate_resolution_m": 1100,
        "vertical_units": "m (ellipsoidal-ish DEM, no vertical datum correction)",
        "license": "Terrarium tiles: Mapzen/AWS Open Data; see registry page",
        "retrieved": date.today().isoformat(),
        "note": "Elevation only; coastlines are not authoritative. Negative values are sea floor.",
    }
    (SOUTH / "dem" / "south_china_dem.json").write_text(
        json.dumps(meta, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(f"dem: {crop.shape[1]}x{crop.shape[0]} -> {target.relative_to(ROOT)}")


def write_sources() -> None:
    payload = {
        "retrieved": date.today().isoformat(),
        "region": "South China (Guangdong, Guangxi, Hainan, Fujian)",
        "datasets": {
            "south_china_boundaries": {
                "source": "Natural Earth 1:10m admin_1_states_provinces, admin_0_countries",
                "url": "https://www.naturalearthdata.com/",
                "license": "Public domain (Natural Earth terms of use)",
                "note": "示意性省界，非中国官方标准地图；港澳按城市点处理，不画同级省界。",
            },
            "south_china_city_climate": {
                "source": "Open-Meteo Historical Weather API, model=ERA5",
                "url": "https://open-meteo.com/en/docs/historical-weather-api",
                "license": "Copernicus Climate Change Service (C3S) / ERA5, CC BY 4.0",
                "note": "约 9 km 网格再分析值，不是城市气象站观测；日值按城市查询坐标提取。",
                "period": f"{YEAR}-01-01..{YEAR}-12-31 (Asia/Shanghai)",
            },
            "south_china_dem": {
                "source": "Terrarium elevation tiles (Mapzen terrain, AWS Open Data)",
                "url": "https://registry.opendata.aws/terrain-tiles/",
                "license": "Mapzen / AWS Open Data; see registry page",
                "note": "约 1.1 km 网格 DEM；负值为海底；无垂直基准改正，仅用于地形可视化。",
            },
        },
    }
    local = SOUTH / "SOURCES.json"
    local.parent.mkdir(parents=True, exist_ok=True)
    local.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
                     encoding="utf-8")
    print(f"sources -> {local.relative_to(ROOT)}")


def main() -> None:
    fetch_cities()
    fetch_boundaries()
    fetch_dem()
    write_sources()


if __name__ == "__main__":
    main()
