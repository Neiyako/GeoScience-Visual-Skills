"""Global climate gradients: GISTEMP anomalies and Mauna Loa CO2.

Panels
    (a) GISTEMP annual anomalies 1950-2025; within-bar gradient, bar colour
        coded by year on a soft single-hue blue ramp.
    (b) GISTEMP monthly anomalies as a year x month Hovmoller field with a
        zero-centred diverging scale in muted blue and sand.
    (c) Mauna Loa monthly CO2; year-coded gradient line (soft teal) over a
        pale vertical gradient fill.
    (d) CO2 annual growth 1960-2025; within-bar light-to-value gradient on a
        soft clay ramp.
Data    : NASA GISS GISTEMP v4 (base 1951-1980); NOAA GML Mauna Loa monthly
          CO2. Local cache from ``scripts/fetch_real_data.py``; no network.
Preset  : nature, 183 x 140 mm.
Outputs : examples/real/output/09_global_gradient_stats.{png,pdf} + sidecars.
Run     : .venv/bin/python examples/real/09_global_gradient_stats.py
"""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(HERE))

import matplotlib
import matplotlib.dates as mdates

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.cm import ScalarMappable
from matplotlib.colors import (LinearSegmentedColormap, Normalize,
                               TwoSlopeNorm)
from matplotlib.ticker import MaxNLocator

import _data as data
from gsvi.advanced import hovmoller
from gsvi.gradients import gradient_bar, gradient_fill_between, gradient_line
from gsvi.presets import load_preset, matplotlib_rc
from gsvi.render import save_figure

PRESET = "nature"
STEM = ROOT / "examples/real/output/09_global_gradient_stats"
TITLE = "全球气候的渐变编码：GISTEMP 与莫纳罗亚 CO₂"

ERA_CMAP = LinearSegmentedColormap.from_list(
    "gsvi_year_blue", ["#dbe9f6", "#9ecae1", "#4292c6", "#08519c"]
)
CO2_LINE_CMAP = LinearSegmentedColormap.from_list(
    "gsvi_co2_teal", ["#d7ece9", "#8ec7bf", "#3f8f86", "#0f5e58"]
)
GROWTH_CMAP = LinearSegmentedColormap.from_list(
    "gsvi_growth_clay", ["#f7e3d8", "#e2ad92", "#bd7352", "#8c3b24"]
)
HOV_CMAP = LinearSegmentedColormap.from_list(
    "gsvi_anom_soft", ["#5b84a8", "#c9d9e4", "#f7f6f4", "#e3cdb9", "#a97a55"]
)
CO2_FILL = LinearSegmentedColormap.from_list(
    "gsvi_co2_fill2", ["#deebf7", "#9ecae1", "#4292c6"]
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
    gistemp = data.load_gistemp()
    monthly_anom = gistemp["anomaly"]
    annual = gistemp.attrs["annual"].loc[1950:2025]

    co2 = data.load_co2()
    monthly_co2 = co2["average"].dropna()
    annual_co2 = monthly_co2.resample("YS").mean()
    annual_co2.index = annual_co2.index.year
    growth = annual_co2.loc[1960:2025].diff().dropna()

    preset = load_preset(PRESET)
    muted = preset.raw["ink"].get("secondary", "#4d4d4d")

    with plt.rc_context(matplotlib_rc(preset)):
        fig, axes = plt.subplots(2, 2, figsize=(183 / 25.4, 140 / 25.4))
        fig.get_layout_engine().set(rect=(0.0, 0.065, 0.985, 0.84))
        ax_a, ax_b, ax_c, ax_d = axes.ravel()

        # ---- (a) annual anomalies, decade-coded within-bar gradient -------
        era_norm = Normalize(1950, 2025)
        for year, value in annual.items():
            base = ERA_CMAP(era_norm(float(year)))
            flat = LinearSegmentedColormap.from_list("era_bar", [base, base])
            gradient_bar(
                ax_a, [float(year)], [float(value)], width=0.80, cmap=flat,
                lighten=0.52, zorder=2,
            )
        ax_a.axhline(0, color="#4d4d4d", linewidth=0.6, zorder=3)
        ax_a.set_xlim(1947, 2028)
        ax_a.set_ylim(-0.55, 1.45)
        ax_a.set_xticks([1950, 1975, 2000, 2025])
        ax_a.set_xlabel("年份")
        ax_a.set_ylabel("年均距平 (°C)")
        ax_a.tick_params(labelsize=6.3)
        ax_a.grid(axis="y", color="#e6e3da", linewidth=0.35)
        ax_a.set_axisbelow(True)
        for side in ("top", "right"):
            ax_a.spines[side].set_visible(False)
        ax_a.text(0.97, 0.95, f"2025 年均 {annual.loc[2025]:+.2f} °C",
                  transform=ax_a.transAxes, ha="right", va="top",
                  fontsize=6.5, color="#08306b")
        add_colorbar(
            fig, ax_a, ScalarMappable(norm=era_norm, cmap=ERA_CMAP),
            [0.035, 0.87, 0.32, 0.05], "柱色：年份",
            [1950, 1975, 2000, 2025],
        )
        panel_letter(ax_a, "a")

        # ---- (b) monthly anomalies as a Hovmoller field --------------------
        table = pd.DataFrame({
            "year": monthly_anom.index.year,
            "month": monthly_anom.index.month,
            "anomaly": monthly_anom.to_numpy(dtype=float),
        })
        pivot = table.pivot_table(index="year", columns="month",
                                  values="anomaly", aggfunc="mean")
        pivot = pivot.reindex(columns=range(1, 13))
        years = pivot.index.to_numpy(dtype=float)
        field = pivot.to_numpy(dtype=float)
        limit = float(np.ceil(np.nanmax(np.abs(field)) * 10.0) / 10.0)
        norm_b = TwoSlopeNorm(vmin=-limit, vcenter=0.0, vmax=limit)
        mesh = hovmoller(
            ax_b, years, np.arange(1, 13, dtype=float), field,
            cmap=HOV_CMAP, norm=norm_b, shading="auto",
            rasterized=True,
        )
        ax_b.set_xlabel("年份")
        ax_b.set_ylabel("月份")
        ax_b.set_yticks([1, 4, 7, 10, 12], ["1", "4", "7", "10", "12"])
        ax_b.tick_params(labelsize=6.3)
        cb_b = fig.colorbar(mesh, ax=ax_b, fraction=0.05, pad=0.02,
                            aspect=16, shrink=0.95)
        cb_b.set_ticks(np.linspace(-limit, limit, 5))
        cb_b.set_label("月距平 (°C)", fontsize=6.4, labelpad=2.0)
        cb_b.ax.tick_params(labelsize=6.3, length=1.8, width=0.4)
        cb_b.ax.yaxis.set_major_locator(MaxNLocator(nbins=5))
        cb_b.outline.set_linewidth(0.3)
        panel_letter(ax_b, "b")

        # ---- (c) CO2 monthly curve, year-coded gradient -------------------
        x_co2 = mdates.date2num(monthly_co2.index.to_pydatetime())
        year_f = monthly_co2.index.year.to_numpy(dtype=float)
        gradient_fill_between(
            ax_c, x_co2, monthly_co2.to_numpy(dtype=float), 310.0,
            cmap=CO2_FILL, alpha=0.55, zorder=1.1,
        )
        ax_c.plot(x_co2, monthly_co2.values, color="#2b2b2b", linewidth=2.3,
                  solid_capstyle="round", zorder=2.9)
        gradient_line(
            ax_c, x_co2, monthly_co2.to_numpy(dtype=float), c=year_f,
            cmap=CO2_LINE_CMAP, norm=Normalize(1958, 2027), linewidth=1.7,
            zorder=3.1,
        )
        ax_c.set_xlim(x_co2[0], x_co2[-1])
        ax_c.set_ylim(310, 440)
        ax_c.set_xlabel("年份")
        ax_c.set_ylabel("CO₂ (ppm)")
        ax_c.tick_params(labelsize=6.3)
        ax_c.xaxis.set_major_locator(mdates.YearLocator(10))
        ax_c.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
        ax_c.grid(axis="y", color="#e6e3da", linewidth=0.35)
        ax_c.set_axisbelow(True)
        for side in ("top", "right"):
            ax_c.spines[side].set_visible(False)
        add_colorbar(
            fig, ax_c, ScalarMappable(norm=Normalize(1958, 2027),
                                      cmap=CO2_LINE_CMAP),
            [0.035, 0.87, 0.32, 0.05], "线色：年份",
            [1960, 1980, 2000, 2020],
        )
        panel_letter(ax_c, "c")

        # ---- (d) CO2 annual growth, value-coded within-bar gradient -------
        growth_norm = Normalize(float(growth.min()), float(growth.max()))
        gradient_bar(
            ax_d, growth.index.to_numpy(dtype=float),
            growth.to_numpy(dtype=float), width=0.80, cmap=GROWTH_CMAP,
            lighten=0.42, zorder=2,
        )
        mean_growth = float(growth.mean())
        ax_d.axhline(mean_growth, color="#08519c", linewidth=0.8,
                     linestyle=(0, (4, 2)), zorder=3)
        ax_d.set_xlim(1957, 2028)
        ax_d.set_ylim(0, float(growth.max()) * 1.35)
        ax_d.set_xticks([1960, 1980, 2000, 2020])
        ax_d.set_xlabel("年份")
        ax_d.set_ylabel("年增长 (ppm)")
        ax_d.tick_params(labelsize=6.3)
        ax_d.grid(axis="y", color="#e6e3da", linewidth=0.35)
        ax_d.set_axisbelow(True)
        for side in ("top", "right"):
            ax_d.spines[side].set_visible(False)
        ax_d.text(0.97, 0.95,
                  f"1960–2025 平均 {mean_growth:.2f} ppm/年",
                  transform=ax_d.transAxes, ha="right", va="top",
                  fontsize=6.5, color="#08519c")
        add_colorbar(
            fig, ax_d, ScalarMappable(norm=growth_norm, cmap=GROWTH_CMAP),
            [0.035, 0.87, 0.30, 0.05], "柱色：年增长 (ppm)",
            [1.0, 2.0, 3.0],
        )
        panel_letter(ax_d, "d")

        fig.suptitle(TITLE, fontsize=preset.raw["font"]["title_size"], y=0.98)
        fig.text(0.5, 0.935,
                 "1880–2026 距平（2026 截至 10 月）· 1958–2026 CO₂ 与年增长",
                 ha="center", va="center", fontsize=7, color=muted)
        fig.text(0.5, 0.012,
                 "数据：NASA GISS GISTEMP v4（1951–1980 基准）；NOAA GML "
                 "莫纳罗亚 CO₂（公有领域）",
                 ha="center", va="bottom", fontsize=6.4, color=muted)

        result = save_figure(
            fig, STEM, preset=preset, formats=("png", "pdf"),
            meta={
                "title": TITLE,
                "subject": "Global GISTEMP and Mauna Loa CO2 gradients",
                "keywords": "GISTEMP, CO2, Hovmoller, gradient bar, gradient "
                            "line, real data",
                "script": __file__,
                "figure_mm_actual": {"width": 183, "height": 140},
                "data": {
                    "synthetic": False,
                    "provenance": {
                        "gistemp": data.sources()["datasets"]["gistemp"],
                        "mauna_loa_co2":
                            data.sources()["datasets"]["mauna_loa_co2"],
                    },
                    "coverage": {
                        "gistemp": [str(monthly_anom.index.min().date()),
                                    str(monthly_anom.index.max().date())],
                        "co2": [str(monthly_co2.index.min().date()),
                                str(monthly_co2.index.max().date())],
                    },
                    "gradient": {
                        "annual_bars": "bar colour = year on a soft blue ramp",
                        "hovmoller": "zero-centred muted blue/sand field",
                        "co2_line": "line colour = year on a soft teal ramp",
                        "growth_bars": "within-bar light-to-value on a soft clay ramp",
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
