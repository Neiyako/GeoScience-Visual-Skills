"""Shared loaders for the real-data examples.

Reads only the local cache produced by ``scripts/fetch_real_data.py``; no
network access. Sources and licences are recorded in ``data/real/SOURCES.json``.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data" / "real"
EAST = DATA / "east-china"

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

PROVINCE_ORDER = ["CN-SD", "CN-JS", "CN-AH", "CN-ZJ", "CN-JX", "CN-FJ", "CN-SH"]


def load_city(slug: str) -> pd.DataFrame:
    """Daily 2024 series for one city (index = date)."""
    payload = json.loads((EAST / "cities" / f"{slug}.json").read_text(encoding="utf-8"))
    daily = payload["daily"]
    frame = pd.DataFrame({
        "tmean": daily["temperature_2m_mean"],
        "tmax": daily["temperature_2m_max"],
        "tmin": daily["temperature_2m_min"],
        "precip": daily["precipitation_sum"],
    }, index=pd.to_datetime(daily["time"]))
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

    frame = gpd.read_file(EAST / "boundaries" / "east_china_provinces.geojson")
    return frame.set_index("iso_3166_2").loc[PROVINCE_ORDER].reset_index()


def load_rivers():
    import geopandas as gpd

    return gpd.read_file(EAST / "boundaries" / "rivers.geojson")


def load_china_context():
    import geopandas as gpd

    return gpd.read_file(EAST / "boundaries" / "china_provinces.geojson")


def load_lakes():
    import geopandas as gpd

    return gpd.read_file(EAST / "boundaries" / "lakes.geojson")


def load_gistemp() -> pd.DataFrame:
    """Monthly global land-ocean anomalies, base 1951-1980."""
    path = DATA / "global" / "gistemp" / "GLB.Ts+dSST.csv"
    raw = pd.read_csv(path, skiprows=1, na_values=["***", "****", ""])
    months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
              "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    rows = []
    for _, row in raw.iterrows():
        year = int(row["Year"])
        for i, col in enumerate(months, start=1):
            value = row[col]
            if pd.notna(value):
                rows.append({"date": pd.Timestamp(year, i, 1),
                             "anomaly": float(value)})
    frame = pd.DataFrame(rows).set_index("date").sort_index()
    annual = raw.dropna(subset=["J-D"]).set_index("Year")["J-D"].astype(float)
    frame.attrs["annual"] = annual
    frame.attrs["base_period"] = "1951-1980"
    return frame


def load_co2() -> pd.DataFrame:
    """Mauna Loa monthly CO2; average and seasonally adjusted trend (ppm)."""
    path = DATA / "global" / "co2" / "co2_mm_mlo.csv"
    frame = pd.read_csv(path, comment="#")
    frame.columns = [c.strip() for c in frame.columns]
    frame["date"] = pd.to_datetime({
        "year": frame["year"], "month": frame["month"], "day": 1
    })
    frame = frame.set_index("date").sort_index()
    return frame


def sources() -> dict:
    return json.loads((DATA / "SOURCES.json").read_text(encoding="utf-8"))
