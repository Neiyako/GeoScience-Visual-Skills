"""Hypsometric shaded relief of synthetic terrain (fictional island).

Chart     : elevation tint blended with a multidirectional hillshade, thin
            dark contours at the interval from contour_interval(z,
            target_lines=10) (here 1000 m; index contours every 2000 m), a
            graticule, scale bar, north arrow and a labelled elevation
            colorbar.
Data      : synthetic; ``gsvi.data.synth_dem(shape=(520, 520),
            extent=(2, 8, 42, 48), seed=7)`` in metres, lon/lat degrees. No
            real place is represented.
Projection: Cartopy Albers Equal Area, central longitude 5 E, central
            latitude 45 N, standard parallels 42.5/47.5 N (WGS84).
Preset    : terrain tokens (fonts, ink, gsvi-hypsometric); 140 x 168 mm
            portrait canvas, because a 6 x 6 degree map at 45 N is taller
            than wide and must keep an equal projected aspect.
Outputs   : examples/cartography/output/03_dem.png / .pdf (+ .meta.json and
            .qa.json sidecars).
Run       : ``.venv/bin/python examples/cartography/03_dem.py`` from the
            project root.

Lighting is enhanced: the hillshade uses true metre spacing from
``grid_spacing_m`` and a z-factor of 2.0 (2x vertical exaggeration for
illumination only), with a 2-98 percentile contrast stretch. Elevations,
contours and the colorbar remain true metres. The hillshade is
multidirectional (azimuths 225/270/315/360, altitude 45) so no single light
direction hides ridges parallel to it, then blended into the tint with
alpha=0.45 in multiply mode. Albers convergence across the 2-8 E sheet is
about +/-2 degrees, so the north arrow is drawn upright and the graticule
carries the orientation check.
"""
from __future__ import annotations

import sys
import math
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
from matplotlib.path import Path as MplPath

from gsvi.cartography import north_arrow, scale_bar
from gsvi.data import synth_dem
from gsvi.palettes import to_cmap
from gsvi.presets import matplotlib_rc
from gsvi.render import save_figure
from gsvi.terrain import (
    blend_hillshade,
    contour_interval,
    grid_spacing_m,
    hillshade,
    hypsometric_tint,
)

PRESET = "terrain"
OUT = ROOT / "examples/cartography/output"
STEM = OUT / "03_dem"
TITLE = "Synthetic terrain - elevation and relief"
PROVENANCE = "Synthetic DEM; not a real place"


def _contrast_stretch(shade: np.ndarray, low: float = 2.0, high: float = 98.0) -> np.ndarray:
    """Stretch hillshade to [0, 1] without touching the elevation data."""
    lo, hi = np.percentile(shade, [low, high])
    return np.clip((shade - lo) / max(float(hi - lo), 1e-9), 0.0, 1.0)


def _backdrop(ax, xy, width, height):
    """Translucent plate so dark furniture stays legible over relief."""
    ax.add_patch(
        Rectangle(
            xy, width, height, transform=ax.transAxes, facecolor="white",
            edgecolor="none", alpha=0.68, zorder=19, clip_on=False,
        )
    )


def main() -> dict:
    elevation, extent, data_meta = synth_dem(
        shape=(520, 520), extent=(2, 8, 42, 48)
    )
    ny, nx = elevation.shape
    lon0, lon1, lat0, lat1 = extent
    lon = np.linspace(lon0, lon1, nx)
    lat = np.linspace(lat0, lat1, ny)

    # True metre spacing per axis; z-factor 2.0 is stated lighting enhancement.
    dx, dy = grid_spacing_m(extent, elevation.shape)
    shade = hillshade(
        elevation, dx=dx, dy=dy, azimuth=315.0, altitude=45.0,
        z_factor=2.0, multidirectional=True,
    )
    shade = _contrast_stretch(shade)

    tint = hypsometric_tint(elevation, cmap="gsvi-hypsometric")
    rgb = blend_hillshade(tint, shade, alpha=0.45, mode="multiply")

    interval = contour_interval(elevation, target_lines=10)
    levels = np.arange(
        np.ceil(elevation.min() / interval) * interval,
        elevation.max() + interval * 0.5,
        interval,
    )
    index_levels = levels[np.isclose(levels % (2.0 * interval), 0.0)]

    norm = Normalize(vmin=float(elevation.min()), vmax=float(elevation.max()))
    cmap = to_cmap("gsvi-hypsometric")

    projection = ccrs.AlbersEqualArea(
        central_longitude=5.0,
        central_latitude=45.0,
        standard_parallels=(42.5, 47.5),
    )

    with plt.rc_context(matplotlib_rc(PRESET)):
        fig, ax = plt.subplots(
            figsize=(140 / 25.4, 168 / 25.4),
            subplot_kw={"projection": projection},
        )
        # Leave room for the left-hand latitude labels: the canvas-level
        # renderer clips any Gridliner label that runs past x=0.
        engine = fig.get_layout_engine()
        if engine is not None:
            engine.set(rect=(0.06, 0.01, 0.93, 0.99))
        ax.set_extent(extent, crs=ccrs.PlateCarree())
        # White, not preset water: the slivers outside the warped raster are
        # no-data corners, not sea, and must not read as coastline.
        ax.set_facecolor("#ffffff")

        # Clip the GeoAxes to the projected footprint of the raster. The
        # rectangular bounds of a lon/lat extent are wider than the warped
        # graticule rectangle, which exposed white no-data wedges at the left
        # and right of the frame; the footprint neatline removes them.
        n_edge = 256
        lons_e = np.linspace(lon0, lon1, n_edge)
        lats_e = np.linspace(lat0, lat1, n_edge)
        edge_lon = np.concatenate(
            [lons_e, np.full(n_edge, lon1), lons_e[::-1],
             np.full(n_edge, lon0), lons_e[:1]]
        )
        edge_lat = np.concatenate(
            [np.full(n_edge, lat0), lats_e, np.full(n_edge, lat1),
             lats_e[::-1], lats_e[:1]]
        )
        footprint = projection.transform_points(
            ccrs.PlateCarree(), edge_lon, edge_lat
        )
        ax.set_boundary(
            MplPath(np.column_stack([footprint[:, 0], footprint[:, 1]])),
            transform=ax.transData,
        )

        # Replicate the outermost row/column outwards so the warped image
        # covers the footprint boundary without an anti-aliased white seam;
        # the two-pixel pad lies outside the reported data extent.
        dlon = (lon1 - lon0) / max(nx - 1, 1)
        dlat = (lat1 - lat0) / max(ny - 1, 1)
        pad_px = 2
        rgb_pad = np.pad(
            rgb, ((pad_px, pad_px), (pad_px, pad_px), (0, 0)), mode="edge"
        )
        ax.imshow(
            rgb_pad, origin="lower",
            extent=(
                lon0 - pad_px * dlon, lon1 + pad_px * dlon,
                lat0 - pad_px * dlat, lat1 + pad_px * dlat,
            ),
            transform=ccrs.PlateCarree(),
            interpolation="bilinear", aspect="equal", zorder=3,
        )
        ax.contour(
            lon, lat, elevation, levels=levels, colors="#3a2f26",
            linewidths=0.35, alpha=0.55, transform=ccrs.PlateCarree(), zorder=4,
        )
        ax.contour(
            lon, lat, elevation, levels=index_levels, colors="#3a2f26",
            linewidths=0.60, alpha=0.70, transform=ccrs.PlateCarree(), zorder=4.1,
        )

        cbar = fig.colorbar(
            ScalarMappable(norm=norm, cmap=cmap), ax=ax,
            fraction=0.045, aspect=22, shrink=0.90, pad=0.02,
        )
        cbar.set_label("Elevation (m)")
        cbar.set_ticks(np.arange(1000.0, 7001.0, 1000.0))
        cbar.ax.tick_params(length=2.5)

        grid = ax.gridlines(
            draw_labels=True, xlocs=(3, 5, 7), ylocs=(43, 45, 47),
            linewidth=0.3, color="#b7b2a8", linestyle=(0, (2, 2)),
            alpha=0.6, zorder=5,
        )
        grid.top_labels = False
        grid.right_labels = False
        grid.rotate_labels = False  # horizontal degree labels read better
        grid.xlabel_style = {"size": 7, "color": "#4d4d4d"}
        grid.ylabel_style = {"size": 7, "color": "#4d4d4d"}
        # Gridliner itself defaults to zorder 2 (only its child collections
        # take the zorder kwarg), so raise the container above the raster.
        grid.set_zorder(6)

        bar = scale_bar(ax, location=(0.055, 0.050), height=0.011, segments=4,
                        preset=PRESET)
        _backdrop(ax, (bar["x0"] - 0.012, 0.038), bar["fraction"] + 0.024, 0.060)
        _backdrop(ax, (0.855, 0.826), 0.080, 0.118)
        north_arrow(ax, location=(0.895, 0.842), size=0.050, preset=PRESET)

        ax.text(
            0.055, 0.135,
            "Synthetic DEM; not a real place\n"
            "Albers Equal Area (5°E, 42.5°/47.5°N); WGS 84\n"
            f"Contours {interval:g} m (index {2 * interval:g} m)\n"
            "Hillshade 2× VE, multidirectional",
            transform=ax.transAxes,
            ha="left", va="bottom", fontsize=6.5, color="#4d4d4d", zorder=25,
            linespacing=1.35,
            bbox={"facecolor": "white", "edgecolor": "none", "alpha": 0.75,
                  "pad": 1.0},
        )
        ax.set_title(TITLE, pad=8)

        result = save_figure(
            fig, STEM, preset=PRESET, formats=("png", "pdf"),
            meta={
                "title": TITLE,
                "subject": "Hypsometric tint and multidirectional hillshade of a synthetic DEM",
                "keywords": "hypsometric, hillshade, contours, synthetic DEM, Albers Equal Area, terrain",
                "projection": (
                    "Albers Equal Area (WGS84): central lon 5E, central lat 45N, "
                    "standard parallels 42.5/47.5N"
                ),
                "hillshade": {
                    "multidirectional": True,
                    "azimuths_deg": [225, 270, 315, 360],
                    "altitude_deg": 45,
                    "z_factor": 2.0,
                    "contrast_stretch": "2-98 percentile",
                    "blend": "multiply",
                    "blend_alpha": 0.45,
                },
                "contour_interval_m": interval,
                "canvas_mm": [140, 168],
                "scale_bar": (
                    "approximate at the central latitude; Albers conic scale "
                    "varies across the sheet and the helper's ground width uses "
                    "the lon/lat bounding box"
                ),
                "data": {
                    **data_meta,
                    "extent": [lon0, lon1, lat0, lat1],
                    "units": "m",
                    "provenance": PROVENANCE,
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
