"""South China 2025 climate: city precipitation, seasonal cycles, daily series.

Panels
    (a) Annual precipitation at the ten city query points on an Albers map;
        bubble area and colour scale with the 2025 total (mm).
    (b) Monthly mean temperature curves for all ten cities; four are
        highlighted and labelled directly.
    (c) Guangzhou daily mean temperature with a 31-day centred rolling mean.
    (d) January-to-July slope chart: the seasonal range of each city.
Data    : Open-Meteo Historical Weather API, model=ERA5, daily 2025 values at
          ten city coordinates (Copernicus/ERA5, CC BY 4.0); Natural Earth
          1:10m boundaries/rivers/lakes (public domain, schematic).
Preset  : nature, 183 x 150 mm, warm palette.
Outputs : examples/south-china/output/02_south_china_climate_panel.{png,pdf}
          plus sidecars.
Run     : .venv/bin/python examples/south-china/02_south_china_climate_panel.py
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
import matplotlib.dates as mdates
import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.cm import ScalarMappable
from matplotlib.colors import Normalize

import _data as data
import _style as style
from gsvi.cartography import scale_bar
from gsvi.presets import load_preset, matplotlib_rc
from gsvi.render import save_figure

PRESET = "nature"
STEM = ROOT / "examples/south-china/output/02_south_china_climate_panel"
TITLE = "华南城市气候：2025 年季节结构"
PROJ = ccrs.AlbersEqualArea(central_longitude=112.5, central_latitude=22.5,
                            standard_parallels=(18.0, 26.0))
EXTENT = (104.6, 120.2, 17.9, 27.2)
HIGHLIGHT = {
    "guangzhou": (style.ACCENTS[0], "广州"),
    "haikou": (style.ACCENTS[1], "海口"),
    "fuzhou": (style.ACCENTS[2], "福州"),
    "guilin": (style.ACCENTS[3], "桂林"),
}
MUTED = "#c3ae93"
MONTHS = ["1", "2", "3", "4", "5", "6", "7", "8", "9", "10", "11", "12"]


def panel_letter(ax, letter: str, x: float = -0.10) -> None:
    ax.text(x, 1.02, letter, transform=ax.transAxes, fontsize=11,
            fontweight="bold", ha="left", va="bottom", color=style.INK)


def main() -> None:
    summary = data.city_summary()
    guangzhou = data.load_city("guangzhou")
    provinces = data.load_provinces()
    context = data.load_china_context()
    rivers = data.load_rivers()
    lakes = data.load_lakes()

    preset = load_preset(PRESET)
    muted = style.MUTED

    with plt.rc_context(matplotlib_rc(preset)):
        fig = plt.figure(figsize=(183 / 25.4, 150 / 25.4), facecolor=style.PAPER)
        fig.set_layout_engine("none")

        # ---- (a) precipitation map ----------------------------------------
        axa = fig.add_axes([0.05, 0.585, 0.40, 0.313], projection=PROJ)
        axa.set_extent(EXTENT, crs=ccrs.PlateCarree())
        axa.set_facecolor(style.WATER)
        axa.add_geometries(context.geometry, ccrs.PlateCarree(),
                           facecolor="#f1efe8", edgecolor="#cfcabf",
                           linewidth=0.2, zorder=1)
        axa.add_geometries(provinces.geometry, ccrs.PlateCarree(),
                           facecolor="#f4d7ad", edgecolor="#5a4a3a",
                           linewidth=0.4, zorder=2)
        axa.add_geometries(lakes.geometry, ccrs.PlateCarree(),
                           facecolor=style.LAKE, edgecolor=style.RIVER,
                           linewidth=0.3, zorder=3)
        axa.add_geometries(rivers.geometry, ccrs.PlateCarree(),
                           facecolor="none", edgecolor=style.RIVER,
                           linewidth=0.3, zorder=3)
        pnorm = Normalize(1500.0, 2050.0)
        size = 18 + (summary["precip_annual"] - 1500.0) / 7.5
        axa.scatter(summary["lon"], summary["lat"], s=size,
                    c=summary["precip_annual"], cmap=style.PRECIP_CMAP,
                    norm=pnorm, transform=ccrs.PlateCarree(),
                    edgecolor="white", linewidth=0.7, zorder=6)
        for slug, (color, label) in HIGHLIGHT.items():
            row = summary.loc[slug]
            dx = -34 if slug == "fuzhou" else 6
            axa.annotate(label, xy=(row["lon"], row["lat"]),
                         xycoords=ccrs.PlateCarree()._as_mpl_transform(axa),
                         xytext=(dx, 4), textcoords="offset points",
                         fontsize=6.3, color=style.INK, zorder=7,
                         path_effects=[pe.withStroke(linewidth=1.8,
                                                     foreground="white")])
        axa.set_xlabel("经度 (°E)", fontsize=6.2, labelpad=1)
        axa.set_ylabel("纬度 (°N)", fontsize=6.2, labelpad=1)
        scale_bar(axa, length_km=300, location=(0.05, 0.06),
                  color=(style.INK, "#ffffff"), preset=preset)
        caxa = fig.add_axes([0.07, 0.545, 0.29, 0.010])
        cba = fig.colorbar(
            ScalarMappable(norm=pnorm, cmap=style.PRECIP_CMAP),
            cax=caxa, orientation="horizontal")
        cba.set_label("2025 年降水总量 (mm)", fontsize=6.8, labelpad=2)
        cba.ax.tick_params(labelsize=6.2, length=2.0, pad=1.5)
        panel_letter(axa, "a", x=-0.07)

        # ---- (b) seasonal temperature curves ------------------------------
        axb = fig.add_axes([0.565, 0.575, 0.40, 0.315])
        axb.set_facecolor(style.PAPER)
        months = np.arange(1, 13)
        label_dy = {"haikou": 0.55, "guangzhou": 0.0,
                    "fuzhou": 0.35, "guilin": -0.55}
        for slug, row in summary.iterrows():
            values = np.asarray(row["monthly_tmean"], dtype=float)
            if slug in HIGHLIGHT:
                color, label = HIGHLIGHT[slug]
                axb.plot(months, values, color=color, linewidth=1.4,
                         marker="o", markersize=2.4, zorder=3)
                axb.annotate(label, xy=(12.12, values[-1] + label_dy[slug]),
                             xytext=(2, 0), textcoords="offset points",
                             fontsize=6.3, color=color, va="center")
            else:
                axb.plot(months, values, color=MUTED, linewidth=0.8,
                         zorder=2)
        axb.set_xlim(0.7, 12.9)
        axb.set_xticks(months, MONTHS)
        axb.set_xlabel("月份")
        axb.set_ylabel("月平均气温 (°C)")
        axb.tick_params(labelsize=6.3)
        axb.grid(axis="y", color="#e8dfcf", linewidth=0.35)
        axb.set_axisbelow(True)
        for side in ("top", "right"):
            axb.spines[side].set_visible(False)
        panel_letter(axb, "b")

        # ---- (c) Guangzhou daily series -----------------------------------
        axc = fig.add_axes([0.075, 0.115, 0.385, 0.30])
        axc.set_facecolor(style.PAPER)
        daily = guangzhou["tmean"]
        roll = daily.rolling(31, center=True, min_periods=15).mean()
        axc.plot(daily.index, daily.values, color="#e3bd8d",
                 linewidth=0.55, zorder=2, label="日平均")
        axc.plot(roll.index, roll.values, color=style.ACCENTS[0],
                 linewidth=1.6, zorder=3, label="31 天滑动平均")
        axc.set_ylim(8, 33)
        axc.set_xlim(pd.Timestamp("2025-01-01"), pd.Timestamp("2025-12-31"))
        axc.set_ylabel("气温 (°C)")
        axc.set_xlabel("2025 年")
        axc.xaxis.set_major_locator(mdates.MonthLocator(interval=2))
        axc.xaxis.set_major_formatter(mdates.DateFormatter("%m月"))
        axc.tick_params(labelsize=6.3)
        axc.grid(axis="y", color="#e8dfcf", linewidth=0.35)
        axc.set_axisbelow(True)
        for side in ("top", "right"):
            axc.spines[side].set_visible(False)
        axc.legend(loc="upper left", frameon=False, fontsize=6.2,
                   handlelength=1.6, borderaxespad=0.2)
        panel_letter(axc, "c")

        # ---- (d) January vs July dumbbell chart ---------------------------
        axd = fig.add_axes([0.575, 0.115, 0.39, 0.30])
        axd.set_facecolor(style.PAPER)
        order = summary.sort_values("jan")
        ypos = np.arange(len(order), dtype=float)
        for yi, (slug, row) in zip(ypos, order.iterrows()):
            jan, jul = float(row["jan"]), float(row["jul"])
            if slug in HIGHLIGHT:
                color, _ = HIGHLIGHT[slug]
                axd.plot([jan, jul], [yi, yi], color=color, linewidth=1.6,
                         zorder=3, solid_capstyle="round")
                axd.scatter([jan, jul], [yi, yi], color=color, s=16,
                            zorder=4, edgecolor="white", linewidth=0.6)
            else:
                axd.plot([jan, jul], [yi, yi], color=MUTED, linewidth=1.0,
                         zorder=2, solid_capstyle="round")
                axd.scatter([jan, jul], [yi, yi], color=MUTED, s=11,
                            zorder=3, edgecolor="white", linewidth=0.5)
            axd.annotate(f"{jan:.1f}", xy=(jan - 0.3, yi), ha="right",
                         va="center", fontsize=6.0, color=muted)
            axd.annotate(f"{jul:.1f}", xy=(jul + 0.25, yi), ha="left",
                         va="center", fontsize=6.0, color=muted)
        axd.set_yticks(ypos, order["name"], fontsize=6.4)
        axd.set_xlim(10.0, 32.2)
        axd.set_ylim(-0.6, len(order) - 0.4)
        axd.set_xlabel("月平均气温 (°C)：1 月 → 7 月")
        axd.set_ylabel("城市（按 1 月气温升序）", fontsize=6.2, labelpad=2)
        axd.tick_params(axis="x", labelsize=6.3)
        axd.tick_params(axis="y", length=0, pad=2)
        axd.grid(axis="x", color="#e8dfcf", linewidth=0.35)
        axd.set_axisbelow(True)
        for side in ("top", "right", "left"):
            axd.spines[side].set_visible(False)
        panel_letter(axd, "d")

        fig.text(0.5, 0.975, TITLE, ha="center", va="top", fontsize=9,
                 fontweight="bold", color=style.INK)
        fig.text(0.5, 0.940,
                 "ERA5 再分析日值（约 9 km 网格，非气象站观测）· 2025 年",
                 ha="center", va="center", fontsize=7, color=muted)
        fig.text(0.045, 0.022,
                 "数据：Open-Meteo / ERA5（CC BY 4.0）· 10 个城市查询点",
                 ha="left", va="bottom", fontsize=6.2, color=muted)
        fig.text(0.045, 0.004,
                 "边界：Natural Earth 1:10m（公有领域）· 示意性省界，非中国官方标准地图",
                 ha="left", va="bottom", fontsize=6.2, color=muted)

        result = save_figure(
            fig, STEM, preset=preset, formats=("png", "pdf"),
            meta={
                "title": TITLE,
                "subject": "South China 2025 city climate seasonal structure",
                "keywords": "South China, ERA5, Open-Meteo, seasonal cycle, "
                            "precipitation, slope chart, real data",
                "script": __file__,
                "data": {
                    "synthetic": False,
                    "region": "华南四省区（广东、广西、海南、福建）",
                    "period": "2025-01-01..2025-12-31",
                    "model": "ERA5 reanalysis via Open-Meteo (9 km grid)",
                    "cities": summary.reset_index()[["slug", "name", "lat", "lon",
                                                     "tmean_annual",
                                                     "precip_annual"]].to_dict("records"),
                    "provenance": data.sources()["datasets"],
                    "palette": "warm cream-sand-rust",
                },
            },
        )

    print(result["qa"]["verdict"], result["files"])


if __name__ == "__main__":
    main()
