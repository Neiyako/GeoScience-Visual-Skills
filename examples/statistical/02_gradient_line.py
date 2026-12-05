"""Sensor series with a rolling-baseline anomaly encoded along the line.

Chart:  daily signal of Sensor 1, its 95% interval as a pale band, a 31-day
        centred rolling median as the seasonal baseline, and a diverging vik
        gradient on the line whose colour is the anomaly (value - baseline).
Data:   gsvi.data.sensor_series(n=365, n_sensors=1, seed=103) -- synthetic.
Preset: gradient (140 x 85 mm).
Output: examples/statistical/output/02_gradient_line.{png,pdf} plus
        .qa.json / .meta.json sidecars.
Run:    .venv/bin/python examples/statistical/02_gradient_line.py
"""
from __future__ import annotations

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))

import matplotlib

matplotlib.use("Agg")

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
from scipy.ndimage import gaussian_filter1d
from matplotlib.cm import ScalarMappable
from matplotlib.colors import Normalize
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from matplotlib.ticker import MaxNLocator

from gsvi.data import sensor_series
from gsvi.gradients import gradient_line
from gsvi.palettes import to_cmap
from gsvi.presets import load_preset, matplotlib_rc
from gsvi.render import save_figure

OUT = ROOT / "examples/statistical/output"
TITLE = "Sensor series with 95% interval and rolling anomaly"
PRESET = "gradient"


def main() -> int:
    preset = load_preset(PRESET)
    df = sensor_series(n=365, n_sensors=1, seed=103)
    df = df.loc[df["sensor"] == "Sensor 1"].reset_index(drop=True)

    dates = df["time"]
    value = df["value"].to_numpy(dtype=float)
    ci_low = df["ci_low"].to_numpy(dtype=float)
    ci_high = df["ci_high"].to_numpy(dtype=float)

    # 31-day centred rolling median: local seasonal baseline, full length at edges.
    baseline = (
        df["value"].rolling(31, center=True, min_periods=1).median().to_numpy()
    )
    # Smooth only for display; raw daily values remain visible as faint points.
    smooth = df["value"].rolling(7, center=True, min_periods=2).mean().to_numpy()
    # A 7-day mean still leaves daily zig-zag in the interval; a wider
    # Gaussian gives a readable envelope while keeping the daily points.
    smooth_low = gaussian_filter1d(ci_low, sigma=6.0, mode="nearest")
    smooth_high = gaussian_filter1d(ci_high, sigma=6.0, mode="nearest")
    anomaly = smooth - baseline

    x = mdates.date2num(dates.dt.to_pydatetime())
    cmap = to_cmap("vik")
    vmax = float(np.ceil(np.nanmax(np.abs(anomaly)) * 2) / 2)
    norm = Normalize(vmin=-vmax, vmax=vmax)  # symmetric: vik midpoint == 0 anomaly
    secondary = preset.get("ink.secondary", "#555555")

    with plt.rc_context(matplotlib_rc(preset)):
        fig, ax = plt.subplots()

        ax.fill_between(
            x, smooth_low, smooth_high,
            color="#cfe1ec", alpha=0.9, linewidth=0.0, zorder=0.5,
        )
        ax.scatter(x, value, s=5, color="#7a7a7a", alpha=0.32,
                   edgecolors="none", zorder=2)
        # Anomaly zero is the rolling baseline, not signal = 0 (outside the
        # 10-18 a.u. range), so the baseline is the visible zero reference.
        ax.plot(
            x, baseline, color=secondary, linewidth=0.8, alpha=0.95,
            linestyle=(0, (4, 1.6)), label="31-day median baseline", zorder=3.5,
        )
        # Neutral underlay keeps the line continuous where the diverging
        # midpoint is near-white; colour still carries the anomaly.
        ax.plot(x, smooth, color="#4d4d4d", linewidth=2.2, zorder=3.2,
                solid_capstyle="round")
        gradient_line(
            ax, x, smooth, c=anomaly, cmap=cmap, norm=norm,
            linewidth=1.8, zorder=3.5, alpha=0.95,
        )

        locator = mdates.MonthLocator(bymonth=(1, 4, 7, 10))
        ax.xaxis.set_major_locator(locator)
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
        ax.set_xlim(x[0] - 3, x[-1] + 3)
        lo, hi = float(np.nanmin(ci_low)), float(np.nanmax(ci_high))
        pad = 0.08 * (hi - lo)
        ax.set_ylim(lo - pad, hi + pad)
        # Fixed 2-unit ticks keep every label inside the view (no stray tick
        # labels below the axis that can overlap the first date label).
        ax.set_yticks(np.arange(10, 19, 2))

        ax.set_xlabel("Date")
        ax.set_ylabel("Signal (a.u.)")
        ax.set_title(TITLE)
        handles = [
            Line2D([0], [0], color="#7a7a7a", lw=2.0, label="7-day signal (colour = anomaly)"),
            Patch(facecolor="#cfe1ec", edgecolor="none", label="95% interval"),
            Line2D([0], [0], color=secondary, lw=0.8, ls=(0, (4, 1.6)),
                   label="31-day median baseline"),
            Line2D([0], [0], marker="o", color="none", markerfacecolor="#7a7a7a",
                   markersize=2.5, alpha=0.5, label="Daily observations"),
        ]
        ax.legend(handles=handles, loc="upper left", frameon=False, fontsize=6.5)

        sm = ScalarMappable(norm=norm, cmap=cmap)
        sm.set_array(anomaly)
        cbar = fig.colorbar(sm, ax=ax, pad=0.02, fraction=0.055, aspect=18)
        cbar.set_label("Anomaly (a.u.)")
        cbar.ax.yaxis.set_major_locator(MaxNLocator(nbins=5))
        cbar.ax.tick_params(width=0.5, length=2.5)
        cbar.outline.set_linewidth(0.4)

        result = save_figure(
            fig, OUT / "02_gradient_line", preset=preset,
            formats=("png", "pdf"),
            meta={
                "title": TITLE,
                "script": str(Path(__file__).resolve()),
                "keywords": "sensor series, rolling median, anomaly, "
                            "diverging colormap, uncertainty band",
                "subject": "Sensor 1 synthetic series; 31-day centred rolling "
                           "median baseline; line colour = anomaly",
                "data": {
                    "generator": "sensor_series",
                    "seed": 103,
                    "n": 365,
                    "n_sensors": 1,
                    "sensor": "Sensor 1",
                    "synthetic": True,
                },
            },
        )
        plt.close(fig)

    qa = result["qa"]
    print(f"wrote: {result['files']}")
    print(f"qa verdict: {qa['verdict']} {qa['counts']}")
    for c in qa["checks"]:
        if c["status"] in ("fail", "warn", "not_run"):
            print(f"  {c['status']}: {c['id']} -- {c['message']}")
    return 0 if qa["verdict"] in ("PASS", "CONDITIONAL_PASS") else 1


if __name__ == "__main__":
    raise SystemExit(main())
