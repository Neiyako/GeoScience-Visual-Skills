"""Mauna Loa atmospheric CO2, NOAA Global Monitoring Laboratory.

Chart   : monthly mean CO2 1958-2026 over a blue vertical gradient fill, the
          seasonally adjusted series, and annual growth rates for the last 20
          complete years as within-bar gradient columns (plasma, colour tied
          to the growth value).
Data    : NOAA GML, Mauna Loa monthly CO2 (co2_mm_mlo.csv), public domain.
          The cache is written by ``scripts/fetch_real_data.py``.
Preset  : statistical (nature), 183 x 130 mm.
Outputs : examples/real/output/04_mauna_loa_co2.{png,pdf} + sidecars.
Run     : .venv/bin/python examples/real/04_mauna_loa_co2.py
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

import _data as data
from gsvi.gradients import gradient_bar, gradient_fill_between
from gsvi.presets import load_preset, matplotlib_rc
from gsvi.render import save_figure

PRESET = "nature"
STEM = ROOT / "examples/real/output/04_mauna_loa_co2"
TITLE = "莫纳罗亚大气 CO₂（1958–2026）"

# Pale vertical wash behind the monthly curve; decorative, tied to the
# CO2 axis rather than to a second variable.
CO2_FILL = LinearSegmentedColormap.from_list(
    "gsvi_co2_fill", ["#deebf7", "#9ecae1", "#4292c6"]
)


def main() -> None:
    frame = data.load_co2()
    monthly = frame["average"].dropna()
    adjusted = frame["deseasonalized"].dropna()
    annual = monthly.resample("YS").mean()
    annual.index = annual.index.year
    annual = annual.loc[1960:2025]
    growth = annual.diff().dropna().loc[2006:2025]

    x_month = mdates.date2num(monthly.index.to_pydatetime())
    growth_norm = Normalize(vmin=float(growth.min()), vmax=float(growth.max()))
    growth_cmap = LinearSegmentedColormap.from_list(
        "gsvi_growth_clay", ["#f7e3d8", "#e2ad92", "#bd7352", "#8c3b24"]
    )

    preset = load_preset(PRESET)
    muted = preset.raw["ink"].get("secondary", "#4d4d4d")

    with plt.rc_context(matplotlib_rc(preset)):
        fig = plt.figure(figsize=(183 / 25.4, 130 / 25.4))
        fig.set_layout_engine("none")

        ax1 = fig.add_axes([0.075, 0.40, 0.90, 0.44])

        gradient_fill_between(
            ax1, x_month, monthly.to_numpy(dtype=float), 310.0,
            cmap=CO2_FILL, alpha=0.60, zorder=1.1,
        )
        ax1.plot(monthly.index, monthly.values, color="#2171b5",
                 linewidth=0.45, zorder=2, label="月度均值")
        ax1.plot(adjusted.index, adjusted.values, color="#08306b",
                 linewidth=1.5, zorder=3, label="去季节调整")
        ax1.set_ylabel("CO₂ (ppm)", fontsize=7)
        ax1.set_xlabel("年份", fontsize=7)
        ax1.set_xlim(pd.Timestamp("1957-01-01"), pd.Timestamp("2028-01-01"))
        ax1.set_ylim(310, 440)
        ax1.tick_params(labelsize=6.5)
        ax1.grid(axis="y", color="#e6e3da", linewidth=0.35)
        ax1.set_axisbelow(True)
        for side in ("top", "right"):
            ax1.spines[side].set_visible(False)
        ax1.legend(loc="upper left", fontsize=6.3, frameon=False,
                   handlelength=2.0, borderpad=0.2, labelspacing=0.35)
        ax1.xaxis.set_major_locator(mdates.YearLocator(10))
        ax1.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))

        ax1.annotate(f"{monthly.index.min():%Y-%m} {monthly.iloc[0]:.1f} ppm",
                     xy=(monthly.index.min(), monthly.iloc[0]),
                     xytext=(14, 12), textcoords="offset points",
                     fontsize=6.5, color="#08306b",
                     arrowprops={"arrowstyle": "-", "lw": 0.5,
                                 "color": "#08306b"})
        ax1.annotate(f"最新 {monthly.index.max():%Y-%m} {monthly.iloc[-1]:.1f} ppm",
                     xy=(monthly.index.max(), monthly.iloc[-1]),
                     xytext=(-112, 12), textcoords="offset points",
                     fontsize=6.5, color="#08306b")

        # ---- annual growth rate, last 20 complete years --------------------
        # Each column gets a light -> value-colour (cividis) gradient; the
        # colour scale is anchored on the growth values themselves.
        ax2 = fig.add_axes([0.075, 0.10, 0.90, 0.20])
        gradient_bar(
            ax2, growth.index.to_numpy(dtype=float),
            growth.to_numpy(dtype=float), width=0.72, cmap=growth_cmap,
            lighten=0.42, zorder=2,
        )
        mean_growth = float(growth.mean())
        ax2.axhline(mean_growth, color="#08519c", linewidth=0.8,
                    linestyle=(0, (4, 2)), zorder=3)
        ax2.set_ylabel("年增长 (ppm)", fontsize=7)
        ax2.set_xlabel("年份", fontsize=7)
        ax2.set_xlim(2005.3, 2025.7)
        ax2.set_ylim(0, float(growth.max()) * 1.35)
        ax2.set_xticks([2006, 2010, 2015, 2020, 2025])
        ax2.tick_params(labelsize=6.5)
        ax2.grid(axis="y", color="#e6e3da", linewidth=0.35)
        ax2.set_axisbelow(True)
        for side in ("top", "right"):
            ax2.spines[side].set_visible(False)

        cax = ax2.inset_axes([0.02, 0.87, 0.30, 0.065])
        cb = fig.colorbar(
            ScalarMappable(norm=growth_norm, cmap=growth_cmap), cax=cax,
            orientation="horizontal",
        )
        cb.set_ticks([2.0, 2.5, 3.0, 3.5])
        cb.set_label("柱色：年增长 (ppm)", fontsize=6.4, labelpad=2.5)
        cb.ax.tick_params(labelsize=6.3, length=1.5, width=0.4, pad=0.8)
        cb.outline.set_linewidth(0.3)

        ax2.text(0.985, 0.955, f"2006–2025 平均 {mean_growth:.2f} ppm/年",
                 transform=ax2.transAxes, ha="right", va="top",
                 fontsize=6.5, color="#08519c")

        fig.suptitle(TITLE, fontsize=preset.raw["font"]["title_size"], y=0.975)
        fig.text(0.5, 0.940,
                 "NOAA GML · 莫纳罗亚站（MLO）· 月均值与去季节序列",
                 ha="center", va="center", fontsize=7, color=muted)
        fig.text(0.5, 0.018,
                 "数据：NOAA Global Monitoring Laboratory, Mauna Loa CO₂ "
                 "（https://gml.noaa.gov/ccgg/trends/）",
                 ha="center", va="bottom", fontsize=6.4, color=muted)

        result = save_figure(
            fig, STEM, preset=preset, formats=("png", "pdf"),
            meta={
                "title": TITLE,
                "subject": "Mauna Loa monthly atmospheric CO2",
                "keywords": "CO2, Mauna Loa, NOAA, Keeling curve, real data, "
                            "gradient",
                "script": __file__,
                "data": {
                    "synthetic": False,
                    "source": "NOAA GML Mauna Loa monthly CO2",
                    "coverage": [str(monthly.index.min().date()),
                                 str(monthly.index.max().date())],
                    "mean_growth_ppm_per_year_2006_2025": round(mean_growth, 3),
                    "provenance": data.sources()["datasets"]["mauna_loa_co2"],
                    "gradient": {
                        "main_curve": "blue vertical wash under monthly means",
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
