"""Global surface temperature anomalies, NASA GISTEMP v4.

Chart   : monthly land-ocean anomalies 1880-2026 with the 12-month centred
          running mean drawn as a year-coded gradient line (dark -> warm),
          sign-coded gradient fills (blue negative / red positive), annual
          means for the last 20 complete years as within-bar gradient columns,
          and the 2025 annual annotation.
Data    : NASA GISS GISTEMP v4, GLB.Ts+dSST.csv, anomalies relative to the
          1951-1980 base period (public data, attribution requested). The
          cache is written by ``scripts/fetch_real_data.py``.
Preset  : statistical (nature), 183 x 130 mm.
Outputs : examples/real/output/03_gistemp_anomaly.{png,pdf} + sidecars.
Run     : .venv/bin/python examples/real/03_gistemp_anomaly.py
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
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

import _data as data
from gsvi.gradients import gradient_bar, gradient_fill_between, gradient_line
from gsvi.presets import load_preset, matplotlib_rc
from gsvi.render import save_figure

PRESET = "nature"
STEM = ROOT / "examples/real/output/03_gistemp_anomaly"
TITLE = "全球地表温度距平（1880–2026）"

# Soft single-hue ramps: pale past -> deep present, no hue jumps.
TIME_CMAP = LinearSegmentedColormap.from_list(
    "gsvi_time_blue", ["#c6dbef", "#9ecae1", "#4292c6", "#08519c"]
)
POS_CMAP = LinearSegmentedColormap.from_list("gsvi_pos", ["#fddbc7", "#b2182b"])
NEG_CMAP = LinearSegmentedColormap.from_list("gsvi_neg", ["#2166ac", "#d1e5f0"])
ANNUAL_CMAP = LinearSegmentedColormap.from_list(
    "gsvi_annual", ["#f7e3d8", "#e2ad92", "#bd7352", "#8c3b24"]
)


def main() -> None:
    frame = data.load_gistemp()
    monthly = frame["anomaly"]
    rolling = monthly.rolling(12, center=True, min_periods=6).mean()
    annual = frame.attrs["annual"]
    complete = annual.loc[:2025]
    recent_years = list(range(2006, 2026))
    recent = annual.loc[recent_years]

    years = complete.index.to_numpy(dtype=float)
    slope, intercept = np.polyfit(years, complete.to_numpy(dtype=float), 1)
    trend = slope * years + intercept

    x_month = mdates.date2num(monthly.index.to_pydatetime())
    x_roll = mdates.date2num(rolling.index.to_pydatetime())
    roll_year = rolling.index.year.to_numpy(dtype=float)
    time_norm = Normalize(vmin=1880, vmax=2026)

    preset = load_preset(PRESET)
    muted = preset.raw["ink"].get("secondary", "#4d4d4d")

    with plt.rc_context(matplotlib_rc(preset)):
        fig = plt.figure(figsize=(183 / 25.4, 130 / 25.4))
        fig.set_layout_engine("none")

        ax1 = fig.add_axes([0.075, 0.40, 0.90, 0.44])

        # Faint monthly series under a sign-coded gradient area: negative
        # anomalies fade from light blue near zero to deep blue at the trough,
        # positive ones from light red to deep red. The fill encodes anomaly
        # sign; the running mean still carries the trend.
        ax1.plot(monthly.index, monthly.values, color="#b3b3b3",
                 linewidth=0.42, zorder=2.5, label="月距平")
        gradient_fill_between(
            ax1, x_month, np.maximum(monthly.to_numpy(dtype=float), 0.0), 0.0,
            cmap=POS_CMAP, alpha=0.55, zorder=1.25,
        )
        gradient_fill_between(
            ax1, x_month, 0.0, np.minimum(monthly.to_numpy(dtype=float), 0.0),
            cmap=NEG_CMAP, alpha=0.50, zorder=1.20,
        )

        ax1.axhline(0, color="#4d4d4d", linewidth=0.6, zorder=1.6)

        # Dark underlay keeps the line continuous where the warm end of the
        # ramp approaches the pale background; colour still encodes the year.
        ax1.plot(x_roll, rolling.values, color="#3a3a3a", linewidth=2.7,
                 solid_capstyle="round", zorder=3.0)
        gradient_line(
            ax1, x_roll, rolling.values, c=roll_year, cmap=TIME_CMAP,
            norm=time_norm, linewidth=1.9, zorder=3.2,
        )

        complete_dt = pd.to_datetime(complete.index.astype(str))
        ax1.plot(complete_dt, complete.values, color="#1a1a1a",
                 linewidth=0.0, marker="o", markersize=2.4, alpha=0.55,
                 zorder=2.2, label="年均值")
        ax1.plot(complete_dt, trend, color="#2166ac", linewidth=1.0,
                 linestyle=(0, (4, 2)), zorder=3.4,
                 label=f"线性趋势 {slope * 10:+.2f} °C/10 年")

        ax1.set_ylabel("相对 1951–1980 的距平 (°C)", fontsize=7)
        ax1.set_xlabel("年份", fontsize=7)
        ax1.set_xlim(pd.Timestamp("1878-01-01"), pd.Timestamp("2029-01-01"))
        ax1.set_ylim(-0.75, 1.65)
        ax1.tick_params(labelsize=6.5)
        ax1.grid(axis="y", color="#e6e3da", linewidth=0.35)
        ax1.set_axisbelow(True)
        for side in ("top", "right"):
            ax1.spines[side].set_visible(False)

        handles = [
            Line2D([0], [0], color="#b3b3b3", lw=1.0, label="月距平"),
            Line2D([0], [0], color="#4292c6", lw=1.9,
                   label="12 个月滑动平均（色=年份）"),
            Line2D([0], [0], marker="o", color="none",
                   markerfacecolor="#1a1a1a", markersize=2.4, alpha=0.7,
                   label="年均值"),
            Line2D([0], [0], color="#2166ac", lw=1.0, ls=(0, (4, 2)),
                   label=f"线性趋势 {slope * 10:+.2f} °C/10 年"),
            Patch(facecolor="#e2a377", edgecolor="none", alpha=0.8,
                  label="正距平填充"),
            Patch(facecolor="#92c5de", edgecolor="none", alpha=0.8,
                  label="负距平填充"),
        ]
        ax1.legend(handles=handles, loc="upper left", fontsize=6.3,
                   frameon=False, handlelength=2.0, borderpad=0.2,
                   labelspacing=0.32)

        # Horizontal colour key for the time-coded running mean, placed in the
        # empty lower-right part of the panel.
        cax1 = ax1.inset_axes([0.62, 0.115, 0.30, 0.030])
        cb1 = fig.colorbar(
            ScalarMappable(norm=time_norm, cmap=TIME_CMAP), cax=cax1,
            orientation="horizontal",
        )
        cb1.set_ticks([1900, 1950, 2000, 2025])
        cb1.set_label("滑动平均线色：年份", fontsize=6.4, labelpad=3.0)
        cb1.ax.tick_params(labelsize=6.3, length=1.6, width=0.4, pad=0.8)
        cb1.outline.set_linewidth(0.3)

        latest_year = int(recent.index.max())
        ax1.annotate(f"{latest_year} 年均 {recent.loc[latest_year]:+.2f} °C",
                     xy=(pd.Timestamp(f"{latest_year}-07-01"),
                         recent.loc[latest_year]),
                     xytext=(-96, -16), textcoords="offset points",
                     fontsize=6.5, color="#08519c",
                     arrowprops={"arrowstyle": "-", "lw": 0.5,
                                 "color": "#08519c"})

        # ---- annual bars, last 20 complete years ---------------------------
        # Within-bar gradient: each column runs light -> its value colour on a
        # warm sequential ramp (no near-white midpoint to vanish on paper).
        ax2 = fig.add_axes([0.075, 0.10, 0.90, 0.20])
        gradient_bar(
            ax2, recent.index.to_numpy(dtype=float),
            recent.to_numpy(dtype=float), width=0.72, cmap=ANNUAL_CMAP,
            lighten=0.40, zorder=2,
        )
        ax2.axhline(0, color="#4d4d4d", linewidth=0.6, zorder=3)
        ax2.set_ylabel("年均距平 (°C)", fontsize=7)
        ax2.set_xlabel("年份", fontsize=7)
        ax2.set_xlim(2005.3, 2025.7)
        ax2.set_ylim(0.0, float(recent.max()) * 1.16)
        ax2.set_xticks([2006, 2010, 2015, 2020, 2025])
        ax2.tick_params(labelsize=6.5)
        ax2.grid(axis="y", color="#e6e3da", linewidth=0.35)
        ax2.set_axisbelow(True)
        for side in ("top", "right"):
            ax2.spines[side].set_visible(False)
        ax2.set_title("最近 20 个完整年", fontsize=6.5, loc="left", pad=2,
                      color=muted)

        fig.suptitle(TITLE, fontsize=preset.raw["font"]["title_size"], y=0.975)
        fig.text(0.5, 0.940,
                 "NASA GISTEMP v4 · 海陆平均 · 基准期 1951–1980 · 2026 年截至 10 月",
                 ha="center", va="center", fontsize=7, color=muted)
        fig.text(0.5, 0.018,
                 "数据：NASA GISS GISTEMP v4（https://data.giss.nasa.gov/gistemp/）",
                 ha="center", va="bottom", fontsize=6.4, color=muted)

        result = save_figure(
            fig, STEM, preset=preset, formats=("png", "pdf"),
            meta={
                "title": TITLE,
                "subject": "Global land-ocean temperature anomalies, GISTEMP v4",
                "keywords": "GISTEMP, global temperature, anomaly, climate, "
                            "real data, gradient",
                "script": __file__,
                "data": {
                    "synthetic": False,
                    "source": "NASA GISS GISTEMP v4 GLB.Ts+dSST",
                    "base_period": "1951-1980",
                    "coverage": [str(monthly.index.min().date()),
                                 str(monthly.index.max().date())],
                    "complete_annual_last": latest_year,
                    "linear_trend_c_per_decade": round(float(slope * 10), 3),
                    "provenance": data.sources()["datasets"]["gistemp"],
                    "gradient": {
                        "running_mean": "line colour = year, dark-to-warm ramp",
                        "monthly_fill": "sign-coded blue (negative) / red (positive)",
                        "annual_bars": "within-bar light-to-value on RdBu_r",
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
