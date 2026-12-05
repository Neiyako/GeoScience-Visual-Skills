"""Relief analysis: multidirectional illumination and slope.

Chart      : two-panel terrain analysis. (a) multidirectional hillshade shown in
             greyscale with an "Illumination (-)" 0-1 colorbar; (b) slope in
             degrees on a sequential palette with a "Slope (deg)" colorbar.
Data       : gsvi.data.synth_dem(shape=(520, 520), seed=7) - deterministic
             synthetic terrain (metres), extent 2-8 E, 42-48 N. Fictional.
Projection : Albers Equal Area (central lon 5 E, lat 45 N, standard parallels
             43 N / 47 N), drawn from a PlateCarree lon/lat grid. No north
             arrow: meridians converge away from 5 E, so the sheet is not
             north-up across its width; the graticule carries orientation.
Preset     : terrain (183 x 85 mm).
Outputs    : examples/cartography/output/04_hillshade_slope.{png,pdf}
             plus .qa.json and .meta.json sidecars.
Run        : .venv/bin/python examples/cartography/04_hillshade_slope.py

Derivation: cell spacing dx/dy comes from terrain.grid_spacing_m (about
910 m x 1278 m at 45 N), so slope is a physical metric (z-factor 1). The
hillshade is a visual layer and uses a stated vertical exaggeration of x4 to
lift the very gentle relief; it is not a measured surface. No cell reaches 30
degrees (max 10.8 deg), so the optional 30-degree contour is omitted rather
than drawn empty. Synthetic data - fictional geography.
"""
from pathlib import Path
import sys
from copy import deepcopy
from dataclasses import replace

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Rectangle
from cartopy import crs as ccrs

from gsvi import cartography as gc
from gsvi.data import synth_dem
from gsvi.palettes import to_cmap
from gsvi.presets import load_preset, matplotlib_rc
from gsvi.render import save_figure
from gsvi.terrain import grid_spacing_m, hillshade, slope_aspect

OUT = ROOT / "examples/cartography/output"
STEM = "04_hillshade_slope"
NOTE = "Synthetic data — fictional geography"
HILLSHADE_Z = 4.0  # stated vertical exaggeration (visual only), x4


def main() -> None:
    elev, extent, data_meta = synth_dem(shape=(520, 520))
    lon0, lon1, lat0, lat1 = extent
    ny, nx = elev.shape
    dx, dy = grid_spacing_m(extent, elev.shape)
    lon = np.linspace(lon0, lon1, nx)
    lat = np.linspace(lat0, lat1, ny)

    # Slope is physical (z=1, metric spacing); the hillshade is a visual layer
    # with a stated x4 exaggeration because this DEM is gently sloping.
    slope, _ = slope_aspect(elev, dx=dx, dy=dy, z_factor=1.0)
    shade = hillshade(elev, dx=dx, dy=dy, z_factor=HILLSHADE_Z,
                      multidirectional=True)

    # terrain preset at the requested 183 x 85 mm, without editing the YAML.
    preset = load_preset("terrain")
    raw = deepcopy(dict(preset.raw))
    raw["figure"]["height_mm"] = 85
    preset = replace(preset, raw=raw)

    proj = ccrs.AlbersEqualArea(
        central_longitude=5.0, central_latitude=45.0,
        standard_parallels=(43.0, 47.0),
    )
    grid_kw = dict(xlocs=[2, 4, 6, 8], ylocs=[42, 44, 46, 48],
                   linewidth=0.3, color="#b7b2a8", linestyle="--", alpha=0.6)

    with plt.rc_context(matplotlib_rc(preset)):
        fig, (ax_a, ax_b) = plt.subplots(
            1, 2, figsize=(raw["figure"]["width_mm"] / 25.4,
                           raw["figure"]["height_mm"] / 25.4),
            subplot_kw={"projection": proj},
        )

        for ax in (ax_a, ax_b):
            ax.set_extent([lon0, lon1, lat0, lat1], crs=ccrs.PlateCarree())
            # Paper-coloured corners, not water: the DEM is the whole extent.
            ax.set_facecolor("#ffffff")

        # (a) multidirectional illumination, greyscale, fixed 0-1 scale.
        mesh_a = ax_a.pcolormesh(
            lon, lat, shade, transform=ccrs.PlateCarree(), shading="auto",
            cmap="gray", vmin=0.0, vmax=1.0, rasterized=True, zorder=3,
        )
        gl_a = ax_a.gridlines(draw_labels=True, **grid_kw)
        gl_a.top_labels = False
        gl_a.right_labels = False
        gl_a.rotate_labels = False

        # (b) physical slope, sequential palette, round upper bound.
        vmax = float(np.ceil(slope.max()))
        mesh_b = ax_b.pcolormesh(
            lon, lat, slope, transform=ccrs.PlateCarree(), shading="auto",
            cmap=to_cmap("cividis"), vmin=0.0, vmax=vmax,
            rasterized=True, zorder=3,
        )
        gl_b = ax_b.gridlines(draw_labels=False, **grid_kw)

        # Colorbars: one per panel, different variables and units.
        cbar_a = fig.colorbar(mesh_a, ax=ax_a, fraction=0.045, aspect=18,
                              shrink=0.92, pad=0.02)
        cbar_a.set_ticks([0.0, 0.25, 0.5, 0.75, 1.0])
        cbar_a.set_label("Illumination (-)")

        cbar_b = fig.colorbar(mesh_b, ax=ax_b, fraction=0.045, aspect=18,
                              shrink=0.92, pad=0.02)
        cbar_b.set_ticks(np.arange(0, vmax + 1, 2))
        cbar_b.set_label("Slope (deg)")

        # One scale bar on (a); ground width is approximate on an Albers sheet.
        bar = gc.scale_bar(ax_a, length_km=None, location=(0.06, 0.055),
                           height=0.012, segments=4, preset=preset)
        # A translucent backing panel keeps the bar legible over the raster;
        # zorder 19 places it behind the bar segments (zorder 20).
        pad = 0.012
        ax_a.add_patch(Rectangle(
            (bar["x0"] - pad, 0.042), bar["fraction"] + 2 * pad, 0.062,
            transform=ax_a.transAxes, facecolor="white", edgecolor="none",
            alpha=0.82, zorder=19, clip_on=False,
        ))

        ax_b.text(0.97, 0.035, "Scale identical to (a)", transform=ax_b.transAxes,
                  ha="right", va="bottom", fontsize=6.5, color="#4d4d4d",
                  bbox=dict(facecolor="white", edgecolor="none", alpha=0.8,
                            pad=1.2), zorder=21)

        # Panel letters, lowercase per the Nature-like convention.
        for ax, letter in ((ax_a, "a"), (ax_b, "b")):
            ax.text(-0.11, 1.02, letter, transform=ax.transAxes, ha="left",
                    va="bottom", fontsize=raw["font"]["panel_size"],
                    fontweight="bold", zorder=25)

        fig.suptitle("Relief analysis: illumination and slope",
                     fontsize=raw["font"]["title_size"], fontweight="bold")
        fig.supxlabel(NOTE, fontsize=6.5, color="#4d4d4d")

        result = save_figure(
            fig, OUT / STEM, preset=preset, formats=("png", "pdf"),
            meta={
                "title": "Relief analysis: illumination and slope",
                "subject": "Two-panel DEM relief: multidirectional hillshade and slope",
                "keywords": "hillshade, slope, DEM, Albers Equal Area, cividis",
                "script": __file__,
                "projection": "Albers Equal Area, central lon 5E, lat 45N, "
                              "standard parallels 43N/47N",
                "hillshade": {"azimuths_deg": [225, 270, 315, 360],
                              "altitude_deg": 45, "z_factor": HILLSHADE_Z,
                              "vertical_exaggeration": HILLSHADE_Z,
                              "note": f"visual layer; x{int(HILLSHADE_Z)} stated exaggeration"},
                "slope": {"z_factor": 1.0, "dx_m": round(dx, 1),
                          "dy_m": round(dy, 1),
                          "max_deg": round(float(slope.max()), 2),
                          "contour_30deg": "omitted: no cell reaches 30 deg"},
                "scale_bar": "approximate; Albers scale varies across the sheet",
                "data": {**data_meta, "shape": [ny, nx]},
            },
        )

    print(result["qa"]["verdict"], result["files"])


if __name__ == "__main__":
    main()
