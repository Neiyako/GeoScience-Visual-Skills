"""Volume rendering of a synthetic scalar field with PyVista.

Chart      : direct volume rendering (composite) inside a bounding box.
Data       : gsvi.data.volume_field(shape=(80, 80, 80)); synthetic, no network.
Units      : x, y and z in model kilometres (x, y in [-1, 1] km, z in [0, 2] km).
             The fixture is a Cartesian model grid, so no lon/lat conversion is
             needed; isotropic 25.3 m voxels, vertical exaggeration x1.0.
Palette    : cividis (sequential), piecewise opacity transfer function.
             Values below 0.12 a.u. are clipped (opacity 0) to remove haze.
Preset     : 3d (white studio, cividis, orthographic camera); text sizes are
             scaled for the 2400 x 1600 raster rather than print points.
Output     : examples/multidimensional/output/04_volume_rendering.png
             (+ .meta.json and .qa.json sidecars from save_pyvista).
Run        : cd GeoScience-Visual-Skills
             .venv/bin/python examples/multidimensional/04_volume_rendering.py

The third dimension is the measured scalar value itself, sampled on a cubic
grid; two Gaussian blobs and a vertical plume give internal structure that a
2D slice cannot show in one view. Occlusion is handled by a high opacity
threshold that discards the low-level haze, keeping the blobs and the plume
core as the only opaque features.
"""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))

import matplotlib

matplotlib.use("Agg")
import pyvista as pv

from gsvi.data import volume_field
from gsvi.palettes import to_cmap
from gsvi.render import save_pyvista

OUT = ROOT / "examples/multidimensional/output"

TITLE_FONT = 28
LABEL_FONT = 26   # 26 px @ 300 dpi = 6.24 pt, above the 6 pt QA floor
NOTE_FONT = 26


def _grid(x, y, z, values):
    """Build an ImageData with x fastest (VTK point order)."""
    nz, ny, nx = values.shape
    grid = pv.ImageData(dimensions=(nx, ny, nz))
    grid.origin = (float(x[0]), float(y[0]), float(z[0]))
    grid.spacing = (
        float(x[1] - x[0]),
        float(y[1] - y[0]),
        float(z[1] - z[0]),
    )
    # values is (nz, ny, nx); C-order ravel gives x fastest, z slowest.
    grid["field"] = values.ravel()
    return grid


def main():
    x, y, z, values, meta = volume_field(shape=(80, 80, 80), seed=23)
    grid = _grid(x, y, z, values)

    # Piecewise opacity: threshold haze, then ramp through plume to blobs.
    # Control values sit on the lookup-table range (clim below). The mid-level
    # shell stays translucent so the high-value cores (0.90/0.97) remain
    # visible instead of being hidden behind an opaque wall.
    clim = (0.12, 0.97)
    opacity = [0.00, 0.00, 0.00, 0.01, 0.02, 0.04, 0.07, 0.12, 0.20, 0.38, 0.88, 1.00]
    transfer = [
        (round(clim[0] + k * (clim[1] - clim[0]) / (len(opacity) - 1), 3), a)
        for k, a in enumerate(opacity)
    ]

    pv.OFF_SCREEN = True
    plotter = pv.Plotter(off_screen=True, window_size=(1200, 800))
    plotter.set_background("white")

    plotter.add_volume(
        grid,
        scalars="field",
        cmap=to_cmap("cividis"),
        clim=clim,
        opacity=opacity,
        n_colors=256,
        shade=False,
        ambient=0.45,
        diffuse=0.70,
        specular=0.10,
        blending="composite",
        scalar_bar_args={
            "title": "",                       # placed manually to clear the top label
            "vertical": True,
            "n_labels": 4,
            "color": "#222222",
            "label_font_size": LABEL_FONT,
            "position_x": 0.88,
            "position_y": 0.12,
            "width": 0.040,
            "height": 0.54,
            "use_opacity": False,
            "outline": True,
            "unconstrained_font_size": True,
        },
    )

    # Box outline only: the opacity threshold already separates blobs from
    # haze, so orthogonal slice outlines would add clutter, not orientation.
    plotter.add_mesh(grid.outline(), color="#666666", line_width=1.4)

    # Box axes with explicit km ranges; x/y numeric labels are added at the
    # midpoints/far corners below so the shared front corner stays unlabelled.
    _b = grid.bounds
    plotter.show_bounds(
        bounds=_b,
        location="outer",
        grid=False,
        show_xlabels=False,
        show_ylabels=False,
        show_zlabels=True,
        xtitle=f"x (km)  {_b[0]:.0f} to {_b[1]:.0f}",
        ytitle=f"y (km)  {_b[2]:.0f} to {_b[3]:.0f}",
        ztitle=f"z (km, VE x1)  {_b[4]:.0f} to {_b[5]:.0f}",
        n_zlabels=3,
        fmt="%.0f",
        font_size=LABEL_FONT,
        color="#333333",
        padding=0.0,
    )

    # Orthographic camera, ~24 deg elevation, 32 deg azimuth: the two blobs
    # separate horizontally and the central vertical plume stays visible.
    plotter.enable_parallel_projection()
    plotter.camera_position = [(3.2, 2.0, 2.7), (0.0, 0.0, 1.0), (0.0, 0.0, 1.0)]
    plotter.camera.zoom(0.95)

    # x/y numeric ticks: endpoints on the corners shared with the z axis stay
    # unlabelled (the titles state the full ranges).
    _off = 0.04
    plotter.add_point_labels(
        [[0.0, _b[3] + _off, _b[4]], [_b[1], _b[3] + _off, _b[4]],
         [_b[1] + _off, 0.0, _b[4]]],
        ["0", f"{_b[1]:.0f}", "0"],
        font_size=LABEL_FONT,
        text_color="#333333",
        shape=None,
        show_points=False,
        justification_horizontal="center",
        justification_vertical="center",
        always_visible=True,
    )

    title = plotter.add_text(
        "Synthetic scalar field - volume rendering",
        position=(0.5, 0.940),
        viewport=True,
        font_size=TITLE_FONT,
        color="#1a1a1a",
    )
    title.prop.justification_horizontal = "center"
    plotter.add_text(
        "Scalar field (a.u.)",
        position=(0.965, 0.705),                    # right-aligned above the bar
        font_size=LABEL_FONT,
        color="#222222",
        viewport=True,
    ).prop.justification_horizontal = "right"
    plotter.add_text(
        "80 x 80 x 80 voxels, isotropic 25.3 m, axes in km, VE x1\n"
        "values < 0.12 a.u. transparent",
        position=(0.012, 0.020),                   # keep >=2 mm bottom clearance
        font_size=NOTE_FONT,
        color="#555555",
        viewport=True,
    )
    plotter.show_axes()

    save_pyvista(
        plotter,
        OUT / "04_volume_rendering.png",
        width=2400,
        height=1600,
        dpi=300,
        text_sizes_px={
            "title": TITLE_FONT,
            "scalar bar title": LABEL_FONT,
            "scalar bar tick labels": LABEL_FONT,
            "axis titles and z tick labels": LABEL_FONT,
            "x/y tick labels": LABEL_FONT,
            "footnote": NOTE_FONT,
        },
        meta={
            "title": "Synthetic scalar field - volume rendering",
            "subject": "PyVista composite volume rendering; cividis; VE x1",
            "keywords": "volume rendering, PyVista, synthetic, scalar field",
            "data": {
                "synthetic": True,
                "generator": meta["generator"],
                "seed": meta["seed"],
                "shape": list(values.shape),
                "units": "km (x, y, z); field a.u.",
                "vertical_exaggeration": 1.0,
                "voxel_size_km": round(float(x[1] - x[0]), 4),
                "clipped_below_au": clim[0],
            },
            "engine": f"PyVista {pv.__version__}",
            "palette": "cividis",
            "transfer_function": transfer,
            "camera": {
                "projection": "orthographic",
                "position": [3.2, 2.0, 2.7],
                "focal_point": [0.0, 0.0, 1.0],
                "view_up": [0.0, 0.0, 1.0],
            },
        },
    )

    plotter.close()
    print(f"wrote {OUT / '04_volume_rendering.png'}")
    print(f"field range: {values.min():.3f} .. {values.max():.3f} a.u.")
    print(f"voxel size: {float(x[1] - x[0]) * 1000:.1f} m (isotropic)")


if __name__ == "__main__":
    main()
