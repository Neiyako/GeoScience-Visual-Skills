"""Hypsometric relief map with a transect profile inset (fictional island).

Chart     : hypsometric tint blended with a multidirectional hillshade, computed
            contour interval, graticule, scale bar, north arrow, "Elevation (m)"
            colorbar, line A-B and an inset A-B elevation profile.
Data      : gsvi.data.synth_dem(shape=(560, 560), extent=(2, 8, 42, 48), seed=7),
            metres on a lon/lat grid. No real place is represented.
Projection: Cartopy Albers Equal Area (WGS84), central lon 5 E, lat 45 N,
            standard parallels 42.5/47.5 N; north-up at the central meridian.
Preset    : terrain (gsvi-hypsometric); 140 x 168 mm portrait to keep the
            6 x 6 degree sheet's equal projected aspect.
Outputs   : examples/terrain/output/01_relief_map.{png,pdf} (+ QA/meta sidecars).
Run       : .venv/bin/python examples/terrain/01_relief_map.py

Lighting: hillshade from true metre spacing with a stated z-factor of 2.0
(illumination only), azimuths 225/270/315/360 at 45 deg, 2-98 percentile
contrast stretch, multiply blend alpha 0.45. Elevations stay true metres.
Profile: the A-B inset states its measured vertical exaggeration (VE) in the
panel and in the metadata; the map itself is not vertically exaggerated.
White areas inside the neatline are outside the projected raster, not sea.
Synthetic data - fictional geography.
"""
from __future__ import annotations

import sys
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
    terrain_profile,
)

PRESET = "terrain"
OUT = ROOT / "examples/terrain/output"
STEM = OUT / "01_relief_map"
TITLE = "Synthetic terrain - relief and hypsometry"
PROVENANCE = "Synthetic data — fictional geography"
TRANSECT = ((3.0, 43.0), (7.0, 47.0))
Z_FACTOR = 2.0


def _contrast_stretch(shade: np.ndarray, low: float = 2.0, high: float = 98.0) -> np.ndarray:
    """Percentile stretch of the hillshade only; the DEM is untouched."""
    lo, hi = np.percentile(shade, [low, high])
    return np.clip((shade - lo) / max(float(hi - lo), 1e-9), 0.0, 1.0)


def _plate(ax, xy, width, height, alpha: float = 0.72) -> None:
    """Translucent white plate so dark furniture stays legible on relief."""
    ax.add_patch(
        Rectangle(
            xy, width, height, transform=ax.transAxes, facecolor="white",
            edgecolor="none", alpha=alpha, zorder=19, clip_on=False,
        )
    )


def _vertical_exaggeration(ax, fig) -> float:
    """VE from the settled inset box; x is km and y is m, so x is scaled to m."""
    fig.canvas.draw()
    box = ax.get_window_extent(fig.canvas.get_renderer())
    x_span_m = (ax.get_xlim()[1] - ax.get_xlim()[0]) * 1000.0
    y_span_m = ax.get_ylim()[1] - ax.get_ylim()[0]
    return (box.height / y_span_m) / (box.width / x_span_m)


def main() -> dict:
    elevation, extent, data_meta = synth_dem(
        shape=(560, 560), extent=(2.0, 8.0, 42.0, 48.0))
    lon0, lon1, lat0, lat1 = extent
    ny, nx = elevation.shape
    lon = np.linspace(lon0, lon1, nx)
    lat = np.linspace(lat0, lat1, ny)

    dx, dy = grid_spacing_m(extent, elevation.shape)
    shade = hillshade(
        elevation, dx=dx, dy=dy, azimuth=315.0, altitude=45.0,
        z_factor=Z_FACTOR, multidirectional=True,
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

    profile = terrain_profile(
        elevation, extent, start=TRANSECT[0], end=TRANSECT[1], n=300
    )

    projection = ccrs.AlbersEqualArea(
        central_longitude=5.0, central_latitude=45.0,
        standard_parallels=(42.5, 47.5))

    with plt.rc_context(matplotlib_rc(PRESET)):
        # Fixed margins: the preset enables constrained layout, which would
        # override subplots_adjust and move the inset after VE is measured.
        plt.rcParams["figure.constrained_layout.use"] = False
        fig, ax = plt.subplots(figsize=(140 / 25.4, 168 / 25.4),
                               subplot_kw={"projection": projection})
        # Symmetric outer band: >=2 mm of white outside every text column and
        # room for a two-line provenance note below the graticule labels.
        fig.subplots_adjust(left=0.075, right=0.853, bottom=0.108, top=0.94)
        ax.set_extent(extent, crs=ccrs.PlateCarree())
        # White no-data corners outside the warped raster; not sea.
        ax.set_facecolor("#ffffff")

        ax.imshow(
            rgb, origin="lower", extent=extent, transform=ccrs.PlateCarree(),
            interpolation="bilinear", aspect="equal", zorder=3,
        )
        ax.contour(
            lon, lat, elevation, levels=levels, colors="#3a2f26",
            linewidths=0.30, alpha=0.45, transform=ccrs.PlateCarree(), zorder=4,
        )
        ax.contour(
            lon, lat, elevation, levels=index_levels, colors="#3a2f26",
            linewidths=0.55, alpha=0.65, transform=ccrs.PlateCarree(), zorder=4.1,
        )

        # Transect A-B: white casing under a dark red line, legible on relief.
        (a_lon, a_lat), (b_lon, b_lat) = TRANSECT
        ax.plot([a_lon, b_lon], [a_lat, b_lat], transform=ccrs.PlateCarree(),
                color="white", linewidth=2.8, solid_capstyle="round", zorder=10)
        ax.plot([a_lon, b_lon], [a_lat, b_lat], transform=ccrs.PlateCarree(),
                color="#8c2f27", linewidth=1.4, solid_capstyle="round", zorder=11)
        geo = ccrs.PlateCarree()._as_mpl_transform(ax)
        for label, xy, offset in (
            ("A", TRANSECT[0], (-9, -10)),
            ("B", TRANSECT[1], (9, -11)),
        ):
            ax.annotate(
                label, xy=xy, xycoords=geo, xytext=offset,
                textcoords="offset points", ha="center", va="center",
                fontsize=9, fontweight="bold", color="#8c2f27", zorder=15,
                bbox={"facecolor": "white", "edgecolor": "none", "alpha": 0.85,
                      "pad": 1.4},
            )

        # Fixed colorbar axes (does not steal map width); its rotated label
        # keeps ~3 mm from the right canvas edge.
        cax = fig.add_axes([0.868, 0.245, 0.024, 0.550])
        cbar = fig.colorbar(ScalarMappable(norm=norm, cmap=cmap), cax=cax)
        cbar.set_label("Elevation (m)", fontsize=8.5, labelpad=1.5)
        cbar.set_ticks(np.arange(1000.0, 7001.0, 1000.0))
        cbar.ax.tick_params(length=2.5, labelsize=7)

        grid = ax.gridlines(
            draw_labels=True, xlocs=range(2, 9, 2), ylocs=range(42, 49, 2),
            linewidth=0.3, color="#b7b2a8", linestyle=(0, (2, 2)),
            alpha=0.6, zorder=5,
        )
        grid.top_labels = False
        grid.right_labels = False
        grid.rotate_labels = False
        grid.xlabel_style = {"size": 7, "color": "#4d4d4d"}
        grid.ylabel_style = {"size": 7, "color": "#4d4d4d"}

        bar = scale_bar(ax, location=(0.055, 0.050), height=0.011, segments=4,
                        preset=PRESET)
        _plate(ax, (bar["x0"] - 0.012, 0.038), bar["fraction"] + 0.024, 0.060)
        _plate(ax, (0.872, 0.848), 0.080, 0.115)
        north_arrow(ax, location=(0.912, 0.862), size=0.048, preset=PRESET)

        # Profile inset, upper-left: the A-B line runs to the upper-right, so
        # this corner is clear of it. An opaque plate carries the panel, its
        # ticks, axis labels and title, and the panel sits far enough right
        # that no label crosses the map's left neatline.
        ax.add_patch(
            Rectangle((0.002, 0.665), 0.535, 0.305, transform=ax.transAxes,
                      facecolor="white", edgecolor="none", alpha=1.0, zorder=18)
        )
        pax = ax.inset_axes([0.105, 0.750, 0.395, 0.182])
        pax.set_zorder(30)  # inset is a child artist; keep it above the plate
        pax.set_facecolor("white")
        pax.fill_between(profile["distance_km"], profile["elevation"],
                         color="#e5d3ad", alpha=0.9, linewidth=0, zorder=1)
        pax.plot(profile["distance_km"], profile["elevation"],
                 color="#5a3e2b", linewidth=0.9, zorder=2)
        pax.set_xlim(0.0, float(profile["distance_km"][-1]))
        prof_top = np.ceil(profile["elevation"].max() / 1000.0) * 1000.0
        pax.set_ylim(0.0, prof_top)
        pax.yaxis.set_major_locator(plt.MaxNLocator(3))
        pax.set_xlabel("Distance (km)", fontsize=7, labelpad=1.0)
        pax.set_ylabel("Elevation (m)", fontsize=7, labelpad=1.0)
        pax.set_title("Transect A-B", fontsize=7.5, fontweight="bold", pad=2.0)
        pax.tick_params(labelsize=6, length=2.0, width=0.5, pad=1.5)
        pax.grid(axis="y", color="#d9d2c5", linewidth=0.35, linestyle="-",
                 alpha=0.8)
        pax.set_axisbelow(True)
        for spine in pax.spines.values():
            spine.set_visible(True)
            spine.set_linewidth(0.8)
            spine.set_edgecolor("#1a1a1a")

        # Measured vertical exaggeration of the settled inset (x in km, y in m).
        ve = _vertical_exaggeration(pax, fig)
        pax.text(
            0.985, 0.955, f"VE ≈ {ve:.0f}×", transform=pax.transAxes,
            ha="right", va="top", fontsize=6.5, color="#4a4a4a", zorder=6,
            bbox={"facecolor": "white", "edgecolor": "none", "alpha": 0.85,
                  "pad": 1.2},
        )

        # The graticule suppresses labels on the extent edges; add the 42/48 N
        # labels explicitly so the full latitude range is readable.
        edge_transform = ccrs.PlateCarree()._as_mpl_transform(ax)
        for lat_edge, inset in ((42.0, 0.28), (48.0, -0.28)):
            ax.annotate(
                f"{lat_edge:.0f}°N",
                xy=(lon0, lat_edge + inset), xycoords=edge_transform,
                xytext=(-4, 0), textcoords="offset points", ha="right",
                va="center", fontsize=7, color="#4d4d4d", zorder=19.5,
                annotation_clip=False,
            )

        ax.set_title(TITLE)

        # Both footer lines share the figure rc so the plate has one font.
        fig.text(
            0.5, 0.056,
            f"{PROVENANCE}  ·  Albers Equal Area (WGS84; central meridian 5°E, "
            "parallels 42.5/47.5°N)",
            ha="center", va="bottom", fontsize=6.5, color="#4d4d4d",
        )
        fig.text(
            0.5, 0.035,
            f"Multidirectional hillshade, z = {Z_FACTOR:g} (lighting only)  ·  "
            "Contours every 1000 m, index contours 2000 m",
            ha="center", va="bottom", fontsize=6.5, color="#4d4d4d",
        )
        fig.text(
            0.5, 0.014,
            "White inside the neatline = outside the projected raster (not sea)",
            ha="center", va="bottom", fontsize=6.5, color="#4d4d4d",
        )

        result = save_figure(
            fig, STEM, preset=PRESET, formats=("png", "pdf"),
            meta={
                "title": TITLE,
                "subject": "Hypsometric tint, hillshade and A-B profile of a synthetic DEM",
                "keywords": "hypsometric, hillshade, contours, transect, profile, terrain",
                "projection": "Albers Equal Area (WGS84): central lon 5E, lat 45N, "
                              "standard parallels 42.5/47.5N; north-up at the central meridian",
                "hillshade": {"multidirectional": True, "azimuths_deg": [225, 270, 315, 360],
                              "altitude_deg": 45, "z_factor": Z_FACTOR,
                              "note": "lighting only; elevations remain true metres",
                              "contrast_stretch": "2-98 percentile",
                              "blend": "multiply", "blend_alpha": 0.45},
                "contour_interval_m": interval,
                "transect": {"start": list(TRANSECT[0]), "end": list(TRANSECT[1]),
                             "length_km": round(float(profile["distance_km"][-1]), 1),
                             "max_elevation_m": round(float(profile["elevation"].max()), 1),
                             "vertical_exaggeration": round(float(ve), 1),
                             "vertical_exaggeration_note":
                                 "profile inset; x axis in km, y axis in m"},
                "scale_bar": "approximate at the central latitude",
                "data": {**data_meta, "shape": [ny, nx], "extent": [lon0, lon1, lat0, lat1],
                         "units": "m", "provenance": PROVENANCE},
                "script": str(Path(__file__)),
            },
        )
        plt.close(fig)
    return result


if __name__ == "__main__":
    out = main()
    print("wrote:", ", ".join(out["files"]))
    print("QA:", out["qa"]["verdict"], out["qa"]["counts"])
