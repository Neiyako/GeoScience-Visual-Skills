"""Dose-response scatter with residual colouring.

Chart:      Dose-response scatter, points coloured by their residual from a
            log-linear fit; diverging ``vik`` centred at zero.
Data:       gsvi.data.dose_response(n=90) -- synthetic 6 doses x 15 replicates.
Preset:     nature (89 x 60 mm, Arial/Helvetica 7 pt).
Outputs:    examples/statistical/output/03_gradient_scatter.png
            examples/statistical/output/03_gradient_scatter.pdf
            plus .qa.json and .meta.json sidecars.
Run:        .venv/bin/python examples/statistical/03_gradient_scatter.py
"""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import TwoSlopeNorm
from matplotlib.lines import Line2D

from gsvi.data import dose_response
from gsvi.gradients import gradient_scatter
from gsvi.presets import matplotlib_rc
from gsvi.render import save_figure

OUT = ROOT / "examples/statistical/output"
PRESET = "nature"
STEM = OUT / "03_gradient_scatter"

df = dose_response(n=90)
dose = df["dose"].to_numpy(dtype=float)
response = df["response"].to_numpy(dtype=float)
replicate = df["replicate"].to_numpy(dtype=float)
x = np.log1p(dose)

# Least-squares fit of response ~ a + b*log1p(dose).
slope, intercept = np.polyfit(x, response, 1)
fitted = intercept + slope * x
residual = response - fitted
r2 = 1.0 - float(np.sum(residual**2) / np.sum((response - response.mean()) ** 2))

# Deterministic sub-dose offset from the replicate index; keeps repeated doses
# visible without inventing x positions.
reps = int(np.max(replicate)) + 1
jitter = (replicate - (reps - 1) / 2) * 0.006
x_plot = x + jitter

ticks_dose = [0, 1, 2, 4, 8, 16]
ticks_x = np.log1p(ticks_dose)

limit = float(np.abs(residual).max())
norm = TwoSlopeNorm(vmin=-limit, vcenter=0.0, vmax=limit)

with plt.rc_context(matplotlib_rc(PRESET)):
    fig, ax = plt.subplots()

    grid = np.linspace(0, x.max(), 200)
    # Light zero-residual reference: a halo along the fit, where residual = 0.
    ax.plot(grid, intercept + slope * grid, color="#cfcfcf", lw=2.8,
            solid_capstyle="round", zorder=2)
    sc = gradient_scatter(
        ax, x_plot, response, residual, cmap="vik", norm=norm,
        s=15, alpha=0.92, edgecolors="#555555", linewidths=0.3, zorder=3,
    )
    ax.plot(grid, intercept + slope * grid, color="#1a1a1a", lw=1.0,
            solid_capstyle="round", zorder=4)

    cb = fig.colorbar(sc, ax=ax, fraction=0.05, pad=0.02, aspect=18, shrink=0.9)
    cb.set_label("Residual (a.u.)", fontsize=7)
    cb.set_ticks([-4, -2, 0, 2, 4])
    cb.ax.tick_params(labelsize=6.5)

    ax.set_xticks(ticks_x, labels=[str(d) for d in ticks_dose])
    ax.set_xlabel("Dose (mg/kg, log1p)")
    ax.set_ylabel("Response (a.u.)")
    ax.set_title("Dose-response with residuals")
    ax.set_xlim(-0.14, float(x.max()) + 0.16)

    ax.text(0.035, 0.965, f"R² = {r2:.2f}\nn = {len(response)}",
            transform=ax.transAxes, ha="left", va="top", fontsize=7,
            color="#1a1a1a", linespacing=1.35, zorder=5)

    ax.legend(
        handles=[
            Line2D([0, 1], [0, 0], color="#1a1a1a", lw=1.0, label="Fit (log1p dose)"),
            Line2D([0, 1], [0, 0], color="#cfcfcf", lw=2.8, label="Zero-residual locus"),
        ],
        loc="lower right", frameon=False, fontsize=6.5,
        handlelength=1.8, borderaxespad=0.2,
    )

    result = save_figure(
        fig, STEM, preset=PRESET, formats=("png", "pdf"),
        meta={
            "title": "Dose-response with residuals",
            "subject": "Synthetic dose-response; residual-coded scatter",
            "script": __file__,
            "data": {"generator": "dose_response", "n": 90, "seed": 113,
                     "synthetic": True, "fit": "response ~ a + b*log1p(dose)"},
            "keywords": "dose-response, residual, diverging, vik, scatter",
        },
    )

print(f"files: {result['files']}")
print(f"verdict: {result['qa']['verdict']}")
for c in result["qa"]["checks"]:
    if c["status"] in ("fail", "warn"):
        print(f"  {c['status']}: {c['id']} - {c['message']}")
