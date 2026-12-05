"""East China 2024 climate in four gradient-coded panels.

Panels
    (a) Annual precipitation at the eight city query points; within-bar
        gradient on a blue ramp, colour and height both scaled by total (mm).
    (b) Monthly mean temperature curves; every segment is coloured by month
        (cool-to-warm seasonal ramp), four cities highlighted and labelled.
    (c) Latitude vs annual mean temperature; point colour = annual mean,
        with a least-squares fit and its 95% confidence band.
    (d) Shanghai daily mean temperature with the 31-day centred rolling mean;
        the rolling line is coloured by day of year on the same seasonal ramp.
Data    : Open-Meteo Historical Weather API, model=ERA5, daily 2024 values at
          eight city coordinates (Copernicus/ERA5, CC BY 4.0).
Preset  : nature, 183 x 140 mm.
Outputs : examples/real/output/08_east_china_gradient_stats.{png,pdf} + sidecars.
Run     : .venv/bin/python examples/real/08_east_china_gradient_stats.py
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
from matplotlib.cm import ScalarMappable
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from scipy.stats import t as t_dist

import _data as data
from gsvi.gradients import gradient_bar, gradient_line, gradient_scatter
from gsvi.presets import load_preset, matplotlib_rc
from gsvi.render import save_figure

PRESET = "nature"
STEM = ROOT / "examples/real/output/08_east_china_gradient_stats"
TITLE = "华东城市气候的渐变编码（2024）"
MONTHS = ["J", "F", "M", "A", "M", "J", "J", "A", "S", "O", "N", "D"]
HIGHLIGHT = {
    "shanghai": ("上海", 4, -6),
    "hangzhou": ("杭州", 4, 6),
    "fuzhou": ("福州", 4, 0),
    "jinan": ("济南", 4, 0),
}
MUTED = "#b8b8b8"

# Blue sequential ramp for precipitation; darker = wetter.
PRECIP_CMAP = LinearSegmentedColormap.from_list(
    "gsvi_precip", ["#deebf7", "#6baed6", "#08519c"]
)
# Single-hue seasonal ramp shared by panels (b) and (d): pale winter, deep
# summer, pale winter again. Only lightness changes — no hue jumps.
SEASON_CMAP = LinearSegmentedColormap.from_list(
    "gsvi_season",
    [
        (0.00, "#c6dbef"),
        (0.25, "#9ecae1"),
        (0.50, "#2171b5"),
        (0.72, "#9ecae1"),
        (0.88, "#c6dbef"),
        (1.00, "#c6dbef"),
    ],
)
# Single-hue teal ramp for the latitude-temperature scatter.
TEMP_CMAP = LinearSegmentedColormap.from_list(
    "gsvi_temp_teal", ["#d7ece9", "#8ec7bf", "#3f8f86", "#0f5e58"]
)


def panel_letter(ax, letter: str) -> None:
    ax.text(-0.10, 1.03, letter, transform=ax.transAxes, fontsize=11,
            fontweight="bold", ha="left", va="bottom")


def add_colorbar(fig, ax, mappable, rect, label, ticks, ticklabels=None):
    cax = ax.inset_axes(rect)
    cb = fig.colorbar(mappable, cax=cax, orientation="horizontal")
    cb.set_ticks(ticks)
    if ticklabels is not None:
        cb.set_ticklabels(ticklabels)
    cb.set_label(label, fontsize=6.4, labelpad=2.0)
    cb.ax.tick_params(labelsize=6.3, length=1.5, width=0.4, pad=0.8)
    cb.outline.set_linewidth(0.3)
    return cb


def main() -> None:
    summary = data.city_summary()
    shanghai = data.load_city("shanghai")

    preset = load_preset(PRESET)
    muted = preset.raw["ink"].get("secondary", "#4d4d4d")

    with plt.rc_context(matplotlib_rc(preset)):
        fig, axes = plt.subplots(2, 2, figsize=(183 / 25.4, 140 / 25.4))
        fig.get_layout_engine().set(rect=(0.0, 0.065, 0.985, 0.84))
        ax_a, ax_b, ax_c, ax_d = axes.ravel()

        # ---- (a) annual precipitation, within-bar gradient -----------------
        order = summary.sort_values("precip_annual")
        xpos = np.arange(len(order), dtype=float)
        precip = order["precip_annual"].to_numpy(dtype=float)
        gradient_bar(
            ax_a, xpos, precip, width=0.66, cmap=PRECIP_CMAP,
            lighten=0.52, zorder=2,
        )
        for xi, value in zip(xpos, precip):
            ax_a.text(xi, value + float(precip.max()) * 0.015, f"{value:.0f}",
                      ha="center", va="bottom", fontsize=6.3, color="#1a1a1a")
        ax_a.set_xticks(xpos, order["name"])
        ax_a.set_xlim(-0.6, len(order) - 0.4)
        ax_a.set_ylim(0.0, float(precip.max()) * 1.20)
        ax_a.set_xlabel("城市")
        ax_a.set_ylabel("2024 年降水总量 (mm)")
        ax_a.tick_params(axis="x", length=0, pad=2)
        ax_a.tick_params(axis="y", labelsize=6.3)
        ax_a.grid(axis="y", color="#e6e3da", linewidth=0.35)
        ax_a.set_axisbelow(True)
        for side in ("top", "right"):
            ax_a.spines[side].set_visible(False)
        add_colorbar(
            fig, ax_a, ScalarMappable(
                norm=Normalize(float(precip.min()), float(precip.max())),
                cmap=PRECIP_CMAP),
            [0.035, 0.86, 0.33, 0.05], "柱色：降水 (mm)",
            [750, 1250, 1750],
        )
        panel_letter(ax_a, "a")

        # ---- (b) monthly temperature curves, month-coded segments ----------
        xs = np.arange(1, 13, dtype=float)
        month_norm = Normalize(1, 12)
        for slug, row in summary.iterrows():
            highlighted = slug in HIGHLIGHT
            gradient_line(
                ax_b, xs, np.asarray(row["monthly_tmean"], dtype=float),
                c=xs, cmap=SEASON_CMAP, norm=month_norm,
                linewidth=1.8 if highlighted else 0.75,
                alpha=1.0 if highlighted else 0.45,
                zorder=5 if highlighted else 2,
            )
            if highlighted:
                name, dx, dy = HIGHLIGHT[slug]
                ax_b.annotate(
                    name, xy=(12, row["monthly_tmean"][-1]),
                    xytext=(dx, dy), textcoords="offset points",
                    fontsize=6.4, color="#1a1a1a", va="center",
                )
        ax_b.set_xticks(xs, MONTHS, fontsize=6.3)
        ax_b.set_xlim(0.6, 13.4)
        ax_b.set_ylim(-2.5, 35.5)
        ax_b.set_xlabel("月份（2024）")
        ax_b.set_ylabel("月均气温 (°C)")
        ax_b.tick_params(axis="y", labelsize=6.3)
        ax_b.grid(axis="y", color="#e6e3da", linewidth=0.35)
        ax_b.set_axisbelow(True)
        for side in ("top", "right"):
            ax_b.spines[side].set_visible(False)
        ax_b.text(0.985, 0.985, "线色=月份；粗线为标注城市",
                  transform=ax_b.transAxes, ha="right", va="top",
                  fontsize=6.3, color=muted)
        add_colorbar(
            fig, ax_b, ScalarMappable(norm=month_norm, cmap=SEASON_CMAP),
            [0.035, 0.87, 0.28, 0.05], "月份",
            [1, 4, 7, 10, 12], ["1", "4", "7", "10", "12"],
        )
        panel_letter(ax_b, "b")

        # ---- (c) latitude vs annual mean temperature ----------------------
        lat = summary["lat"].to_numpy(dtype=float)
        tmean = summary["tmean_annual"].to_numpy(dtype=float)
        slope, intercept = np.polyfit(lat, tmean, 1)
        grid = np.linspace(lat.min() - 0.4, lat.max() + 0.4, 160)
        fitted = intercept + slope * grid
        residual = tmean - (intercept + slope * lat)
        n = lat.size
        s_err = float(np.sqrt(np.sum(residual ** 2) / (n - 2)))
        sxx = float(np.sum((lat - lat.mean()) ** 2))
        half = t_dist.ppf(0.975, n - 2) * s_err * np.sqrt(
            1.0 / n + (grid - lat.mean()) ** 2 / sxx
        )
        r2 = 1.0 - float(np.sum(residual ** 2)
                         / np.sum((tmean - tmean.mean()) ** 2))

        ax_c.fill_between(grid, fitted - half, fitted + half,
                          color="#bdbdbd", alpha=0.30, linewidth=0.0,
                          zorder=1.5)
        gradient_scatter(
            ax_c, lat, tmean, tmean, cmap=TEMP_CMAP, s=30,
            edgecolors="white", linewidths=0.5, zorder=4,
        )
        ax_c.plot(grid, fitted, color="#1a1a1a", linewidth=1.0, zorder=3,
                  label="线性拟合")
        ax_c.set_xlim(lat.min() - 0.6, lat.max() + 0.6)
        ax_c.set_xlabel("纬度 (°N)")
        ax_c.set_ylabel("年均气温 (°C)")
        ax_c.tick_params(labelsize=6.3)
        ax_c.grid(axis="y", color="#e6e3da", linewidth=0.35)
        ax_c.set_axisbelow(True)
        for side in ("top", "right"):
            ax_c.spines[side].set_visible(False)
        ax_c.text(0.03, 0.24,
                  f"R² = {r2:.2f}\nn = {n}\n斜率 {slope:.2f} °C/°N",
                  transform=ax_c.transAxes, ha="left", va="bottom",
                  fontsize=6.3, color="#1a1a1a", linespacing=1.3)
        ax_c.legend(
            handles=[
                Line2D([0], [0], color="#1a1a1a", lw=1.0, label="线性拟合"),
                Patch(facecolor="#bdbdbd", edgecolor="none", alpha=0.5,
                      label="95% 置信带"),
            ],
            loc="lower left", fontsize=6.3, frameon=False,
            handlelength=1.6, borderaxespad=0.2,
        )
        add_colorbar(
            fig, ax_c, ScalarMappable(
                norm=Normalize(float(tmean.min()), float(tmean.max())),
                cmap=TEMP_CMAP),
            [0.64, 0.87, 0.32, 0.05], "点色：年均气温 (°C)",
            [16, 18, 20, 22],
        )
        panel_letter(ax_c, "c")

        # ---- (d) Shanghai daily series, season-coded rolling mean ----------
        daily = shanghai["tmean"]
        rolling = daily.rolling(31, center=True, min_periods=10).mean()
        x_day = mdates.date2num(daily.index.to_pydatetime())
        doy = daily.index.dayofyear.to_numpy(dtype=float)

        ax_d.plot(x_day, daily.values, color="#b8b8b8", linewidth=0.55,
                  alpha=0.85, zorder=2)
        gradient_line(
            ax_d, x_day, rolling.to_numpy(dtype=float), c=doy,
            cmap=SEASON_CMAP, norm=Normalize(1, 366),
            linewidth=2.0, zorder=3,
        )
        ax_d.set_xlim(x_day[0], x_day[-1])
        ax_d.set_ylim(float(rolling.min()) - 2.0,
                      float(rolling.max()) + 6.5)
        ax_d.set_xlabel("月份（2024）")
        ax_d.set_ylabel("日均气温 (°C)")
        ax_d.tick_params(labelsize=6.3)
        ax_d.xaxis.set_major_locator(mdates.MonthLocator(bymonth=[1, 3, 5, 7,
                                                                  9, 11]))
        ax_d.xaxis.set_major_formatter(mdates.DateFormatter("%m"))
        ax_d.grid(axis="y", color="#e6e3da", linewidth=0.35)
        ax_d.set_axisbelow(True)
        for side in ("top", "right"):
            ax_d.spines[side].set_visible(False)
        ax_d.legend(
            handles=[
                Line2D([0], [0], color="#b8b8b8", lw=1.0, label="日值"),
                Line2D([0], [0], color="#2171b5", lw=2.0,
                       label="31 日滑动平均（色=季节）"),
            ],
            loc="upper right", fontsize=6.3, frameon=False,
            handlelength=1.8, borderaxespad=0.2, labelspacing=0.3,
        )
        add_colorbar(
            fig, ax_d, ScalarMappable(
                norm=Normalize(1, 366), cmap=SEASON_CMAP),
            [0.035, 0.87, 0.33, 0.05], "月份",
            [1, 91, 182, 274, 336], ["1", "4", "7", "10", "12"],
        )
        panel_letter(ax_d, "d")

        fig.suptitle(TITLE, fontsize=preset.raw["font"]["title_size"], y=0.975)
        fig.text(0.5, 0.945,
                 "ERA5 再分析（9 km 网格）城市查询点 · 2024 年 366 天",
                 ha="center", va="center", fontsize=7, color=muted)
        fig.text(0.5, 0.012,
                 "数据：ERA5 / Open-Meteo（CC BY 4.0）· 城市查询点再分析值，"
                 "非气象站观测",
                 ha="center", va="bottom", fontsize=6.4, color=muted)

        result = save_figure(
            fig, STEM, preset=preset, formats=("png", "pdf"),
            meta={
                "title": TITLE,
                "subject": "East China 2024 climate with gradient encodings",
                "keywords": "East China, ERA5, precipitation, seasonal cycle, "
                            "gradient bar, gradient line, latitude, real data",
                "script": __file__,
                "figure_mm_actual": {"width": 183, "height": 140},
                "data": {
                    "synthetic": False,
                    "period": "2024-01-01..2024-12-31",
                    "model": "ERA5 reanalysis via Open-Meteo (9 km grid)",
                    "cities": summary.reset_index()[
                        ["slug", "name", "lat", "tmean_annual",
                         "precip_annual"]].to_dict("records"),
                    "provenance": data.sources()["datasets"]["city_climate"],
                    "gradient": {
                        "precip_bars": "within-bar light-to-value on a blue ramp",
                        "monthly_curves": "segment colour = month (seasonal ramp)",
                        "latitude_scatter": "point colour = annual mean temperature",
                        "daily_rolling": "line colour = day of year (seasonal ramp)",
                    },
                },
            },
        )

    print(result["qa"]["verdict"], result["files"])
    for check in result["qa"]["checks"]:
        if check["status"] in ("warn", "fail", "not_run"):
            print(check["status"].upper(), check["id"], "-", check["message"])


if __name__ == "__main__":
    main()
