"""Starter: hillshade + hypsometric terrain map (synthetic DEM).

Run: .venv/bin/python templates/terrain/start.py
Output: templates/terrain/output/start.{png,pdf} + sidecars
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
from gsvi.palettes import to_cmap
from gsvi.presets import matplotlib_rc
from gsvi.render import save_figure
from gsvi.terrain import blend_hillshade, grid_spacing_m, hillshade, hypsometric_tint

OUT = Path(__file__).resolve().parent / "output" / "start"


def main() -> None:
    z, extent, meta = synth_dem(shape=(400, 400))
    dx, dy = grid_spacing_m(extent, z.shape)
    shade = hillshade(z, dx=dx, dy=dy, z_factor=2.0, multidirectional=True)
    rgb = blend_hillshade(hypsometric_tint(z), shade, alpha=0.5)

    with plt.rc_context(matplotlib_rc("terrain")):
        fig, ax = plt.subplots()
        ax.imshow(rgb, extent=extent, origin="lower")
        ax.set_xlabel("Longitude (°E)")
        ax.set_ylabel("Latitude (°N)")
        ax.set_title("Starter terrain map")
        sm = plt.cm.ScalarMappable(cmap=to_cmap("gsvi-hypsometric"),
                                   norm=plt.Normalize(np.nanmin(z), np.nanmax(z)))
        cb = fig.colorbar(sm, ax=ax, shrink=0.85)
        cb.set_label("Elevation (m)")
        save_figure(fig, OUT, preset="terrain", formats=("png", "pdf"),
                    meta={"title": "Starter terrain map", **meta})


if __name__ == "__main__":
    main()
