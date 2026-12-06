"""South China 2025 annual mean temperature at ten city query points.

Chart      : Albers Equal Area map of Guangdong, Guangxi, Hainan and Fujian,
             with Natural Earth province fills, neighbouring-country context,
             rivers and lakes, a 2-degree graticule, city points coloured by
             2025 annual mean temperature, scale bar and true-north arrow;
             companion bar panel ranks the ten cities.
Data       : real data cached by ``scripts/fetch_south_china.py``:
             - Natural Earth 1:10m admin-1 / admin-0 boundaries, rivers, lakes
               (public domain; schematic boundaries, not an official map);
             - Open-Meteo Historical Weather API, model=ERA5, daily 2025 values
               at ten city coordinates (Copernicus/ERA5, CC BY 4.0).
             ERA5 is a ~9 km reanalysis grid, not a station observation.
Projection : ccrs.AlbersEqualArea(central_longitude=112.5, central_latitude=22.5,
             standard_parallels=(18, 26)); extent [104.6, 120.2, 17.9, 27.2].
Preset     : cartography (183 x 140 mm).
Outputs    : examples/south-china/output/01_south_china_temperature_map.{png,pdf}
             plus .qa.json and .meta.json sidecars.
Run        : .venv/bin/python examples/south-china/01_south_china_temperature_map.py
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
import _style as style
from gsvi.cartography import north_arrow, scale_bar
from gsvi.presets import load_preset, matplotlib_rc
from gsvi.render import save_figure

PRESET = "cartography"
STEM = ROOT / "examples/south-china/output/01_south_china_temperature_map"
TITLE = "华南地区 2025 年平均气温"
SUBTITLE = "ERA5 再分析日值年均；圆点为 10 个城市查询点"
PROJ = ccrs.AlbersEqualArea(central_longitude=112.5, central_latitude=22.5,
                            standard_parallels=(18.0, 26.0))
EXTENT = (104.6, 120.2, 17.9, 27.2)
COLORS = style.PROVINCE_COLORS
PROVINCE_LABELS = {
    "CN-GD": (113.9, 23.9),
    "CN-GX": (108.5, 23.6),
    "CN-HI": (109.65, 18.95),
    "CN-FJ": (116.6, 26.35),
}
CITY_OFFSETS = {
    "guangzhou": (-42, 6),
    "shenzhen": (8, -9),
    "nanning": (-34, 2),
    "haikou": (-34, 3),
    "fuzhou": (-42, -10),
    "xiamen": (6, -11),
    "guilin": (-34, 2),
    "shantou": (8, 4),
    "zhanjiang": (-44, -8),
    "sanya": (6, -3),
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
    countries = data.load_countries()
    rivers = data.load_rivers()
    lakes = data.load_lakes()
    summary = data.city_summary()
    source = data.sources()["datasets"]

    preset = load_preset(PRESET)
    water = style.WATER
    muted = preset.raw["ink"].get("secondary", "#4d4d4d")
    boundary = preset.raw["map"]["boundary"]
    graticule = preset.raw["map"]["graticule"]
    norm = Normalize(21.0, 26.0)

    with plt.rc_context(matplotlib_rc(preset)):
        fig = plt.figure(figsize=(183 / 25.4, 140 / 25.4), facecolor=style.PAPER)
        fig.set_layout_engine("none")
        ax = fig.add_axes([0.055, 0.37, 0.48, 0.45], projection=PROJ)
        ax.set_extent(EXTENT, crs=ccrs.PlateCarree())
        ax.set_facecolor(water)
        ax.patch.set_alpha(1.0)

        ax.add_geometries(countries.geometry, ccrs.PlateCarree(),
                          facecolor="#f3f1ea", edgecolor="#d9d5ca",
                          linewidth=0.3, zorder=1)
        ax.add_geometries(context.geometry, ccrs.PlateCarree(),
                          facecolor="#f1efe8", edgecolor="#cfcabf",
                          linewidth=0.22, zorder=1)
        for geometry, color in zip(provinces.geometry, COLORS):
            ax.add_geometries([geometry], ccrs.PlateCarree(),
                              facecolor=color, edgecolor="#3a3a3a",
                              linewidth=0.45, zorder=2)
        ax.add_geometries(context.geometry, ccrs.PlateCarree(),
                          facecolor="none", edgecolor=boundary,
                          linewidth=0.45, zorder=3)
        ax.add_geometries(lakes.geometry, ccrs.PlateCarree(),
                          facecolor=style.LAKE, edgecolor=style.RIVER,
                          linewidth=0.35, zorder=4)
        ax.add_geometries(rivers.geometry, ccrs.PlateCarree(),
                          facecolor="none", edgecolor=style.RIVER,
                          linewidth=0.35, zorder=4)

        gl = ax.gridlines(crs=ccrs.PlateCarree(), draw_labels=True,
                          xlocs=np.arange(105, 121, 3), ylocs=np.arange(18, 28, 2),
                          color=graticule, linewidth=0.3, linestyle="-",
                          alpha=0.75, zorder=5)
        gl.top_labels = False
        gl.right_labels = False
        gl.rotate_labels = False
        gl.xlabel_style = {"size": 6.3, "color": "#3a3a3a"}
        gl.ylabel_style = {"size": 6.3, "color": "#3a3a3a"}
        gl.xformatter = LongitudeFormatter()
        gl.yformatter = LatitudeFormatter()
        ax.set_xlabel("经度 (°E)", fontsize=6.6, labelpad=2)
        ax.set_ylabel("纬度 (°N)", fontsize=6.6, labelpad=2)

        for (_, row), color in zip(provinces.iterrows(), COLORS):
            lon, lat = PROVINCE_LABELS[row["iso_3166_2"]]
            ax.text(lon, lat, row["name_zh"].replace("省", "").replace("壮族自治区", ""),
                    transform=ccrs.PlateCarree(), ha="center", va="center",
                    fontsize=7.2, color="#1a1a1a", zorder=8,
                    path_effects=[pe.withStroke(linewidth=2.2, foreground="white")])

        values = summary["tmean_annual"].to_numpy()
        ax.scatter(summary["lon"], summary["lat"], c=values,
                   cmap=style.TEMPERATURE_CMAP, norm=norm, s=42,
                   transform=ccrs.PlateCarree(),
                   edgecolor="white", linewidth=0.7, zorder=10)
        for slug, row in summary.iterrows():
            dx, dy = CITY_OFFSETS.get(slug, (6, 3))
            ax.annotate(f"{row['name']} {row['tmean_annual']:.1f}",
                        xy=(row["lon"], row["lat"]),
                        xycoords=ccrs.PlateCarree()._as_mpl_transform(ax),
                        xytext=(dx, dy), textcoords="offset points",
                        fontsize=6.3, color="#1a1a1a", zorder=9,
                        path_effects=[pe.withStroke(linewidth=1.8, foreground="white")])

        scale_bar(ax, length_km=300, location=(0.045, 0.06),
                  color=("#1a1a1a", "#ffffff"), preset=preset)
        north_arrow(ax, location=(0.93, 0.90), preset=preset,
                    rotation_deg=_true_north_rotation(ax, (0.93, 0.90)))

        cax = fig.add_axes([0.08, 0.305, 0.29, 0.011])
        cb = fig.colorbar(
            ScalarMappable(norm=norm, cmap=style.TEMPERATURE_CMAP),
            cax=cax, orientation="horizontal")
        cax.set_title("2025 年平均气温 (°C)", fontsize=6.5, pad=3)
        cb.set_ticks([21, 22, 23, 24, 25, 26])
        cb.ax.tick_params(labelsize=6.2, length=2.0, pad=1.5)

        # ---- companion bar panel ------------------------------------------
        order = summary.sort_values("tmean_annual")
        axb = fig.add_axes([0.60, 0.46, 0.36, 0.33])
        axb.set_facecolor(style.PAPER)
        y = np.arange(len(order))
        axb.barh(y, order["tmean_annual"], height=0.62,
                 color=[style.TEMPERATURE_CMAP(norm(v))
                        for v in order["tmean_annual"]],
                 edgecolor="none")
        for yi, (_, row) in zip(y, order.iterrows()):
            axb.text(row["tmean_annual"] + 0.09, yi,
                     f"{row['tmean_annual']:.1f}", va="center", ha="left",
                     fontsize=6.3, color="#1a1a1a")
        axb.set_yticks(y)
        axb.set_yticklabels(order["name"], fontsize=6.6)
        axb.set_xlim(20, 26)
        axb.set_ylim(-0.6, len(order) - 0.4)
        axb.set_xlabel("年均气温 (°C)", fontsize=7, labelpad=2)
        axb.set_ylabel("城市（按年均温升序）", fontsize=6.6, labelpad=2)
        axb.set_title("10 个城市年均气温", fontsize=8, pad=4)
        axb.tick_params(axis="x", labelsize=6.3, length=2.2)
        axb.tick_params(axis="y", length=0, pad=2)
        for side in ("top", "right", "left"):
            axb.spines[side].set_visible(False)
        axb.grid(axis="x", color="#e2ded4", linewidth=0.35)
        axb.set_axisbelow(True)

        # ---- text columns --------------------------------------------------
        tx = 0.60
        fig.text(tx, 0.385, "投影 / CRS", ha="left", va="top",
                 fontsize=7.2, fontweight="bold", color="#1a1a1a")
        fig.text(tx, 0.352,
                 "Albers 等积（WGS 84）\n中央经线 112.5°E\n标准纬线 18°N / 26°N",
                 ha="left", va="top", fontsize=6.2, color=style.MUTED, linespacing=1.4)
        fig.text(tx + 0.135, 0.385, "数据与来源", ha="left", va="top",
                 fontsize=7.2, fontweight="bold", color="#1a1a1a")
        fig.text(tx + 0.135, 0.352,
                 "气温：ERA5 再分析（Open-Meteo）\n2025 年日值年均，约 9 km 网格，\n"
                 "非气象站观测。\n边界：Natural Earth 1:10m，公有领域。",
                 ha="left", va="top", fontsize=6.2, color=muted, linespacing=1.4)

        fig.text(tx, 0.185, "边界说明", ha="left", va="top",
                 fontsize=7.2, fontweight="bold", color="#1a1a1a")
        fig.text(tx, 0.152,
                 "省界为示意性数据，非中国官方标准地图，\n"
                 "不得作为行政边界依据。香港、澳门按城市\n"
                 "点处理，未绘制同级行政界。底图为周边\n"
                 "国家与中国省级单元。",
                 ha="left", va="top", fontsize=6.2, color=muted, linespacing=1.4)

        fig.suptitle(TITLE, fontsize=preset.raw["font"]["title_size"], y=0.978)
        fig.text(0.5, 0.940, SUBTITLE, ha="center", va="center", fontsize=7,
                 color=muted)
        fig.text(0.035, 0.022,
                 "数据：ERA5 / Open-Meteo（CC BY 4.0）· 10 个城市查询点，非站点观测",
                 ha="left", va="bottom", fontsize=6.2, color=muted)
        fig.text(0.035, 0.004,
                 "边界：Natural Earth 1:10m（公有领域）· 示意性省界，非中国官方标准地图，"
                 "不作为行政边界依据",
                 ha="left", va="bottom", fontsize=6.2, color=muted)

        result = save_figure(
            fig, STEM, preset=preset, formats=("png", "pdf"),
            meta={
                "title": TITLE,
                "subject": "South China 2025 annual mean temperature at city query points",
                "keywords": "South China, Guangdong, Guangxi, Hainan, Fujian, ERA5, "
                            "Open-Meteo, Natural Earth, Albers, annual mean temperature",
                "script": __file__,
                "data": {
                    "synthetic": False,
                    "region": "华南四省区（广东、广西、海南、福建）",
                    "period": "2025-01-01..2025-12-31",
                    "model": "ERA5 reanalysis via Open-Meteo (9 km grid)",
                    "cities": summary.reset_index()[["slug", "name", "lat", "lon",
                                                     "tmean_annual"]].to_dict("records"),
                    "provenance": {
                        "boundaries": source["south_china_boundaries"],
                        "city_climate": source["south_china_city_climate"],
                    },
                    "projection": "AlbersEqualArea(112.5, 22.5, parallels=(18, 26))",
                    "extent": list(EXTENT),
                    "palette": "warm cream-sand-rust",
                },
            },
        )

    print(result["qa"]["verdict"], result["files"])


if __name__ == "__main__":
    main()
