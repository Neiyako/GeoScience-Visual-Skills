"""Shared loaders for the South China real-data examples.

Reads only the local cache produced by ``scripts/fetch_south_china.py``; no
network access. Sources and licences are recorded in
``data/real/south-china/SOURCES.json``.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data" / "real" / "south-china"

# 华南四省区；Natural Earth 1:10m 省界为示意性数据，非官方标准地图。
PROVINCE_ORDER = ["CN-GD", "CN-GX", "CN-HI", "CN-FJ"]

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


def load_city(slug: str) -> pd.DataFrame:
    """Daily 2025 series for one city (index = date)."""
    payload = json.loads((DATA / "cities" / f"{slug}.json").read_text(encoding="utf-8"))
    daily = payload["daily"]
    frame = pd.DataFrame({
        "tmean": daily["temperature_2m_mean"],
        "tmax": daily["temperature_2m_max"],
        "tmin": daily["temperature_2m_min"],
        "precip": daily["precipitation_sum"],
    }, index=pd.to_datetime(daily["time"]))
    frame.attrs["grid_elevation_m"] = payload.get("elevation")
    return frame


def city_summary() -> pd.DataFrame:
    rows = []
    for slug, name, lat, lon in CITIES:
        frame = load_city(slug)
        monthly = frame["tmean"].resample("MS").mean()
        precip_month = frame["precip"].resample("MS").sum()
        rows.append({
            "slug": slug,
            "name": name,
            "lat": lat,
            "lon": lon,
            "tmean_annual": round(float(frame["tmean"].mean()), 2),
            "precip_annual": round(float(frame["precip"].sum()), 1),
            "monthly_tmean": [round(float(v), 2) for v in monthly],
            "monthly_precip": [round(float(v), 1) for v in precip_month],
            "jan": round(float(monthly.iloc[0]), 2),
            "jul": round(float(monthly.iloc[6]), 2),
            "range": round(float(monthly.iloc[6] - monthly.iloc[0]), 2),
        })
    return pd.DataFrame(rows).set_index("slug")


def load_provinces():
    import geopandas as gpd

    frame = gpd.read_file(DATA / "boundaries" / "south_china_provinces.geojson")
    return frame.set_index("iso_3166_2").loc[PROVINCE_ORDER].reset_index()


def load_china_context():
    import geopandas as gpd

    return gpd.read_file(DATA / "boundaries" / "china_provinces.geojson")


def load_countries():
    import geopandas as gpd

    return gpd.read_file(DATA / "boundaries" / "countries.geojson")


def load_rivers():
    import geopandas as gpd

    return gpd.read_file(DATA / "boundaries" / "rivers.geojson")


def load_lakes():
    import geopandas as gpd

    return gpd.read_file(DATA / "boundaries" / "lakes.geojson")


def load_dem() -> tuple[np.ndarray, tuple[float, float, float, float], dict]:
    with np.load(DATA / "dem" / "south_china_dem.npz") as payload:
        elevation = np.asarray(payload["elevation"], dtype=float)
        extent = tuple(float(v) for v in payload["extent"])
    meta = json.loads((DATA / "dem" / "south_china_dem.json").read_text(encoding="utf-8"))
    return elevation, extent, meta


def sources() -> dict:
    return json.loads((DATA / "SOURCES.json").read_text(encoding="utf-8"))
