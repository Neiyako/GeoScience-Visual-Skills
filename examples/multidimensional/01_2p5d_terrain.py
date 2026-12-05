"""Hypsometric 2.5D terrain surface built with Matplotlib mplot3d.

Chart    : perspective-ish orthographic surface with hypsometric face colours,
           labelled axes and an "Elevation (m)" scalar bar. The third
           dimension is elevation, a measured variable, not a decorative
           offset.
Data     : gsvi.data.synth_dem(shape=(240, 240), extent=(2, 8, 42, 48), seed=7)
           on a lon/lat grid, elevation in metres. Synthetic, fictional terrain;
           no real place is represented.
Geometry : local kilometres, x = (lon - 5) * 111 * cos(45), y = (lat - 45) * 111,
           z = elevation_km * 3. Axis spans ~471 km (E-W) x ~666 km (N-S).
Vertical : exaggeration x3 (stated in the figure footnote and the sidecar).
Preset   : 3d, 150 x 110 mm, white studio background.
Output   : examples/multidimensional/output/01_2p5d_terrain.{png,pdf}
           plus .meta.json / .qa.json sidecars.
Run      : .venv/bin/python examples/multidimensional/01_2p5d_terrain.py

The surface is subsampled by rstride/cstride 2 (~14k quads) to stay inside the
mplot3d comfort range; elevations and the colour mapping are unchanged.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.cm import ScalarMappable
from matplotlib.colors import Normalize

from gsvi.data import synth_dem
from gsvi.palettes import to_cmap
from gsvi.presets import matplotlib_rc
from gsvi.render import save_figure
from gsvi.terrain import hypsometric_tint

PRESET = "3d"
OUT = ROOT / "examples/multidimensional/output"
STEM = OUT / "01_2p5d_terrain"
TITLE = "Synthetic terrain - 2.5D surface"
VE = 3.0
KM_PER_DEG = 111.0
LAT_MID = 45.0
LON_C, LAT_C = 5.0, 45.0


def main() -> dict:
    elevation, extent, data_meta = synth_dem(
        shape=(240, 240), extent=(2.0, 8.0, 42.0, 48.0), seed=7
    )
    lon0, lon1, lat0, lat1 = extent
    ny, nx = elevation.shape
    lon = np.linspace(lon0, lon1, nx)
    lat = np.linspace(lat0, lat1, ny)

    # Consistent units: local kilometres on all three axes. z is stored in km
    # and multiplied by VE, so the box can use a 1:1:1 unit scale.
    x = (lon - LON_C) * KM_PER_DEG * np.cos(np.deg2rad(LAT_MID))
    y = (lat - LAT_C) * KM_PER_DEG
    z = elevation / 1000.0 * VE
    X, Y = np.meshgrid(x, y)

    z_top = float(np.ceil(z.max()))
    z_base = 0.0
    x_span = float(x[-1] - x[0])
    y_span = float(y[-1] - y[0])

    rgb = hypsometric_tint(elevation, cmap="gsvi-hypsometric")
    cmap = to_cmap("gsvi-hypsometric")
    norm = Normalize(vmin=float(elevation.min()), vmax=float(elevation.max()))

    rc = matplotlib_rc(PRESET)
    rc["figure.constrained_layout.use"] = False  # manual room for the z axis
    with plt.rc_context(rc):
        fig = plt.figure(figsize=(150 / 25.4, 110 / 25.4))
        ax = fig.add_axes([0.03, 0.07, 0.80, 0.845], projection="3d")
        ax.set_proj_type("ortho")  # no perspective distortion of the relief

        ax.plot_surface(
            X, Y, z, facecolors=rgb, rstride=2, cstride=2,
            linewidth=0.0, antialiased=False, shade=False,
        )
        # Equal unit scale on all axes; the x3 exaggeration lives in z itself.
        ax.set_box_aspect((x_span, y_span, z_top), zoom=1.35)
        ax.set_xlim(float(x.min()), float(x.max()))
        ax.set_ylim(float(y.min()), float(y.max()))
        ax.set_zlim(z_base, z_top)
        ax.set_xticks([-200, 0, 200])
        ax.set_yticks([-300, 0, 300])
        # z is displayed in exaggerated kilometres (elevation_km x 3); the
        # label states the unit and the exaggeration, matching the suite rule.
        ax.set_zticks([0, 20])
        # Pull the z tick numbers left, into the empty gutter between the box
        # and the colour bar (default placement lands on the bar labels).
        ax.zaxis.set_tick_params(pad=-12)
        ax.zaxis._axinfo["juggled"] = (0, 1, 2)

        ax.set_xlabel("Easting (km)", labelpad=12)
        ax.set_ylabel("Northing (km)", labelpad=17)
        # mplot3d parks the default z label beside the colour bar, where it
        # collides with the bar labels; place it in the left margin instead.
        ax.set_zlabel("")
        ax.view_init(elev=32, azim=-60)
        ax.set_title(TITLE, pad=4)
        fig.text(0.06, 0.56, "z (km, ×3)", rotation=90,
                 ha="center", va="center", fontsize=9, color="#222222")

        for axis in (ax.xaxis, ax.yaxis, ax.zaxis):
            axis.pane.set_facecolor((1.0, 1.0, 1.0, 0.0))
            axis.pane.set_edgecolor("#cccccc")
            axis._axinfo["grid"]["color"] = (0.88, 0.88, 0.88, 0.7)

        sm = ScalarMappable(norm=norm, cmap=cmap)
        sm.set_array([])
        cax = fig.add_axes([0.86, 0.25, 0.018, 0.52])
        cbar = fig.colorbar(sm, cax=cax)
        cbar.set_label("Elevation (m)", labelpad=6)
        # Label the true range ends so the bar cannot be misread as 1000-7000.
        cbar.set_ticks([250, 1000, 2000, 3000, 4000, 5000, 6000, 7050])
        cbar.ax.tick_params(labelsize=7, length=2.5, width=0.5, pad=2)
        # The 3d preset turns axes.grid on; the colourbar axis inherits it and
        # the grid lines wash out the colour ramp at every tick.
        cbar.ax.grid(False)
        cbar.ax.yaxis.grid(False)
        cbar.outline.set_visible(True)
        cbar.outline.set_linewidth(0.4)
        cbar.outline.set_edgecolor("#999999")

        fig.text(
            0.5, 0.0385,
            f"Vertical exaggeration x{VE:g}  ·  synthetic data (fictional terrain)"
            f"  ·  camera elev 32°, azim -60°",
            ha="center", va="bottom", fontsize=6.5, color="#4d4d4d",
        )

        result = save_figure(
            fig, STEM, preset=PRESET, formats=("png", "pdf"),
            meta={
                "title": TITLE,
                "subject": "Hypsometric 2.5D terrain surface of a synthetic DEM",
                "keywords": "2.5D terrain, hypsometric tint, elevation surface, "
                            "vertical exaggeration, synthetic DEM",
                "vertical_exaggeration": VE,
                "vertical_units": "km (surface), m (colourbar)",
                "camera": {"elevation_deg": 32, "azimuth_deg": -60,
                           "projection": "orthographic"},
                "axis_labels": {"x": "Easting (km)", "y": "Northing (km)",
                                "z": "z (km, ×3), ticks 0-20"},
                "geometry": {
                    "x": "x = (lon - 5) * 111 * cos(45) km",
                    "y": "y = (lat - 45) * 111 km",
                    "z": "z = elevation_km * 3",
                    "horizontal_span_km": [round(x_span, 1), round(y_span, 1)],
                },
                "render_note": "plot_surface rstride=cstride=2; shade=False; antialiased=False",
                "data": {
                    **data_meta,
                    "elevation_min_m": round(float(elevation.min()), 1),
                    "elevation_max_m": round(float(elevation.max()), 1),
                    "units": "m",
                    "provenance": "Synthetic data - fictional terrain",
                },
                "script": str(Path(__file__)),
            },
        )
        plt.close(fig)
    return result


if __name__ == "__main__":
    out = main()
    print("wrote:", ", ".join(out["files"]))
    print("QA:", out["qa"]["verdict"], out["qa"]["counts"])
