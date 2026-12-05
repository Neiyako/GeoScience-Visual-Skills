"""East China 2024 annual mean temperature at eight city query points.

Chart      : Albers Equal Area map of the six provinces and Shanghai that make
             up East China, with Natural Earth province fills and context,
             rivers and lakes, a 2-degree graticule, city points coloured by
             2024 annual mean temperature, scale bar and true-north arrow;
             companion bar panel ranks the eight cities.
Data       : real data cached by ``scripts/fetch_real_data.py``:
             - Natural Earth 1:10m admin-1 boundaries, rivers, lakes
               (public domain; schematic boundaries, not an official map);
             - Open-Meteo Historical Weather API, model=ERA5, daily 2024
               values at eight city coordinates (Copernicus/ERA5, CC BY 4.0).
             ERA5 is a ~9 km reanalysis grid, not a station observation.
Projection : ccrs.AlbersEqualArea(central_longitude=118.5, central_latitude=32,
             standard_parallels=(25, 40)); extent [113.5, 122.5, 23.2, 38.8].
Preset     : cartography (183 x 140 mm).
Outputs    : examples/real/output/01_east_china_temperature_map.{png,pdf}
             plus .qa.json and .meta.json sidecars.
Run        : .venv/bin/python examples/real/01_east_china_temperature_map.py
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(HERE))

import matplotlib

matplotlib.use("Agg")

import cartopy.crs as ccrs
import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import numpy as np
from cartopy.mpl.ticker import LatitudeFormatter, LongitudeFormatter
from matplotlib.cm import ScalarMappable
from matplotlib.colors import Normalize

import _data as data
from gsvi.cartography import north_arrow, scale_bar
from gsvi.presets import load_preset, matplotlib_rc
from gsvi.render import save_figure

PRESET = "cartography"
STEM = ROOT / "examples/real/output/01_east_china_temperature_map"
TITLE = "华东地区 2024 年平均气温"
SUBTITLE = "ERA5 再分析日值年均；圆点为 8 个城市查询点"
PROJ = ccrs.AlbersEqualArea(central_longitude=118.5, central_latitude=32,
                            standard_parallels=(25.0, 40.0))
EXTENT = (113.5, 122.5, 23.2, 38.8)
COLORS = ["#6E8B9E", "#9DB4A0", "#C8B98E", "#B98B6E",
          "#8E6E7E", "#7E9C8F", "#A9A9B5"]
PROVINCE_LABELS = {
    "CN-SD": (118.6, 36.15),
    "CN-JS": (119.75, 33.35),
    "CN-AH": (116.35, 31.55),
    "CN-ZJ": (120.25, 29.05),
    "CN-JX": (115.15, 27.35),
    "CN-FJ": (117.65, 25.85),
}
CITY_OFFSETS = {
    "shanghai": (7, -12),
    "hangzhou": (-7, -13),
    "nanjing": (8, 4),
    "hefei": (-32, 2),
    "fuzhou": (8, -5),
    "nanchang": (-31, 2),
    "jinan": (-31, 2),
    "qingdao": (8, -11),
}


def _true_north_rotation(ax, location):
    x, y = location
    px, py = ax.transData.inverted().transform(ax.transAxes.transform((x, y)))
    lon, lat = ccrs.PlateCarree().transform_point(px, py, ax.projection)
    px_n, py_n = ax.projection.transform_point(lon, lat + 0.05, ccrs.PlateCarree())
    theta = math.degrees(math.atan2(-(px_n - px), py_n - py))
    x0, x1 = ax.get_xlim()
    y0, y1 = ax.get_ylim()
    return math.degrees(math.atan2(
        (y1 - y0) * math.sin(math.radians(theta)),
        (x1 - x0) * math.cos(math.radians(theta)),
    ))


def main() -> None:
    provinces = data.load_provinces()
    context = data.load_china_context()
    rivers = data.load_rivers()
    lakes = data.load_lakes()
    summary = data.city_summary()
    source = data.sources()["datasets"]

    preset = load_preset(PRESET)
    water = preset.raw["map"]["water"]
    muted = preset.raw["ink"].get("secondary", "#4d4d4d")
    boundary = preset.raw["map"]["boundary"]
    graticule = preset.raw["map"]["graticule"]
    norm = Normalize(14.0, 23.0)

    with plt.rc_context(matplotlib_rc(preset)):
        fig = plt.figure(figsize=(183 / 25.4, 140 / 25.4))
        fig.set_layout_engine("none")
        ax = fig.add_axes([0.035, 0.115, 0.40, 0.78],
                          projection=PROJ)
        ax.set_extent(EXTENT, crs=ccrs.PlateCarree())
        ax.set_facecolor(water)

        ax.add_geometries(context.geometry, ccrs.PlateCarree(),
                          facecolor="#f1efe8", edgecolor="#cfcabf",
                          linewidth=0.25, zorder=1)
        for geometry, color in zip(provinces.geometry, COLORS):
            ax.add_geometries([geometry], ccrs.PlateCarree(),
                              facecolor=color, edgecolor="#3a3a3a",
                              linewidth=0.45, zorder=2)
        ax.add_geometries(context.geometry, ccrs.PlateCarree(),
                          facecolor="none", edgecolor=boundary,
                          linewidth=0.45, zorder=3)
        ax.add_geometries(lakes.geometry, ccrs.PlateCarree(),
                          facecolor="#d6e8f0", edgecolor="#6aa5c0",
                          linewidth=0.35, zorder=4)
        ax.add_geometries(rivers.geometry, ccrs.PlateCarree(),
                          facecolor="none", edgecolor="#5b93b0",
                          linewidth=0.35, zorder=4)

        gl = ax.gridlines(crs=ccrs.PlateCarree(), draw_labels=True,
                          xlocs=np.arange(114, 123, 2), ylocs=np.arange(24, 39, 2),
                          color=graticule, linewidth=0.3, linestyle="-",
                          alpha=0.75, zorder=5)
        gl.top_labels = False
        gl.right_labels = False
        gl.rotate_labels = False
        gl.xlabel_style = {"size": 6.3, "color": "#3a3a3a"}
        gl.ylabel_style = {"size": 6.3, "color": "#3a3a3a"}
        gl.xformatter = LongitudeFormatter()
        gl.yformatter = LatitudeFormatter()

        for (_, row), color in zip(provinces.iterrows(), COLORS):
            if row["iso_3166_2"] not in PROVINCE_LABELS:
                continue
            lon, lat = PROVINCE_LABELS[row["iso_3166_2"]]
            ax.text(lon, lat, row["name_zh"],
                    transform=ccrs.PlateCarree(), ha="center", va="center",
                    fontsize=7.5, color="#1a1a1a", zorder=8,
                    path_effects=[pe.withStroke(linewidth=2.2, foreground="white")])

        values = summary["tmean_annual"].to_numpy()
        ax.scatter(summary["lon"], summary["lat"], c=values, cmap="cividis",
                   norm=norm, s=42, transform=ccrs.PlateCarree(),
                   edgecolor="white", linewidth=0.7, zorder=10)
        for slug, row in summary.iterrows():
            dx, dy = CITY_OFFSETS.get(slug, (6, 3))
            ax.annotate(f"{row['name']} {row['tmean_annual']:.1f}",
                        xy=(row["lon"], row["lat"]),
                        xycoords=ccrs.PlateCarree()._as_mpl_transform(ax),
                        xytext=(dx, dy), textcoords="offset points",
                        fontsize=6.3, color="#1a1a1a", zorder=9,
                        path_effects=[pe.withStroke(linewidth=1.8, foreground="white")])

        scale_bar(ax, length_km=200, location=(0.055, 0.055),
                  color=("#1a1a1a", "#ffffff"), preset=preset)
        north_arrow(ax, location=(0.94, 0.92), preset=preset,
                    rotation_deg=_true_north_rotation(ax, (0.94, 0.92)))

        cax = fig.add_axes([0.525, 0.055, 0.235, 0.011])
        cb = fig.colorbar(ScalarMappable(norm=norm, cmap="cividis"), cax=cax,
                          orientation="horizontal")
        cax.set_title("2024 年平均气温 (°C)", fontsize=6.5, pad=3)
        cb.set_ticks([15, 17, 19, 21, 23])
        cb.ax.tick_params(labelsize=6.2, length=2.0, pad=1.5)

        # ---- companion bar panel ------------------------------------------
        order = summary.sort_values("tmean_annual")
        axb = fig.add_axes([0.505, 0.20, 0.255, 0.58])
        y = np.arange(len(order))
        axb.barh(y, order["tmean_annual"], height=0.62,
                 color=[plt.cm.cividis(norm(v)) for v in order["tmean_annual"]],
                 edgecolor="none")
        for yi, (_, row) in zip(y, order.iterrows()):
            axb.text(row["tmean_annual"] + 0.18, yi,
                     f"{row['tmean_annual']:.1f}", va="center", ha="left",
                     fontsize=6.3, color="#1a1a1a")
        axb.set_yticks(y)
        axb.set_yticklabels(order["name"], fontsize=7)
        axb.set_xlim(10, 24)
        axb.set_ylim(-0.6, len(order) - 0.4)
        axb.set_xlabel("年均气温 (°C)", fontsize=7, labelpad=2)
        axb.set_ylabel("城市（按年均温升序）", fontsize=7, labelpad=2)
        axb.set_title("8 个城市年均气温", fontsize=8, pad=4)
        axb.tick_params(axis="x", labelsize=6.3, length=2.2)
        axb.tick_params(axis="y", length=0, pad=2)
        for side in ("top", "right", "left"):
            axb.spines[side].set_visible(False)
        axb.grid(axis="x", color="#e2ded4", linewidth=0.35)
        axb.set_axisbelow(True)

        # ---- text columns --------------------------------------------------
        tx = 0.795
        fig.text(tx, 0.80, "投影 / CRS", ha="left", va="top",
                 fontsize=7.2, fontweight="bold", color="#1a1a1a")
        fig.text(tx, 0.765,
                 "Albers 等积（WGS 84）\n中央经线 118.5°E\n标准纬线 25°N / 40°N",
                 ha="left", va="top", fontsize=6.2, color=muted, linespacing=1.4)
        fig.text(tx, 0.645, "数据与来源", ha="left", va="top",
                 fontsize=7.2, fontweight="bold", color="#1a1a1a")
        fig.text(tx, 0.610,
                 "气温：ERA5 再分析\n（Open-Meteo），2024 年\n日值年均，9 km 网格，\n非气象站观测。\n"
                 "边界：Natural Earth\n1:10m，公有领域。",
                 ha="left", va="top", fontsize=6.2, color=muted, linespacing=1.4)
        fig.text(tx, 0.365, "边界说明", ha="left", va="top",
                 fontsize=7.2, fontweight="bold", color="#1a1a1a")
        fig.text(tx, 0.330,
                 "省界为示意性数据，\n非中国官方标准地图，\n"
                 "不得作为行政边界依据。\n底图：中国省级单元。",
                 ha="left", va="top", fontsize=6.2, color=muted, linespacing=1.4)

        fig.suptitle(TITLE, fontsize=preset.raw["font"]["title_size"], y=0.978)
        fig.text(0.5, 0.940, SUBTITLE, ha="center", va="center", fontsize=7,
                 color=muted)
        fig.text(0.035, 0.022,
                 "数据：ERA5 / Open-Meteo（CC BY 4.0）· 8 个城市查询点，非站点观测",
                 ha="left", va="bottom", fontsize=6.2, color=muted)
        fig.text(0.035, 0.004,
                 "边界：Natural Earth 1:10m（公有领域）· 示意性省界，非中国官方标准地图，"
                 "不作为行政边界依据",
                 ha="left", va="bottom", fontsize=6.2, color=muted)

        result = save_figure(
            fig, STEM, preset=preset, formats=("png", "pdf"),
            meta={
                "title": TITLE,
                "subject": "East China 2024 annual mean temperature at city query points",
                "keywords": "East China, ERA5, Open-Meteo, Natural Earth, Albers, "
                            "annual mean temperature, real data",
                "script": __file__,
                "data": {
                    "synthetic": False,
                    "region": "华东六省一市（山东、江苏、安徽、浙江、江西、福建、上海）",
                    "period": "2024-01-01..2024-12-31",
                    "model": "ERA5 reanalysis via Open-Meteo (9 km grid)",
                    "cities": summary.reset_index()[["slug", "name", "lat", "lon",
                                                     "tmean_annual"]].to_dict("records"),
                    "provenance": {
                        "boundaries": source["east_china_boundaries"],
                        "rivers_lakes": source["rivers_lakes"],
                        "city_climate": source["city_climate"],
                    },
                    "projection": "AlbersEqualArea(118.5, 32, parallels=(25, 40))",
                    "extent": list(EXTENT),
                    "palette": "cividis",
                },
            },
        )

    print(result["qa"]["verdict"], result["files"])


if __name__ == "__main__":
    main()
