"""Forecast fan chart: trend + annual cycle with expanding uncertainty.

Chart
    "Trend forecast with expanding uncertainty" -- a 365-day sensor series,
    a linear trend + 365-day sinusoid fitted to the first 270 days, the fitted
    mean as a solid line, and the 95% forecast fan over the held-out last
    95 days.

Data
    gsvi.data.sensor_series(n=365, n_sensors=1, seed=103), Sensor 1 only.
    Synthetic; no network access.

Model
    y(t) = b0 + b1*t + a*sin(2*pi*t/365) + c*cos(2*pi*t/365), OLS on days
    0-269.  The residual standard deviation s (dof = n - 4) sets the forecast
    half-width to 1.96*s*sqrt(1 + h/30), where h is the lead time in days.
    The sqrt(1 + h/30) term lets the forecast variance grow with horizon --
    at h = 30 d the variance is twice the residual variance -- instead of
    drawing a constant-width band.  Colours encode h, so the fan's gradient
    is data, not decoration.

Preset
    science (89 x 65 mm, serif, 8-10 pt). The residual standard deviation is
    printed in the lower-right corner.

Outputs
    examples/statistical/output/06_uncertainty_forecast.png / .pdf
    plus .qa.json and .meta.json sidecars.

Run
    .venv/bin/python examples/statistical/06_uncertainty_forecast.py
"""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))

import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.cm import ScalarMappable
from matplotlib.colors import Normalize

from gsvi.data import sensor_series
from gsvi.gradients import gradient_polygon
from gsvi.palettes import to_cmap
from gsvi.presets import load_preset, matplotlib_rc
from gsvi.render import save_figure

PRESET = "science"
OUT = ROOT / "examples/statistical/output/06_uncertainty_forecast"
N_FIT = 270
PERIOD = 365.0
INK = "#1a1a1a"


def fit_model(y, n_fit=N_FIT, period=PERIOD):
    """OLS linear trend + annual harmonic; returns design, coefs, residuals, sd."""
    t = np.arange(len(y), dtype=float)
    X = np.column_stack([
        np.ones_like(t),
        t,
        np.sin(2 * np.pi * t / period),
        np.cos(2 * np.pi * t / period),
    ])
    beta, *_ = np.linalg.lstsq(X[:n_fit], y[:n_fit], rcond=None)
    resid = y[:n_fit] - X[:n_fit] @ beta
    sd = float(np.sqrt(resid @ resid / (n_fit - X.shape[1])))
    return X, beta, resid, sd


def main():
    df = sensor_series(n=365, n_sensors=1, seed=103)
    d = df[df["sensor"] == "Sensor 1"].reset_index(drop=True)
    y = d["value"].to_numpy(dtype=float)
    xn = mdates.date2num(d["time"].dt.to_pydatetime())

    X, beta, resid, sd = fit_model(y)
    fit = X @ beta

    # Forecast starts at the last fitted day (h = 0) to anchor the fan.
    h = np.arange(len(y) - N_FIT + 1, dtype=float)          # 0 ... 95 days
    mean = fit[N_FIT - 1:]
    # 1.96*s is the 95% normal half-width; sqrt(1 + h/30) lets the forecast
    # variance grow with lead time (it doubles at h = 30 d), so the fan widens
    # because the model says it must, not as a design effect.
    half = 1.96 * sd * np.sqrt(1.0 + h / 30.0)              # 95% half-width
    lo, hi = mean - half, mean + half

    preset = load_preset(PRESET)
    cmap = to_cmap(preset.raw["palette"]["sequential"]).reversed()
    norm = Normalize(0, 95)

    with plt.rc_context(matplotlib_rc(PRESET)):
        fig, ax = plt.subplots()

        # One clipped polygon with a horizontal gradient: x is lead time, so
        # colour encodes forecast horizon without seams between daily slices.
        vertices = np.concatenate([
            np.column_stack([xn[N_FIT - 1:], hi]),
            np.column_stack([xn[N_FIT - 1:][::-1], lo[::-1]]),
        ])
        gradient_polygon(
            ax, vertices, cmap=cmap, direction="horizontal",
            alpha=0.86, zorder=1,
        )

        ax.plot(xn[:N_FIT], fit[:N_FIT], color=INK, lw=1.0, zorder=3,
                label="Model fit")
        ax.plot(xn[N_FIT - 1:], mean, color=INK, lw=1.0, ls=(0, (4, 2)),
                zorder=3, label="Forecast",
                path_effects=[pe.Stroke(linewidth=2.0, foreground="white"),
                              pe.Normal()])
        ax.scatter(xn, y, s=6, color=INK, edgecolor="white", linewidth=0.3,
                   zorder=4, label="Observed")

        ax.axvline(xn[N_FIT - 1], color="#4d4d4d", lw=0.7, ls=(0, (2, 2)),
                   zorder=2)
        ax.text(xn[N_FIT - 1] + 1.5, 0.96, "Forecast", rotation=90,
                ha="left", va="top", fontsize=7, color="#4d4d4d",
                transform=ax.get_xaxis_transform())

        ax.set_title("Trend forecast with expanding uncertainty")
        ax.set_xlabel("Date")
        ax.set_ylabel("Signal (a.u.)")
        ax.set_ylim(8.2, 19.2)
        ax.set_yticks([10, 12, 14, 16, 18])
        ax.set_xlim(xn[0], xn[-1])
        ax.xaxis.set_major_locator(mdates.MonthLocator(bymonth=[1, 4, 7, 10]))
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%b"))

        cb = fig.colorbar(ScalarMappable(norm=norm, cmap=cmap), ax=ax,
                          label="Forecast horizon (days)", pad=0.02,
                          fraction=0.05, shrink=0.9, aspect=18)
        cb.ax.tick_params(labelsize=7)
        cb.set_ticks([0, 30, 60, 95])
        cb.set_label("Forecast horizon (days)", fontsize=7)

        ax.legend(loc="upper left", fontsize=7, frameon=False,
                  handlelength=1.4, borderpad=0.2, labelspacing=0.3)
        ax.text(0.99, 0.02, f"n = {N_FIT}  ·  residual s = {sd:.2f} a.u.",
                transform=ax.transAxes, ha="right", va="bottom",
                fontsize=6.5, color="#4d4d4d")

        result = save_figure(
            fig, OUT, preset=PRESET, formats=("png", "pdf"),
            meta={
                "title": "Trend forecast with expanding uncertainty",
                "script": __file__,
                "keywords": "forecast fan, uncertainty, sensor series, expanding interval",
                "data": {
                    "generator": "sensor_series",
                    "n": 365,
                    "n_sensors": 1,
                    "sensor": "Sensor 1",
                    "seed": 103,
                    "fit_days": N_FIT,
                    "forecast_days": 95,
                },
            },
        )

    print("files:", result["files"])
    print("verdict:", result["qa"]["verdict"], result["qa"]["counts"])


if __name__ == "__main__":
    main()
