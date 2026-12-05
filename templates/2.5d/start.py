"""Starter: 2.5D terrain surface with a stated vertical exaggeration.

Run: .venv/bin/python templates/2.5d/start.py
Output: templates/2.5d/output/start.{png,pdf} + sidecars
"""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from gsvi.data import synth_dem
from gsvi.presets import matplotlib_rc
from gsvi.render import save_figure
from gsvi.terrain import hypsometric_tint

OUT = Path(__file__).resolve().parent / "output" / "start"


def main() -> None:
    z, extent, meta = synth_dem(shape=(220, 220), extent=(2, 8, 42, 48))
    lon = np.linspace(extent[0], extent[1], z.shape[1])
    lat = np.linspace(extent[2], extent[3], z.shape[0])
    lon2d, lat2d = np.meshgrid(lon, lat)
    km_per_deg = 111.0
    width_km = (extent[1] - extent[0]) * km_per_deg
    z_km = (z - z.min()) / 1000.0
    exaggeration = 4.0

    with plt.rc_context(matplotlib_rc("3d")):
        fig = plt.figure()
        ax = fig.add_subplot(projection="3d")
        ax.plot_surface(lon2d, lat2d, z_km * exaggeration,
                        facecolors=hypsometric_tint(z), linewidth=0,
                        antialiased=False, shade=False)
        ax.set_xlabel("Longitude (°E)")
        ax.set_ylabel("Latitude (°N)")
        ax.set_zlabel(f"Elevation × {exaggeration:g} (km)")
        ax.set_title("Starter 2.5D terrain")
        ax.text2D(0.01, 0.01, f"Vertical exaggeration ×{exaggeration:g}",
                  transform=ax.transAxes, fontsize=6.5, color="#4d4d4d")
        save_figure(fig, OUT, preset="3d", formats=("png", "pdf"),
                    meta={"title": "Starter 2.5D terrain", "vertical_exaggeration": exaggeration,
                          **meta})


if __name__ == "__main__":
    main()
