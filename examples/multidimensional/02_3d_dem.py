"""3D surface of a synthetic DEM on a local-kilometre grid (PyVista).

Chart     : structured terrain surface with a hypsometric scalar ramp, a
            neutral outline, labelled axes and an "Elevation (m)" scalar bar.
            The third dimension is measured elevation (m); the reader gains
            the ridge/valley continuity that a flat tinted map hides, at the
            cost of precise height reading, so the scalar bar and the axes
            carry the scale instead.
Data      : synthetic; ``gsvi.data.synth_dem(shape=(300, 300),
            extent=(2, 8, 42, 48), seed=7)`` in metres on a lon/lat grid.
            Fictional terrain; no real place is represented.
Units     : x/y are local kilometres about 5 E, 45 N:
            x = (lon - 5) * 111 * cos(45 deg), y = (lat - 45) * 111.
            z = elevation_km * 10, so the vertical axis is in kilometres and
            the surface is vertically exaggerated by a factor of 10 (stated
            on the figure and in this docstring).
Preset    : 3d (white studio, Comic Sans MS / Xiaolai, neutral axes, no 2D
            chart frame).
Outputs   : examples/multidimensional/output/02_3d_dem.png (+ .meta.json and
            .qa.json sidecars). 2400 x 1600 px at 300 dpi.
Run       : ``.venv/bin/python examples/multidimensional/02_3d_dem.py`` from
            the project root.

The colour ramp is ``gsvi-hypsometric`` passed to PyVista as a Matplotlib
Colormap; the scalar bar reports true metres, while the z axis reports the
exaggerated kilometres. Perspective is off (isometric camera); the stated
vertical exaggeration is the only geometric distortion.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))

import matplotlib

matplotlib.use("Agg")

import numpy as np
import pyvista as pv

from gsvi.data import synth_dem
from gsvi.palettes import to_cmap
from gsvi.render import save_pyvista

OUT = ROOT / "examples/multidimensional/output"
STEM = OUT / "02_3d_dem"
TITLE = "Synthetic DEM - 3D surface"
TITLE_FONT = 30
META_FONT = 26              # 26 px @ 300 dpi = 6.24 pt, above the 6 pt QA floor
VE = 10.0                    # vertical exaggeration, stated on the figure
LON0, LAT0 = 5.0, 45.0       # local-grid origin (degrees)
KM_PER_DEG_LAT = 111.0
KM_PER_DEG_LON = 111.0 * np.cos(np.deg2rad(LAT0))


def build_grid(elevation: np.ndarray, extent: tuple[float, float, float, float]) -> pv.StructuredGrid:
    """StructuredGrid in local kilometres; z is elevation in km x VE."""
    lon0, lon1, lat0, lat1 = extent
    ny, nx = elevation.shape
    lon = np.linspace(lon0, lon1, nx)
    lat = np.linspace(lat0, lat1, ny)
    lon2d, lat2d = np.meshgrid(lon, lat)          # shape (ny, nx)

    x = (lon2d - LON0) * KM_PER_DEG_LON            # km east
    y = (lat2d - LAT0) * KM_PER_DEG_LAT            # km north
    z = elevation / 1000.0 * VE                    # km, exaggerated

    points = np.column_stack([x.ravel(), y.ravel(), z.ravel()])
    grid = pv.StructuredGrid()
    grid.points = points
    grid.dimensions = (nx, ny, 1)                  # x varies fastest
    grid["Elevation (m)"] = elevation.ravel()
    return grid


def main() -> dict:
    elevation, extent, data_meta = synth_dem(
        shape=(300, 300), extent=(2, 8, 42, 48), seed=7
    )
    grid = build_grid(elevation, extent)

    cmap = to_cmap("gsvi-hypsometric")             # Matplotlib Colormap object
    vmin, vmax = float(elevation.min()), float(elevation.max())

    pv.OFF_SCREEN = True
    plotter = pv.Plotter(off_screen=True, window_size=(2400, 1600))
    plotter.set_background("white")

    plotter.add_mesh(
        grid,
        scalars="Elevation (m)",
        cmap=cmap,
        clim=(vmin, vmax),
        smooth_shading=True,
        ambient=0.32,
        diffuse=0.68,
        specular=0.10,
        scalar_bar_args={
            "title": "",                       # set manually to clear the top label
            "vertical": True,
            "position_x": 0.905,
            "position_y": 0.22,
            "width": 0.030,
            "height": 0.46,
            "n_labels": 6,
            "fmt": "%.0f",
            "label_font_size": 26,
            "color": "#222222",
            "outline": True,
            "background_color": "white",
        },
    )
    plotter.add_mesh(grid.outline(), color="#666666", line_width=1.6)

    x_min, x_max = grid.bounds[0], grid.bounds[1]
    y_min, y_max = grid.bounds[2], grid.bounds[3]
    # x and y endpoint labels would collide where the two outer axes meet at
    # the shared front corner; the titles state both ranges, so no numeric
    # x/y tick labels are drawn.
    plotter.show_bounds(
        bounds=grid.bounds,
        location="outer",
        grid=False,
        show_xlabels=False,
        show_ylabels=False,
        show_zlabels=True,
        xtitle=f"x (km east)  {x_min:.0f} to {x_max:.0f}",
        ytitle=f"y (km north)  {y_min:.0f} to {y_max:.0f}",
        ztitle=f"z (km, VE x{VE:g})",
        n_zlabels=2,                               # short axis: min/max only
        fmt="%.1f",
        font_size=26,
        color="#333333",
        padding=0.0,                               # true bounds: no '-0' z tick
    )

    title = plotter.add_text(
        TITLE,
        position=(0.5, 0.955),
        font_size=TITLE_FONT,
        color="#1a1a1a",
        viewport=True,
    )
    title.prop.justification_horizontal = "center"
    title.prop.justification_vertical = "center"
    plotter.add_text(
        f"Vertical exaggeration x{VE:g}",
        position=(0.705, 0.905),
        font_size=META_FONT,
        color="#555555",
        viewport=True,
    )
    plotter.add_text(
        "Elevation (m)",
        position=(0.965, 0.700),               # right-aligned above the bar
        font_size=26,
        color="#222222",
        viewport=True,
    ).prop.justification_horizontal = "right"
    plotter.add_text(
        "Synthetic data - fictional terrain",
        position=(0.015, 0.030),
        font_size=META_FONT,
        color="#555555",
        viewport=True,
    )

    plotter.camera_position = "iso"
    plotter.reset_camera()
    plotter.enable_parallel_projection()           # orthographic, measurement-safe
    plotter.camera.zoom(1.05)                      # fill the frame, keep margins
    camera_km = [round(float(v), 1) for v in plotter.camera.position]
    plotter.enable_anti_aliasing("ssaa")

    result = save_pyvista(
        plotter,
        STEM.with_suffix(".png"),
        width=2400,
        height=1600,
        dpi=300,
        text_sizes_px={
            "title": TITLE_FONT,
            "vertical exaggeration note": META_FONT,
            "scalar bar title": 26,
            "scalar bar tick labels": 26,
            "axis titles and z tick labels": 26,
            "footnote": META_FONT,
        },
        meta={
            "title": TITLE,
            "subject": f"Synthetic DEM surface in local kilometres, VE x{VE:g}",
            "keywords": "DEM, terrain, 3D surface, PyVista, vertical exaggeration, "
                        "hypsometric, synthetic",
            "script": str(Path(__file__)),
            "chart": "3D surface (StructuredGrid)",
            "engine": "PyVista",
            "palette": {"sequential": "gsvi-hypsometric"},
            "vertical_exaggeration": VE,
            "vertical_units": f"km (elevation_km x {VE:g})",
            "horizontal_units": "km (local about 5E, 45N)",
            "vertical_axis": f"z = elevation_km * {VE:g}",
            "camera": "iso, orthographic, zoom 1.05",
            "camera_position_km": camera_km,
            "parallel_projection": True,
            "scalar_bar": "Elevation (m), fixed range over the full grid",
            "data": {
                **data_meta,
                "shape": list(elevation.shape),
                "extent": list(extent),
                "units": "m",
                "elevation_range_m": [round(vmin, 1), round(vmax, 1)],
                "provenance": "Synthetic DEM - fictional terrain",
            },
        },
    )
    plotter.close()
    return result


if __name__ == "__main__":
    out = main()
    print("wrote:", out["file"])
    print("QA:", out["qa"]["verdict"], out["qa"]["counts"])
