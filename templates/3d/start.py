"""Starter: offscreen PyVista DEM surface, saved as a DPI-tagged PNG.

Run: .venv/bin/python templates/3d/start.py
Output: templates/3d/output/start.png + .meta.json / .qa.json
"""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))

import numpy as np
import pyvista as pv

from gsvi.data import synth_dem
from gsvi.palettes import register_colormaps, to_cmap
from gsvi.render import save_pyvista

OUT = Path(__file__).resolve().parent / "output" / "start"


def main() -> None:
    register_colormaps()
    pv.OFF_SCREEN = True
    z, extent, meta = synth_dem(shape=(260, 260), extent=(2, 8, 42, 48))
    lon = np.linspace(extent[0], extent[1], z.shape[1])
    lat = np.linspace(extent[2], extent[3], z.shape[0])
    lon2d, lat2d = np.meshgrid(lon, lat)
    exaggeration = 3.0
    # Work in local kilometres, not degrees: mixing degrees with km makes a wall.
    x_km = (lon2d - 5.0) * 111.0 * np.cos(np.deg2rad(45.0))
    y_km = (lat2d - 45.0) * 111.0
    grid = pv.StructuredGrid(x_km, y_km, z / 1000.0 * exaggeration)
    grid["Elevation (m)"] = z.ravel(order="F")

    plotter = pv.Plotter(off_screen=True, window_size=(1800, 1200))
    plotter.set_background("white")
    plotter.add_mesh(grid, scalars="Elevation (m)", cmap=to_cmap("gsvi-hypsometric"),
                     show_scalar_bar=False, smooth_shading=True)
    plotter.add_scalar_bar(title="Elevation (m)", n_labels=5, fmt="%.0f",
                           color="#1a1a1a", vertical=True)
    plotter.add_axes(color="#1a1a1a")
    plotter.camera_position = "iso"
    plotter.camera.zoom(1.15)
    save_pyvista(plotter, OUT.with_suffix(".png"), width=1800, height=1200,
                 meta={"title": "Starter 3D DEM",
                       "vertical_exaggeration": exaggeration, **meta})
    plotter.close()


if __name__ == "__main__":
    main()
