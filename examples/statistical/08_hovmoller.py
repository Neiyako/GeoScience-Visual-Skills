"""Hovmoller diagram of a propagating signal.

Chart   : space-time Hovmoller diagram (time on x, distance on y) of a
          synthetic wave packet; diverging vik colour centred at zero with
          thin +/-0.5 contours (confined to the wave packet) and a stronger
          zero contour. A short arrow in the quiet outer band marks the
          phase-propagation direction.
Data    : gsvi.data.time_space_field(n_time=240, n_space=120, seed=19).
Preset  : agu (190 x 120 mm), diverging palette vik.
Outputs : examples/statistical/output/08_hovmoller.{png,pdf}
          plus .qa.json and .meta.json sidecars.
Run     : .venv/bin/python examples/statistical/08_hovmoller.py
"""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))

import matplotlib

matplotlib.use("Agg")
import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import TwoSlopeNorm
from scipy.ndimage import gaussian_filter

from gsvi.advanced import hovmoller
from gsvi.data import time_space_field
from gsvi.palettes import to_cmap
from gsvi.presets import matplotlib_rc
from gsvi.render import save_figure

OUT = ROOT / "examples/statistical/output"
N_TIME, N_SPACE, SEED = 240, 120, 19


def main() -> None:
    time, space, values, data_meta = time_space_field(
        n_time=N_TIME, n_space=N_SPACE, seed=SEED
    )

    # Symmetric arms keep zero at the colour midpoint; the field is signed.
    limit = np.ceil(np.abs(values).max() * 10.0) / 10.0
    norm = TwoSlopeNorm(vmin=-limit, vcenter=0.0, vmax=limit)
    cmap = to_cmap("vik")

    with plt.rc_context(matplotlib_rc("agu")):
        fig, ax = plt.subplots()

        mesh = hovmoller(
            ax, time, space, values,
            cmap=cmap, norm=norm, levels=None, rasterized=True,
        )

        # A single zero contour from a smoothed copy, restricted to the wave
        # packet. Contouring the raw noisy field creates spurious loops.
        smooth = gaussian_filter(values, sigma=(3.0, 3.0))
        band = (space >= 15.0) & (space <= 45.0)
        ax.contour(
            time, space[band], smooth[:, band].T, levels=[0.0],
            colors="#111111", linewidths=1.0, alpha=0.9,
        )
        ax.text(0.015, 0.03, "zero contour", transform=ax.transAxes,
                fontsize=6.5, color="#111111",
                bbox={"facecolor": "white", "edgecolor": "none",
                      "alpha": 0.75, "pad": 1.5})

        # The AGU graticule would otherwise be drawn over the opaque raster.
        ax.set_axisbelow(True)
        ax.set_xlabel("Time (days)")
        ax.set_ylabel("Distance (km)")
        ax.set_title("Propagating signal (Hovmoller diagram)")

        cbar = fig.colorbar(
            mesh, ax=ax, fraction=0.055, aspect=20, shrink=0.92, pad=0.025
        )
        ticks = np.linspace(-limit, limit, 5)
        cbar.set_ticks(ticks)
        cbar.set_ticklabels([f"{t:.1f}" for t in ticks])
        cbar.set_label("Amplitude (a.u.)")
        cbar.ax.tick_params(length=2.5)

        # Phase crests obey t/48 - s/45 = const, so distance rises with time
        # (ds/dt = 45/48). The arrow sits above 51 km, where the Gaussian
        # envelope leaves only noise, so it does not cover the wave packet.
        ax.text(
            174, 54.2, "phase propagation",
            ha="right", va="center", fontsize=7, color="#1a1a1a",
            bbox=dict(facecolor="white", edgecolor="none", alpha=0.85, pad=1.5),
        )
        ax.annotate(
            "", xy=(185.0, 59.0), xytext=(176.0, 50.4),
            arrowprops=dict(
                arrowstyle="-|>", color="#1a1a1a", lw=0.9,
                mutation_scale=8, shrinkA=0, shrinkB=0,
            ),
        ).arrow_patch.set_path_effects(
            [pe.withStroke(linewidth=2.2, foreground="white")]
        )

        result = save_figure(
            fig, OUT / "08_hovmoller", preset="agu",
            formats=("png", "pdf"),
            meta={
                "title": "Propagating signal (Hovmoller diagram)",
                "subject": "Space-time diagram of a synthetic propagating wave",
                "keywords": "Hovmoller, space-time, phase propagation, vik, AGU",
                "script": __file__,
                "data": {**data_meta, "n_time": N_TIME, "n_space": N_SPACE},
            },
        )

    print(result["qa"]["verdict"], result["files"])


if __name__ == "__main__":
    main()
