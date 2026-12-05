"""Terrain profiles and vertical exaggeration.

Chart      : 1 x 2 plate. (a) hypsometric tint + multidirectional hillshade of
             a synthetic DEM with transects A-B and C-D, lettered endpoints, a
             scale bar, north arrow, graticule, elevation colorbar and a
             synthetic-land locator inset. (b) both elevation profiles in one
             axes, distance (km) vs elevation (m), legend and measured VE.
Data       : gsvi.data.synth_dem(shape=(520, 520), seed=7), metres, extent
             2-8 E / 42-48 N; distances are haversine km from
             gsvi.terrain.terrain_profile. Fictional geography, no network.
Projection : Albers Equal Area (WGS84), central lon 5 E, lat 45 N, standard
             parallels 42.5/47.5 N; source grid and transects in Plate Carree.
             North-up at the central meridian, so the north arrow is valid.
Preset     : terrain (183 x 100 mm).
Outputs    : examples/terrain/output/03_profiles.{png,pdf} + .qa.json and
             .meta.json sidecars.
Run        : .venv/bin/python examples/terrain/03_profiles.py

Vertical exaggeration is measured after layout as (screen height / elevation
span in m) / (screen width / distance span in m), with km converted to m. It is
printed in panel (b), repeated in the caption line and stored in the metadata:
about 55x on this canvas. The map is not vertically exaggerated; its hillshade
uses only a stated x3 lighting z-factor. Synthetic data — fictional geography.
"""
from __future__ import annotations

import sys
from copy import deepcopy
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))

import matplotlib

matplotlib.use("Agg")

import cartopy.crs as ccrs
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.cm import ScalarMappable
from matplotlib.colors import Normalize
from matplotlib.patches import Rectangle

from gsvi import cartography as gc
from gsvi.data import synth_dem, synthetic_geography
from gsvi.palettes import to_cmap
from gsvi.presets import load_preset, matplotlib_rc
from gsvi.render import save_figure
from gsvi.terrain import (blend_hillshade, grid_spacing_m, hillshade,
                          hypsometric_tint, terrain_profile)

PRESET = "terrain"
OUT = ROOT / "examples/terrain/output"
STEM = OUT / "03_profiles"
TITLE = "Terrain profiles and vertical exaggeration"
NOTE = "Synthetic data — fictional geography"
Z_FACTOR = 3.0  # hillshade lighting exaggeration only, not the profile VE
ROUTES = (
    {"id": "A–B", "start": (3.0, 45.0), "end": (6.0, 45.0),
     "color": "#1f4e79", "label": "A–B (west–east)"},
    {"id": "C–D", "start": (4.0, 43.0), "end": (4.0, 47.0),
     "color": "#b5483a", "label": "C–D (south–north)"},
)


def _contrast_stretch(shade, low=2.0, high=98.0):
    lo, hi = np.percentile(shade, [low, high])
    return np.clip((shade - lo) / max(float(hi - lo), 1e-9), 0.0, 1.0)


def _backdrop(ax, xy, width, height):
    """Translucent plate so dark furniture stays legible over relief."""
    ax.add_patch(Rectangle(xy, width, height, transform=ax.transAxes,
                           facecolor="white", edgecolor="none", alpha=0.82,
                           zorder=19, clip_on=False))


def _vertical_exaggeration(ax, fig):
    """VE from the settled axes box; x is km and y is m, so x is scaled to m."""
    fig.canvas.draw()
    box = ax.get_window_extent(fig.canvas.get_renderer())
    x_span_m = (ax.get_xlim()[1] - ax.get_xlim()[0]) * 1000.0
    y_span_m = ax.get_ylim()[1] - ax.get_ylim()[0]
    return (box.height / y_span_m) / (box.width / x_span_m)


def main() -> dict:
    elevation, extent, data_meta = synth_dem(shape=(520, 520))
    ny, nx = elevation.shape
    lon0, lon1, lat0, lat1 = extent
    lon, lat = np.linspace(lon0, lon1, nx), np.linspace(lat0, lat1, ny)
    dx, dy = grid_spacing_m(extent, elevation.shape)
    shade = _contrast_stretch(hillshade(elevation, dx=dx, dy=dy,
                                        z_factor=Z_FACTOR, multidirectional=True))
    rgb = blend_hillshade(hypsometric_tint(elevation, cmap="gsvi-hypsometric"),
                          shade, alpha=0.45, mode="multiply")
    profiles = [terrain_profile(elevation, extent, r["start"], r["end"], n=400)
                for r in ROUTES]

    preset = load_preset(PRESET)
    raw = deepcopy(dict(preset.raw))
    raw["figure"]["height_mm"] = 100
    preset = replace(preset, raw=raw)
    ink = raw.get("ink", {}).get("primary", "#1a1a1a")
    muted = raw.get("ink", {}).get("secondary", "#4d4d4d")
    font = raw["font"]
    projection = ccrs.AlbersEqualArea(
        central_longitude=5.0, central_latitude=45.0,
        standard_parallels=(42.5, 47.5))

    with plt.rc_context(matplotlib_rc(preset)):
        fig = plt.figure(figsize=(183 / 25.4, 100 / 25.4))
        fig.set_layout_engine("none")
        ax_map = fig.add_axes([0.045, 0.145, 0.42, 0.72], projection=projection)
        ax_prof = fig.add_axes([0.570, 0.160, 0.395, 0.690])

        # (a) relief map ----------------------------------------------------
        ax_map.set_extent(extent, crs=ccrs.PlateCarree())
        # White, not preset water: the corners outside the warped raster are
        # no-data, not sea, and must not read as coastline.
        ax_map.set_facecolor("#ffffff")
        ax_map.imshow(rgb, origin="lower", extent=extent,
                      transform=ccrs.PlateCarree(), interpolation="bilinear",
                      aspect="equal", zorder=3)
        cax = fig.add_axes([0.404, 0.22, 0.011, 0.55])
        cbar = fig.colorbar(ScalarMappable(
            norm=Normalize(elevation.min(), elevation.max()),
            cmap=to_cmap("gsvi-hypsometric")), cax=cax)
        cbar.set_label("Elevation (m)")
        cbar.set_ticks(np.arange(1000.0, 7001.0, 1000.0))
        cbar.ax.tick_params(length=2.5)

        for route in ROUTES:
            (x0, y0), (x1, y1) = route["start"], route["end"]
            ax_map.plot([x0, x1], [y0, y1], transform=ccrs.PlateCarree(),
                        color=route["color"], linewidth=1.15,
                        solid_capstyle="round", zorder=10)
            for (px, py), letter in ((route["start"], route["id"][0]),
                                     (route["end"], route["id"][-1])):
                ax_map.text(px, py, letter, transform=ccrs.PlateCarree(),
                            ha="center", va="center", fontsize=7.5,
                            fontweight="bold", color=route["color"], zorder=12,
                            bbox=dict(boxstyle="circle,pad=0.18",
                                      facecolor="white",
                                      edgecolor=route["color"], linewidth=0.7))

        grid = ax_map.gridlines(draw_labels=True, xlocs=(3, 4, 5, 6, 7),
                                ylocs=(43, 45, 47), linewidth=0.3,
                                color="#b7b2a8", linestyle=(0, (2, 2)),
                                alpha=0.65, zorder=5)
        grid.top_labels = grid.right_labels = False
        grid.rotate_labels = False
        grid.xlabel_style = grid.ylabel_style = {"size": 7, "color": muted}

        bar = gc.scale_bar(ax_map, location=(0.055, 0.052), height=0.011,
                           segments=4, preset=preset)
        _backdrop(ax_map, (bar["x0"] - 0.012, 0.040),
                  bar["fraction"] + 0.024, 0.060)
        _backdrop(ax_map, (0.878, 0.820), 0.086, 0.126)
        gc.north_arrow(ax_map, location=(0.921, 0.836), size=0.050,
                       preset=preset)

        fig.canvas.draw()
        iax = gc.add_locator_inset(
            fig, ax_map, study_extent=extent, extent=(-1.0, 11.0, 38.8, 50.2),
            loc="lower right", width=0.27, height=0.31,
            land_geometry=synthetic_geography()["land"], preset=preset)
        iax.set_title("Locator", fontsize=6.5, color=ink, pad=2.0)

        # (b) elevation profiles -------------------------------------------
        for route, profile in zip(ROUTES, profiles):
            ax_prof.plot(profile["distance_km"], profile["elevation"],
                         color=route["color"], linewidth=1.2,
                         label=route["label"], zorder=3)
        ax_prof.set(xlim=(0.0, 460.0), ylim=(0.0, 7500.0),
                    xlabel="Distance along transect (km)",
                    ylabel="Elevation (m)")
        ax_prof.set_xticks(np.arange(0.0, 500.0, 100.0))
        ax_prof.set_yticks(np.arange(0.0, 8000.0, 1000.0))
        ax_prof.set_axisbelow(True)
        ax_prof.grid(True, color="#d9d5cb", linewidth=0.35, alpha=0.55)
        ax_prof.legend(loc="upper left", frameon=True, framealpha=0.9,
                       edgecolor="none", fontsize=7.5)

        ve = _vertical_exaggeration(ax_prof, fig)
        ax_prof.text(0.975, 0.950, f"VE = {ve:.1f}×", transform=ax_prof.transAxes,
                     ha="right", va="top", fontsize=8, fontweight="bold",
                     color=ink, zorder=10,
                     bbox=dict(facecolor="white", edgecolor="none",
                               alpha=0.88, pad=2.0))
        ax_prof.text(0.975, 0.885, "vertical exaggeration",
                     transform=ax_prof.transAxes, ha="right", va="top",
                     fontsize=6.5, color=muted, zorder=10,
                     bbox=dict(facecolor="white", edgecolor="none",
                               alpha=0.88, pad=1.2))

        for ax, letter, xpos in ((ax_map, "a", -0.13), (ax_prof, "b", -0.11)):
            ax.text(xpos, 1.02, letter, transform=ax.transAxes, ha="left",
                    va="bottom", fontsize=font["panel_size"],
                    fontweight="bold", zorder=25)
        fig.suptitle(TITLE, y=0.975, fontsize=font["title_size"],
                     fontweight="bold")
        fig.text(0.5, 0.022,
                 f"Vertical exaggeration in (b): VE = {ve:.1f}×  ·  {NOTE}",
                 ha="center", va="bottom", fontsize=6.5, color=muted)

        result = save_figure(
            fig, STEM, preset=preset, formats=("png", "pdf"),
            meta={
                "title": TITLE,
                "subject": ("Hillshade map with transects A-B/C-D and both "
                            f"profiles; measured VE = {ve:.1f}x"),
                "keywords": "terrain profile, vertical exaggeration, "
                            "hillshade, DEM, Albers Equal Area",
                "script": __file__,
                "projection": ("Albers Equal Area (WGS84), central lon 5E, "
                               "lat 45N, parallels 42.5/47.5N"),
                "vertical_exaggeration": {
                    "value": round(float(ve), 1),
                    "method": ("(display height / elevation m) / "
                               "(display width / distance m), measured after layout"),
                },
                "hillshade": {"multidirectional": True, "z_factor": Z_FACTOR,
                              "note": "lighting only; map not exaggerated"},
                "transects": [
                    {"id": r["id"], "length_km": round(float(p["distance_km"][-1]), 1),
                     "min_m": round(float(p["elevation"].min()), 1),
                     "max_m": round(float(p["elevation"].max()), 1)}
                    for r, p in zip(ROUTES, profiles)],
                "data": {**data_meta, "units": "m", "provenance": NOTE},
            })
    return result


if __name__ == "__main__":
    out = main()
    print("wrote:", ", ".join(out["files"]))
    print("QA:", out["qa"]["verdict"], out["qa"]["counts"])
