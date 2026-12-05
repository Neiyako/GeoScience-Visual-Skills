"""Terrain derivatives: slope and aspect, a four-panel analysis.

Chart      : 2 x 2 terrain derivatives. (a) slope in degrees on a sequential
             palette; (b) aspect with the cyclic "twilight" palette, its
             colorbar ticked N / E / S / W / N; (c) slope histogram with the
             median marked; (d) 16-bin aspect rose, north at top, clockwise.
Data       : gsvi.data.synth_dem(shape=(500, 500), seed=7) - deterministic
             synthetic terrain (metres), extent 2-8 E, 42-48 N. Fictional.
Projection : Albers Equal Area (central lon 5 E, lat 45 N, standard parallels
             43 N / 47 N) for panels (a) and (b), from a PlateCarree grid.
             No north arrow: meridians converge away from 5 E, so the sheet is
             not north-up across its width; the graticule carries orientation.
             Panel (d) is a non-geographic polar rose with north at the top.
Preset     : terrain (183 x 150 mm), one preset for every panel.
Outputs    : examples/terrain/output/02_slope_aspect.{png,pdf} plus
             .qa.json and .meta.json sidecars.
Run        : .venv/bin/python examples/terrain/02_slope_aspect.py

Derivation: dx/dy come from terrain.grid_spacing_m (about 946 m x 1330 m at
45 N), so slope is physical (z-factor 1). Aspect is the downslope compass
direction; cells flatter than 0.01 degree are treated as undefined and shown
as neutral grey. Synthetic data - fictional geography.
"""
from pathlib import Path
import sys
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
from gsvi.terrain import grid_spacing_m, slope_aspect

OUT = ROOT / "examples/terrain/output"
STEM = "02_slope_aspect"
NOTE = "Synthetic data — fictional geography"
INK = "#1a1a1a"


def _scale_bar_with_backing(ax, preset):
    """Scale bar plus a translucent plate so it reads over the raster."""
    bar = gc.scale_bar(ax, length_km=None, location=(0.06, 0.055),
                       height=0.012, segments=4, preset=preset)
    pad = 0.012
    ax.add_patch(Rectangle(
        (bar["x0"] - pad, 0.042), bar["fraction"] + 2 * pad, 0.062,
        transform=ax.transAxes, facecolor="white", edgecolor="none",
        alpha=0.82, zorder=19, clip_on=False,
    ))
    return bar


def main() -> None:
    elev, extent, data_meta = synth_dem(shape=(500, 500))
    lon0, lon1, lat0, lat1 = extent
    ny, nx = elev.shape
    dx, dy = grid_spacing_m(extent, elev.shape)
    lon = np.linspace(lon0, lon1, nx)
    lat = np.linspace(lat0, lat1, ny)

    slope, aspect = slope_aspect(elev, dx=dx, dy=dy, z_factor=1.0)

    preset = load_preset("terrain")
    raw = dict(preset.raw)
    raw["figure"] = {**raw["figure"], "width_mm": 183, "height_mm": 150}
    preset = replace(preset, raw=raw)

    proj = ccrs.AlbersEqualArea(
        central_longitude=5.0, central_latitude=45.0,
        standard_parallels=(43.0, 47.0),
    )
    grid_kw = dict(xlocs=[2, 4, 6, 8], ylocs=[42, 44, 46, 48],
                   linewidth=0.3, color="#b7b2a8", linestyle="--", alpha=0.6)

    with plt.rc_context(matplotlib_rc(preset)):
        fig = plt.figure(figsize=(183 / 25.4, 150 / 25.4))
        gs = fig.add_gridspec(2, 2, height_ratios=(1.05, 1.0))
        ax_a = fig.add_subplot(gs[0, 0], projection=proj)
        ax_b = fig.add_subplot(gs[0, 1], projection=proj)
        ax_c = fig.add_subplot(gs[1, 0])
        ax_d = fig.add_subplot(gs[1, 1], projection="polar")

        for ax in (ax_a, ax_b):
            ax.set_extent([lon0, lon1, lat0, lat1], crs=ccrs.PlateCarree())
            ax.set_facecolor("#ffffff")

        # (a) physical slope, sequential magnitude, round upper bound.
        vmax = float(np.ceil(slope.max()))
        mesh_a = ax_a.pcolormesh(
            lon, lat, slope, transform=ccrs.PlateCarree(), shading="auto",
            cmap=to_cmap("cividis"), vmin=0.0, vmax=vmax,
            rasterized=True, zorder=3,
        )
        gl_a = ax_a.gridlines(draw_labels=True, **grid_kw)
        gl_a.top_labels = False
        gl_a.right_labels = False
        gl_a.rotate_labels = False
        _scale_bar_with_backing(ax_a, preset)

        # (b) aspect as a cyclic field; flat cells get a neutral grey so they
        # cannot be mistaken for the pale north colour of the cyclic ramp.
        cmap_asp = to_cmap("twilight").copy()
        cmap_asp.set_bad("#b9b2a4")
        aspect_masked = np.ma.masked_invalid(aspect)
        mesh_b = ax_b.pcolormesh(
            lon, lat, aspect_masked, transform=ccrs.PlateCarree(),
            shading="auto", cmap=cmap_asp, vmin=0.0, vmax=360.0,
            rasterized=True, zorder=3,
        )
        gl_b = ax_b.gridlines(draw_labels=True, **grid_kw)
        gl_b.top_labels = False
        gl_b.right_labels = False
        gl_b.left_labels = False
        gl_b.rotate_labels = False
        _scale_bar_with_backing(ax_b, preset)
        ax_b.text(0.03, 0.965, "grey = flat (no aspect)",
                  transform=ax_b.transAxes, ha="left", va="top",
                  fontsize=6.5, color="#4d4d4d",
                  bbox=dict(facecolor="white", edgecolor="none", alpha=0.8,
                            pad=1.2), zorder=21)

        # Colorbars: different variables, so one each.
        cbar_a = fig.colorbar(mesh_a, ax=ax_a, fraction=0.046, aspect=18,
                              shrink=0.92, pad=0.02)
        cbar_a.set_ticks(np.arange(0, vmax + 1, 3))
        cbar_a.set_label("Slope (°)")

        cbar_b = fig.colorbar(mesh_b, ax=ax_b, fraction=0.046, aspect=18,
                              shrink=0.92, pad=0.02)
        cbar_b.set_ticks([0, 90, 180, 270, 360])
        cbar_b.set_ticklabels(["N", "E", "S", "W", "N"])
        cbar_b.set_label("Aspect (compass)")

        # (c) slope distribution; percent of cells, median marked.
        edges = np.arange(0.0, vmax + 0.5, 0.5)
        counts, _ = np.histogram(slope.ravel(), bins=edges)
        pct = 100.0 * counts / counts.sum()
        centres = 0.5 * (edges[:-1] + edges[1:])
        ax_c.bar(centres, pct, width=0.46, color=to_cmap("cividis")(0.50),
                 edgecolor="#ffffff", linewidth=0.3, zorder=3)
        med = float(np.median(slope))
        ax_c.axvline(med, color=INK, lw=0.8, ls="--", zorder=4)
        ax_c.text(0.97, 0.95, f"median {med:.1f}°", transform=ax_c.transAxes,
                  ha="right", va="top", fontsize=6.5, color=INK,
                  bbox=dict(facecolor="white", edgecolor="none", alpha=0.8,
                            pad=1.0))
        ax_c.set_xlim(0, vmax)
        ax_c.set_xlabel("Slope (°)")
        ax_c.set_ylabel("Cells (%)")
        ax_c.grid(axis="y", color="#e6e6e6", lw=0.4)

        # (d) aspect rose: 16 bins, clockwise from north at the top.
        valid = aspect[~np.isnan(aspect)]
        bin_edges = np.arange(0.0, 360.0 + 22.5, 22.5)
        rose, _ = np.histogram(valid, bins=bin_edges)
        rose_pct = 100.0 * rose / rose.sum()
        theta = np.deg2rad(bin_edges[:-1] + 11.25)
        ax_d.set_theta_zero_location("N")
        ax_d.set_theta_direction(-1)
        ax_d.bar(theta, rose_pct, width=np.deg2rad(22.5), bottom=0,
                 color=[to_cmap("twilight")((e % 360) / 360)
                        for e in (bin_edges[:-1] + 11.25)],
                 edgecolor="#5c5c5c", linewidth=0.25, zorder=3)
        ax_d.set_thetagrids([0, 90, 180, 270], ["N", "E", "S", "W"])
        rose_max = float(np.ceil(rose_pct.max()))
        rmax = max(5.0, 5.0 * np.ceil(rose_max / 5.0))
        ax_d.set_ylim(0, rmax)
        # Ring values live in the footnote: radial tick labels over bars at
        # 5.5 pt were both unreadable and below the 6 pt house minimum.
        ax_d.set_yticks([rmax / 2, rmax])
        ax_d.set_yticklabels([])
        ax_d.grid(color="#d9d9d9", lw=0.3)
        ax_d.tick_params(pad=1.0)
        ax_d.text(0.5, -0.14, f"rings = {rmax / 2:g}% / {rmax:g}% of cells",
                  transform=ax_d.transAxes, ha="center", va="top",
                  fontsize=6.2, color="#4d4d4d")

        for ax, letter in ((ax_a, "a"), (ax_b, "b"),
                           (ax_c, "c"), (ax_d, "d")):
            ax.text(-0.10, 1.02, letter, transform=ax.transAxes, ha="left",
                    va="bottom", fontsize=raw["font"]["panel_size"],
                    fontweight="bold", zorder=25)

        fig.suptitle("Terrain derivatives: slope and aspect",
                     fontsize=raw["font"]["title_size"], fontweight="bold")
        fig.supxlabel(NOTE, fontsize=6.5, color="#4d4d4d")

        result = save_figure(
            fig, OUT / STEM, preset=preset, formats=("png", "pdf"),
            meta={
                "title": "Terrain derivatives: slope and aspect",
                "subject": "Slope, aspect, slope histogram and aspect rose",
                "keywords": "slope, aspect, DEM, Albers Equal Area, twilight, "
                            "cividis, aspect rose",
                "script": __file__,
                "projection": "Albers Equal Area, central lon 5E, lat 45N, "
                              "standard parallels 43N/47N; rose is polar, not "
                              "geographic",
                "derivatives": {
                    "z_factor": 1.0,
                    "dx_m": round(dx, 1),
                    "dy_m": round(dy, 1),
                    "aspect_undefined_below_slope_deg": 0.01,
                    "undefined_cells": int(np.isnan(aspect).sum()),
                    "slope_median_deg": round(med, 2),
                    "slope_max_deg": round(float(slope.max()), 2),
                },
                "scale_bar": "approximate; Albers scale varies across the sheet",
                "data": {**data_meta, "shape": [ny, nx]},
            },
        )

    print(result["qa"]["verdict"], result["files"])


if __name__ == "__main__":
    main()
