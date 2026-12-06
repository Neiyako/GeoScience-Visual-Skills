"""South China 2025 climate in four warm gradient-coded panels.

Panels
    (a) Annual precipitation at the ten city query points; within-bar
        gradient on a sand-to-umber ramp.
    (b) Monthly mean temperature curves; every segment is coloured by month
        (warm seasonal ramp), four cities highlighted and labelled.
    (c) Latitude vs annual mean temperature; point colour = annual mean,
        with a least-squares fit and its 95% confidence band.
    (d) Hovmöller-style city-by-day temperature heatmap, cities sorted by
        latitude, with 20 and 25 °C isotherms.
Data    : Open-Meteo Historical Weather API, model=ERA5, daily 2025 values at
          ten city coordinates (Copernicus/ERA5, CC BY 4.0).
Preset  : nature, 183 x 140 mm, warm palette.
Outputs : examples/south-china/output/06_south_china_gradient_stats.{png,pdf}
          plus sidecars.
Run     : .venv/bin/python examples/south-china/06_south_china_gradient_stats.py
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

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.cm import ScalarMappable
from matplotlib.colors import LinearSegmentedColormap, Normalize
from scipy.stats import linregress, t as t_dist

import _data as data
import _style as style
from gsvi.gradients import gradient_bar, gradient_line
from gsvi.presets import load_preset, matplotlib_rc
from gsvi.render import save_figure

PRESET = "nature"
STEM = ROOT / "examples/south-china/output/06_south_china_gradient_stats"
TITLE = "华南城市气候的暖色渐变编码（2025）"
MONTHS = ["J", "F", "M", "A", "M", "J", "J", "A", "S", "O", "N", "D"]
HIGHLIGHT = {
    "guangzhou": (style.ACCENTS[0], "广州", 4, -6),
    "haikou": (style.ACCENTS[1], "海口", 4, 6),
    "fuzhou": (style.ACCENTS[2], "福州", 5, 0.9),
    "guilin": (style.ACCENTS[3], "桂林", 5, -0.9),
}
CITY_OFFSETS = {
    "sanya": (-10, 6),
    "haikou": (4, 5),
    "zhanjiang": (4, 4),
    "shenzhen": (3, 8),
    "guangzhou": (-34, -2),
    "shantou": (3, -9),
    "nanning": (-34, -4),
    "xiamen": (4, 3),
    "fuzhou": (4, 0),
    "guilin": (4, 2),
}
MUTED = "#c3ae93"

# 暖色季节渐变：冬浅奶油、夏深铁锈，再回到奶油。
SEASON_CMAP = LinearSegmentedColormap.from_list(
    "gsvi-warm-season",
    [
        (0.00, "#fff3cf"),
        (0.22, "#ffc247"),
        (0.45, "#ff8a3d"),
        (0.62, "#c02622"),
        (0.82, "#ff8a3d"),
        (1.00, "#fff3cf"),
    ],
)
TEMP_CMAP = style.TEMPERATURE_CMAP


def panel_letter(ax, letter: str) -> None:
    ax.text(-0.12, 1.03, letter, transform=ax.transAxes, fontsize=11,
            fontweight="bold", ha="left", va="bottom", color=style.INK)


def add_colorbar(fig, ax, mappable, rect, label, ticks, ticklabels=None):
    cax = ax.inset_axes(rect)
    cb = fig.colorbar(mappable, cax=cax, orientation="horizontal")
    cb.set_ticks(ticks)
    if ticklabels is not None:
        cb.set_ticklabels(ticklabels)
    cb.set_label(label, fontsize=6.2, labelpad=2.0)
    cb.ax.tick_params(labelsize=6.0, length=1.5, width=0.4, pad=0.8)
    cb.outline.set_linewidth(0.3)
    return cb


def main() -> None:
    summary = data.city_summary()
    monthly = np.vstack([np.asarray(v, dtype=float)
                         for v in summary["monthly_tmean"]])
    lat_order = summary.sort_values("lat")

    # Daily matrix, cities sorted by latitude.
    daily = {}
    for slug, row in lat_order.iterrows():
        frame = data.load_city(slug)
        daily[slug] = frame["tmean"].to_numpy(dtype=float)
    matrix = np.vstack([daily[slug] for slug in lat_order.index])
    dates = data.load_city(lat_order.index[0]).index

    preset = load_preset(PRESET)
    muted = style.MUTED

    with plt.rc_context(matplotlib_rc(preset)):
        fig = plt.figure(figsize=(183 / 25.4, 140 / 25.4), facecolor=style.PAPER)
        fig.set_layout_engine("none")

        # ---- (a) annual precipitation, within-bar gradient -----------------
        ax_a = fig.add_axes([0.08, 0.57, 0.385, 0.31])
        ax_a.set_facecolor(style.PAPER)
        order = summary.sort_values("precip_annual")
        xpos = np.arange(len(order), dtype=float)
        precip = order["precip_annual"].to_numpy(dtype=float)
        gradient_bar(ax_a, xpos, precip - 1400.0, bottom=1400.0, width=0.66,
                     cmap=style.PRECIP_CMAP, lighten=0.55, zorder=2)
        for xi, value in zip(xpos, precip):
            ax_a.text(xi, value + 8, f"{value:.0f}", ha="center",
                      va="bottom", fontsize=6.0, color=style.INK)
        ax_a.set_xticks(xpos, order["name"])
        ax_a.set_xlim(-0.6, len(order) - 0.4)
        ax_a.set_ylim(1400.0, float(precip.max()) * 1.08)
        ax_a.set_xlabel("城市")
        ax_a.set_ylabel("2025 年降水总量 (mm)")
        ax_a.tick_params(axis="x", length=0, pad=2, labelsize=6.0)
        ax_a.tick_params(axis="y", labelsize=6.0)
        ax_a.grid(axis="y", color="#e8dfcf", linewidth=0.35)
        ax_a.set_axisbelow(True)
        for side in ("top", "right"):
            ax_a.spines[side].set_visible(False)
        cax_a = fig.add_axes([0.10, 0.500, 0.24, 0.008])
        cb_a = fig.colorbar(
            ScalarMappable(norm=Normalize(float(precip.min()),
                                          float(precip.max())),
                           cmap=style.PRECIP_CMAP),
            cax=cax_a, orientation="horizontal")
        cb_a.set_label("柱色：降水 (mm)", fontsize=6.2, labelpad=2)
        cb_a.set_ticks([1550, 1750, 1950])
        cb_a.ax.tick_params(labelsize=6.0, length=1.5, width=0.4, pad=0.8)
        cb_a.outline.set_linewidth(0.3)
        panel_letter(ax_a, "a")

        # ---- (b) monthly curves, gradient by month ------------------------
        ax_b = fig.add_axes([0.565, 0.57, 0.385, 0.31])
        ax_b.set_facecolor(style.PAPER)
        months = np.arange(1, 13, dtype=float)
        for slug, row in summary.iterrows():
            values = np.asarray(row["monthly_tmean"], dtype=float)
            if slug in HIGHLIGHT:
                color, label, dx, dy = HIGHLIGHT[slug]
                gradient_line(ax_b, months, values, cmap=SEASON_CMAP,
                              linewidth=1.6, zorder=3)
                ax_b.annotate(label, xy=(12.1, values[-1]),
                              xytext=(dx, dy), textcoords="offset points",
                              fontsize=6.2, color=color, va="center")
            else:
                ax_b.plot(months, values, color=MUTED, linewidth=0.7,
                          zorder=2)
        ax_b.set_xlim(0.7, 12.8)
        ax_b.set_xticks(months, MONTHS)
        ax_b.set_xlabel("月份")
        ax_b.set_ylabel("月平均气温 (°C)")
        ax_b.tick_params(labelsize=6.0)
        ax_b.grid(axis="y", color="#e8dfcf", linewidth=0.35)
        ax_b.set_axisbelow(True)
        for side in ("top", "right"):
            ax_b.spines[side].set_visible(False)
        panel_letter(ax_b, "b")

        # ---- (c) latitude vs annual mean temperature ----------------------
        ax_c = fig.add_axes([0.08, 0.135, 0.385, 0.27])
        ax_c.set_facecolor(style.PAPER)
        x = summary["lat"].to_numpy(dtype=float)
        y = summary["tmean_annual"].to_numpy(dtype=float)
        fit = linregress(x, y)
        grid_x = np.linspace(x.min() - 0.3, x.max() + 0.3, 100)
        grid_y = fit.intercept + fit.slope * grid_x
        n = len(x)
        resid = y - (fit.intercept + fit.slope * x)
        s_err = np.sqrt(np.sum(resid ** 2) / (n - 2))
        mean_x = x.mean()
        ssx = np.sum((x - mean_x) ** 2)
        tcrit = t_dist.ppf(0.975, df=n - 2)
        band = tcrit * s_err * np.sqrt(1.0 / n + (grid_x - mean_x) ** 2 / ssx)
        ax_c.fill_between(grid_x, grid_y - band, grid_y + band,
                          color="#e6c9a4", alpha=0.45, linewidth=0, zorder=1)
        ax_c.plot(grid_x, grid_y, color=style.ACCENTS[0], linewidth=1.3,
                  zorder=2)
        sc = ax_c.scatter(x, y, c=y, cmap=TEMP_CMAP,
                          norm=Normalize(y.min(), y.max()), s=34,
                          edgecolor="white", linewidth=0.7, zorder=3)
        for slug, row in summary.iterrows():
            dx, dy = CITY_OFFSETS.get(slug, (4, 3))
            ax_c.annotate(row["name"], xy=(row["lat"], row["tmean_annual"]),
                          xytext=(dx, dy), textcoords="offset points",
                          fontsize=6.0, color=muted)
        ax_c.set_xlabel("纬度 (°N)")
        ax_c.set_ylabel("年均气温 (°C)")
        ax_c.set_ylim(y.min() - 0.8, y.max() + 0.5)
        ax_c.tick_params(labelsize=6.0)
        ax_c.grid(color="#e8dfcf", linewidth=0.35)
        ax_c.set_axisbelow(True)
        for side in ("top", "right"):
            ax_c.spines[side].set_visible(False)
        ax_c.text(0.03, 0.06,
                  f"y = {fit.slope:.2f}·lat + {fit.intercept:.1f}\n"
                  f"R² = {fit.rvalue ** 2:.2f}   p = {fit.pvalue:.1e}",
                  transform=ax_c.transAxes, fontsize=6.0, color=muted,
                  va="bottom")
        panel_letter(ax_c, "c")

        # ---- (d) city-by-day temperature heatmap --------------------------
        ax_d = fig.add_axes([0.565, 0.135, 0.385, 0.27])
        ax_d.set_facecolor(style.PAPER)
        im = ax_d.imshow(matrix, aspect="auto", origin="lower",
                         cmap=TEMP_CMAP, vmin=10, vmax=32,
                         extent=[0, len(dates), -0.5, len(lat_order) - 0.5],
                         interpolation="bilinear", rasterized=True)
        day_ticks = [mdates.date2num(datetime) - mdates.date2num(dates[0])
                     for datetime in dates[::61]]
        ax_d.set_xticks(day_ticks,
                        [pd.Timestamp(d).strftime("%m月") for d in dates[::61]])
        ax_d.set_yticks(np.arange(len(lat_order)), lat_order["name"],
                        fontsize=6.2)
        ax_d.set_xlabel("2025 年")
        ax_d.set_ylabel("城市（按纬度从南到北）")
        ax_d.tick_params(axis="x", labelsize=6.0)
        ax_d.tick_params(axis="y", length=0, pad=2)
        # Isotherms are drawn on the same raster coordinates.
        xx = np.arange(matrix.shape[1]) + 0.5
        yy = np.arange(matrix.shape[0])
        ax_d.contour(xx, yy, matrix, levels=[20.0, 25.0],
                     colors=["#fff8ea", "#5a2a1b"],
                     linewidths=0.55, zorder=3)
        cax_d = fig.add_axes([0.60, 0.062, 0.28, 0.008])
        cb_d = fig.colorbar(im, cax=cax_d, orientation="horizontal")
        cb_d.set_label("日平均气温 (°C)", fontsize=6.2, labelpad=2)
        cb_d.set_ticks([10, 15, 20, 25, 30])
        cb_d.ax.tick_params(labelsize=6.0, length=1.5, width=0.4, pad=0.8)
        cb_d.outline.set_linewidth(0.3)
        panel_letter(ax_d, "d")

        fig.text(0.5, 0.972, TITLE, ha="center", va="top", fontsize=9,
                 fontweight="bold", color=style.INK)
        fig.text(0.5, 0.938,
                 "暖色渐变编码 · ERA5 日值（约 9 km 网格）· 热图细线为 20 / 25 °C 等温线",
                 ha="center", va="center", fontsize=7, color=muted)
        fig.text(0.045, 0.022,
                 "数据：Open-Meteo / ERA5（CC BY 4.0）· 10 个城市查询点",
                 ha="left", va="bottom", fontsize=6.2, color=muted)
        fig.text(0.045, 0.004,
                 "回归带为 95% 置信区间；城市点不是随机样本，斜率仅描述这 10 个点",
                 ha="left", va="bottom", fontsize=6.2, color=muted)

        result = save_figure(
            fig, STEM, preset=preset, formats=("png", "pdf"),
            meta={
                "title": TITLE,
                "subject": "South China 2025 climate with warm gradient encoding",
                "keywords": "South China, ERA5, gradient encoding, Hovmöller, "
                            "latitude gradient, warm palette, real data",
                "script": __file__,
                "data": {
                    "synthetic": False,
                    "region": "华南四省区（广东、广西、海南、福建）",
                    "period": "2025-01-01..2025-12-31",
                    "model": "ERA5 reanalysis via Open-Meteo (9 km grid)",
                    "cities": summary.reset_index()[["slug", "name", "lat", "lon",
                                                     "tmean_annual",
                                                     "precip_annual"]].to_dict("records"),
                    "regression": {
                        "slope_c_per_deg_lat": round(float(fit.slope), 3),
                        "intercept_c": round(float(fit.intercept), 3),
                        "r_squared": round(float(fit.rvalue ** 2), 3),
                        "p_value": float(fit.pvalue),
                        "confidence": "95% mean-response band",
                        "note": "10 city query points; descriptive only",
                    },
                    "provenance": data.sources()["datasets"],
                    "palette": "warm cream-sand-rust",
                },
            },
        )

    print(result["qa"]["verdict"], result["files"])


if __name__ == "__main__":
    main()
