"""East China 2024 climate: city precipitation, seasonal cycles, daily series.

Panels
    (a) Annual precipitation at the eight city query points on the same Albers
        map as figure 01, bubble area and colour scaled by 2024 total (mm).
    (b) Monthly mean temperature curves for all eight cities; four cities are
        highlighted and labelled directly.
    (c) Shanghai daily mean temperature with a 31-day centred rolling mean.
    (d) January-to-July slope chart: the seasonal range of each city.
Data    : Open-Meteo Historical Weather API, model=ERA5, daily 2024 values at
          eight city coordinates (Copernicus/ERA5, CC BY 4.0); Natural Earth
          1:10m boundaries/rivers/lakes (public domain, schematic).
Preset  : nature, 183 x 150 mm.
Outputs : examples/real/output/02_east_china_climate_panel.{png,pdf} + sidecars.
Run     : .venv/bin/python examples/real/02_east_china_climate_panel.py
"""
from __future__ import annotations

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
from matplotlib.cm import ScalarMappable
from matplotlib.colors import Normalize

import _data as data
from gsvi.cartography import scale_bar
from gsvi.palettes import to_cmap
from gsvi.presets import load_preset, matplotlib_rc
from gsvi.render import save_figure

PRESET = "nature"
STEM = ROOT / "examples/real/output/02_east_china_climate_panel"
TITLE = "华东城市气候：2024 年季节结构"
PROJ = ccrs.AlbersEqualArea(central_longitude=118.5, central_latitude=32,
                            standard_parallels=(25.0, 40.0))
EXTENT = (113.5, 122.5, 23.2, 38.8)
HIGHLIGHT = {
    "shanghai": "#0072B2",
    "jinan": "#D55E00",
    "fuzhou": "#E69F00",
    "hangzhou": "#009E73",
}
MUTED = "#b8b8b8"
MONTHS = ["J", "F", "M", "A", "M", "J", "J", "A", "S", "O", "N", "D"]


def panel_letter(ax, letter: str) -> None:
    ax.text(-0.10, 1.03, letter, transform=ax.transAxes, fontsize=11,
            fontweight="bold", ha="left", va="bottom")


LABEL_DY = {"shanghai": -7, "hangzhou": 6, "fuzhou": 0, "jinan": 0}


def main() -> None:
    summary = data.city_summary()
    shanghai = data.load_city("shanghai")
    provinces = data.load_provinces()
    context = data.load_china_context()
    rivers = data.load_rivers()
    lakes = data.load_lakes()

    preset = load_preset(PRESET)
    muted = preset.raw["ink"].get("secondary", "#4d4d4d")
    water = preset.raw["map"]["water"]
    boundary = preset.raw["map"]["boundary"]

    with plt.rc_context(matplotlib_rc(preset)):
        fig = plt.figure(figsize=(183 / 25.4, 150 / 25.4))
        fig.set_layout_engine("none")

        # ---- (a) precipitation map ----------------------------------------
        axa = fig.add_axes([0.05, 0.535, 0.40, 0.40], projection=PROJ)
        axa.set_extent(EXTENT, crs=ccrs.PlateCarree())
        axa.set_facecolor(water)
        axa.add_geometries(context.geometry, ccrs.PlateCarree(),
                           facecolor="#f1efe8", edgecolor="#cfcabf",
                           linewidth=0.2, zorder=1)
        axa.add_geometries(provinces.geometry, ccrs.PlateCarree(),
                           facecolor="#e8e4d8", edgecolor="#3a3a3a",
                           linewidth=0.4, zorder=2)
        axa.add_geometries(lakes.geometry, ccrs.PlateCarree(),
                           facecolor="#d6e8f0", edgecolor="#6aa5c0",
                           linewidth=0.3, zorder=3)
        axa.add_geometries(rivers.geometry, ccrs.PlateCarree(),
                           facecolor="none", edgecolor="#5b93b0",
                           linewidth=0.3, zorder=3)
        pnorm = Normalize(0.0, 2200.0)
        size = 18 + summary["precip_annual"] / 11.0
        axa.scatter(summary["lon"], summary["lat"], s=size,
                    c=summary["precip_annual"], cmap=to_cmap("viridis"),
                    norm=pnorm, transform=ccrs.PlateCarree(),
                    edgecolor="white", linewidth=0.7, zorder=6)
        for slug, row in summary.iterrows():
            if slug not in ("jinan", "shanghai", "fuzhou", "hangzhou"):
                continue
            axa.annotate(row["name"], xy=(row["lon"], row["lat"]),
                         xycoords=ccrs.PlateCarree()._as_mpl_transform(axa),
                         xytext=(6, 4), textcoords="offset points",
                         fontsize=6.3, color="#1a1a1a", zorder=7,
                         path_effects=[pe.withStroke(linewidth=1.8,
                                                     foreground="white")])
        scale_bar(axa, length_km=200, location=(0.06, 0.06), preset=preset)
        caxa = fig.add_axes([0.065, 0.482, 0.33, 0.010])
        cba = fig.colorbar(ScalarMappable(norm=pnorm, cmap=to_cmap("viridis")),
                           cax=caxa, orientation="horizontal")
        cba.set_label("2024 年降水总量 (mm)", fontsize=6.8, labelpad=2)
        cba.set_ticks([0, 500, 1000, 1500, 2000])
        cba.ax.tick_params(labelsize=6.2, length=2.0, pad=1.5)
        panel_letter(axa, "a")

        # ---- (b) monthly temperature curves --------------------------------
        axb = fig.add_axes([0.585, 0.545, 0.39, 0.32])
        x = np.arange(1, 13)
        for slug, row in summary.iterrows():
            color = HIGHLIGHT.get(slug, MUTED)
            lw = 1.5 if slug in HIGHLIGHT else 0.8
            axb.plot(x, row["monthly_tmean"], color=color, linewidth=lw,
                     marker="o", markersize=2.2, zorder=3 if slug in HIGHLIGHT else 2)
            if slug in HIGHLIGHT:
                axb.annotate(row["name"], xy=(12.15, row["monthly_tmean"][-1]),
                             xytext=(2, LABEL_DY.get(slug, 0)),
                             textcoords="offset points",
                             fontsize=6.5, color=color, va="center")
        axb.set_xticks(x)
        axb.set_xticklabels(MONTHS, fontsize=6.3)
        axb.set_xlim(0.7, 13.1)
        axb.set_xlabel("月份（2024）", fontsize=7)
        axb.set_ylabel("月均气温 (°C)", fontsize=7)
        axb.tick_params(axis="y", labelsize=6.3)
        axb.grid(axis="y", color="#e6e3da", linewidth=0.35)
        axb.set_axisbelow(True)
        for side in ("top", "right"):
            axb.spines[side].set_visible(False)
        panel_letter(axb, "b")

        # ---- (c) Shanghai daily series ------------------------------------
        axc = fig.add_axes([0.065, 0.10, 0.38, 0.31])
        daily = shanghai["tmean"]
        rolling = daily.rolling(31, center=True, min_periods=10).mean()
        axc.plot(daily.index, daily.values, color="#9ecae1", linewidth=0.6,
                 zorder=2, label="日值")
        axc.plot(rolling.index, rolling.values, color="#0072B2", linewidth=1.6,
                 zorder=3, label="31 日滑动平均")
        axc.set_ylabel("气温 (°C)", fontsize=7)
        axc.set_xlabel("2024 年日期", fontsize=7)
        axc.tick_params(labelsize=6.3)
        axc.grid(axis="y", color="#e6e3da", linewidth=0.35)
        axc.set_axisbelow(True)
        for side in ("top", "right"):
            axc.spines[side].set_visible(False)
        warm = rolling.idxmax()
        cold = rolling.idxmin()
        axc.annotate(f"最暖 {rolling.max():.1f}°C\n{warm:%m-%d}",
                     xy=(warm, rolling.max()), xytext=(-52, -18),
                     textcoords="offset points", fontsize=6.2, color="#a63603",
                     arrowprops={"arrowstyle": "-", "lw": 0.5, "color": "#a63603"})
        axc.annotate(f"最冷 {rolling.min():.1f}°C\n{cold:%m-%d}",
                     xy=(cold, rolling.min()), xytext=(8, 10),
                     textcoords="offset points", fontsize=6.2, color="#08519c",
                     arrowprops={"arrowstyle": "-", "lw": 0.5, "color": "#08519c"})
        axc.legend(loc="upper left", fontsize=6.2, frameon=False,
                   handlelength=1.6, borderpad=0.2)
        panel_letter(axc, "c")

        # ---- (d) seasonal warming range ------------------------------------
        axd = fig.add_axes([0.585, 0.10, 0.37, 0.31])
        order = summary.sort_values("range")
        y = np.arange(len(order))
        axd.barh(y, order["range"], height=0.62,
                 color=[HIGHLIGHT.get(s, "#b8b8b8") for s in order.index],
                 edgecolor="none")
        for yi, (slug, row) in zip(y, order.iterrows()):
            axd.text(row["range"] + 0.4, yi, f"{row['range']:.1f}",
                     va="center", ha="left", fontsize=6.3, color="#1a1a1a")
        axd.set_yticks(y)
        axd.set_yticklabels(order["name"], fontsize=6.8)
        axd.set_xlim(0, 32)
        axd.set_ylim(-0.6, len(order) - 0.4)
        axd.set_xlabel("1 月→7 月升温幅度 (°C)", fontsize=7)
        axd.set_ylabel("城市", fontsize=7)
        axd.tick_params(axis="x", labelsize=6.3)
        axd.tick_params(axis="y", length=0, pad=2)
        axd.grid(axis="x", color="#e6e3da", linewidth=0.35)
        axd.set_axisbelow(True)
        for side in ("top", "right", "left"):
            axd.spines[side].set_visible(False)
        panel_letter(axd, "d")

        fig.suptitle(TITLE, fontsize=preset.raw["font"]["title_size"], y=0.975)
        fig.text(0.5, 0.945,
                 "ERA5 再分析（9 km 网格）城市查询点；2024 年 366 天",
                 ha="center", va="center", fontsize=7, color=muted)
        fig.text(0.5, 0.015,
                 "数据：ERA5 / Open-Meteo（CC BY 4.0）· 边界：Natural Earth（公有领域，示意性，"
                 "非中国官方标准地图）",
                 ha="center", va="bottom", fontsize=6.2, color=muted)

        result = save_figure(
            fig, STEM, preset=preset, formats=("png", "pdf"),
            meta={
                "title": TITLE,
                "subject": "East China 2024 climate panel from ERA5 city query points",
                "keywords": "East China, ERA5, precipitation, seasonal cycle, "
                            "daily temperature, slope chart, real data",
                "script": __file__,
                "data": {
                    "synthetic": False,
                    "period": "2024-01-01..2024-12-31",
                    "model": "ERA5 reanalysis via Open-Meteo (9 km grid)",
                    "cities": summary.reset_index()[["slug", "name", "tmean_annual",
                                                     "precip_annual"]].to_dict("records"),
                    "provenance": {
                        "city_climate": data.sources()["datasets"]["city_climate"],
                        "boundaries": data.sources()["datasets"]["east_china_boundaries"],
                    },
                    "highlight_threshold": "four labelled cities only; all eight drawn",
                },
            },
        )

    print(result["qa"]["verdict"], result["files"])


if __name__ == "__main__":
    main()
