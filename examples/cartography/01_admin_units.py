"""Administrative sectors of a fictional island (projected map).

Chart      : choropleth of five Voronoi provinces clipped to a synthetic
             island, direct-labelled at representative points, with a
             1-degree graticule, scale bar and north arrow.
Data       : gsvi.data.synthetic_geography() (seed 31) -- synthetic data,
             fictional geography; not a real place.
Projection : ccrs.AlbersEqualArea(central_longitude=5, central_latitude=45,
             standard_parallels=(40, 50)), extent [-0.8, 10.8, 39.2, 50.8].
Preset     : cartography (183 x 120 mm); qualitative subset
             journal-earth[0, 2, 3, 6, 8] (five province fills).
Outputs    : examples/cartography/output/01_admin_units.{png,pdf}
             plus .qa.json and .meta.json sidecars.
Run        : .venv/bin/python examples/cartography/01_admin_units.py
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))

import matplotlib

matplotlib.use("Agg")

import cartopy.crs as ccrs
import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import numpy as np
from cartopy.mpl.ticker import LatitudeFormatter, LongitudeFormatter
from shapely.ops import polylabel

from gsvi.cartography import north_arrow, scale_bar
from gsvi.data import synthetic_geography
from gsvi.palettes import subset_palette
from gsvi.presets import load_preset, matplotlib_rc
from gsvi.render import save_figure

PRESET = "cartography"
STEM = ROOT / "examples/cartography/output/01_admin_units"
PROJECTION = ccrs.AlbersEqualArea(
    central_longitude=5, central_latitude=45, standard_parallels=(40, 50)
)
EXTENT = (-0.8, 10.8, 39.2, 50.8)
SUBSET = [0, 2, 3, 6, 8]


def _true_north_rotation(ax, location):
    """Rotation parameter that makes the helper's arrow point to true north.

    Cartopy GeoAxes are not north-up away from the central meridian. The
    convergence angle is measured from the projected meridian through the
    arrow anchor; the axes-aspect correction converts it from screen degrees
    to the axes-fraction rotation used by ``north_arrow``.
    """
    x, y = location
    px, py = ax.transData.inverted().transform(ax.transAxes.transform((x, y)))
    lon, lat = ccrs.PlateCarree().transform_point(px, py, ax.projection)
    px_n, py_n = ax.projection.transform_point(
        lon, lat + 0.05, ccrs.PlateCarree()
    )
    theta = math.degrees(math.atan2(-(px_n - px), py_n - py))
    # A GeoAxes uses aspect="equal", so the projected x/y ranges give the
    # displayed width:height ratio without forcing a draw.
    x0, x1 = ax.get_xlim()
    y0, y1 = ax.get_ylim()
    return math.degrees(math.atan2(
        (y1 - y0) * math.sin(math.radians(theta)),
        (x1 - x0) * math.cos(math.radians(theta)),
    ))



def main() -> None:
    geo = synthetic_geography()
    land = geo["land"]
    provinces = geo["provinces"]
    colors = subset_palette("journal-earth", SUBSET).colors
    if len(colors) != len(provinces):
        raise RuntimeError(
            f"palette subset has {len(colors)} colours for {len(provinces)} provinces"
        )

    preset = load_preset(PRESET)
    water = preset.raw["map"]["water"]
    land_fill = preset.raw["map"]["land"]
    boundary = preset.raw["map"]["boundary"]
    graticule = preset.raw["map"]["graticule"]

    with plt.rc_context(matplotlib_rc(preset)):
        fig, ax = plt.subplots(subplot_kw={"projection": PROJECTION})
        ax.set_extent(EXTENT, crs=ccrs.PlateCarree())
        ax.set_facecolor(water)  # ocean background from the preset

        # Land base carries the coastline; provinces sit a hair above it so
        # the shared edges are not doubled.
        ax.add_geometries(
            [land], crs=ccrs.PlateCarree(), facecolor=land_fill,
            edgecolor=boundary, linewidth=0.7, zorder=1,
        )
        for province, color in zip(provinces, colors):
            ax.add_geometries(
                [province["geometry"]], crs=ccrs.PlateCarree(),
                facecolor=color, edgecolor="#3a3a3a", linewidth=0.45,
                zorder=2,
            )

        # 1-degree graticule, subordinate to the fills.
        gl = ax.gridlines(
            crs=ccrs.PlateCarree(), draw_labels=True,
            xlocs=np.arange(-1, 12, 1), ylocs=np.arange(39, 52, 1),
            color=graticule, linewidth=0.35, linestyle="-", alpha=0.8,
            zorder=3,
        )
        gl.top_labels = False
        gl.right_labels = False
        gl.rotate_labels = False  # horizontal labels read cleanly on Albers
        gl.xlabel_style = {"size": 7, "color": "#3a3a3a"}
        gl.ylabel_style = {"size": 7, "color": "#3a3a3a"}
        gl.xformatter = LongitudeFormatter()
        gl.yformatter = LatitudeFormatter()

        # Direct labels at representative points; a white halo keeps the
        # names legible across both light and mid-tone fills. Sector E is a
        # narrow east-coast wedge: its wide single-line halo used to touch the
        # C/E border and spill over the coast, so it is set on two lines at the
        # polygon's pole of inaccessibility, where the wedge is widest.
        for province in provinces:
            point = province["geometry"].representative_point()
            label = province["name"]
            fontsize = 8
            if province["name"] == "Sector E":
                point = polylabel(province["geometry"], tolerance=0.01)
                label = "Sector\nE"
                fontsize = 7.5
            ax.text(
                point.x, point.y, label,
                transform=ccrs.PlateCarree(), ha="center", va="center",
                fontsize=fontsize, color="#1a1a1a", zorder=5, linespacing=0.95,
                path_effects=[pe.withStroke(linewidth=2.2, foreground="white")],
            )

        scale_bar(
            ax, length_km=200, location=(0.06, 0.06),
            color=("#1a1a1a", "#ffffff"), preset=preset,
        )
        north_arrow(
            ax, location=(0.93, 0.84), preset=preset,
            rotation_deg=_true_north_rotation(ax, (0.93, 0.84)),
        )

        fig.suptitle(
            "Synthetic island - administrative sectors",
            fontsize=preset.raw["font"]["title_size"], y=0.981,
        )
        fig.text(
            0.5, 0.927, "Fictional geography; synthetic data",
            ha="center", va="center", fontsize=7.5,
            color=preset.raw["ink"]["secondary"],
        )

        # The near-square Albers sheet leaves wide blank margins on the
        # 183 x 120 mm canvas. Use them for map furniture instead of leaving
        # dead space: provenance on the left, projection/CRS on the right.
        muted = preset.raw["ink"].get("secondary", "#4d4d4d")
        fig.text(
            0.028, 0.60, "Data & source",
            ha="left", va="top", fontsize=7.5, fontweight="bold", color="#1a1a1a",
        )
        fig.text(
            0.028, 0.555,
            "Synthetic geography (seed 31)\n"
            "Five synthetic provinces clipped\n"
            "to a fictional island\n"
            "Not a real place",
            ha="left", va="top", fontsize=6.5, color=muted, linespacing=1.45,
        )
        fig.text(
            0.765, 0.60, "Projection / CRS",
            ha="left", va="top", fontsize=7.5, fontweight="bold", color="#1a1a1a",
        )
        fig.text(
            0.765, 0.555,
            "Albers Equal Area (WGS 84)\n"
            "Central meridian 5°E\n"
            "Standard parallels 40°N / 50°N\n"
            "Graticule 1°; scale bar 200 km",
            ha="left", va="top", fontsize=6.5, color=muted, linespacing=1.45,
        )

        # Reserve the top strip for the title/subtitle pair; the subtitle sits
        # clear of the title's descenders and of the map frame.
        engine = fig.get_layout_engine()
        if engine is not None:
            engine.set(rect=(0.01, 0.01, 0.98, 0.895))

        result = save_figure(
            fig, STEM, preset=preset, formats=("png", "pdf"),
            meta={
                "title": "Synthetic island - administrative sectors",
                "subject": "Projected administrative map of a fictional island",
                "keywords": "Albers, administrative units, provinces, graticule, "
                            "journal-earth subset",
                "script": __file__,
                "data": {
                    **geo["meta"],
                    "projection": "AlbersEqualArea(5, 45, parallels=(40, 50))",
                    "extent": list(EXTENT),
                    "palette_subset": f"journal-earth{SUBSET}",
                    "palette_verdict": "CONDITIONAL_PASS (greyscale dL*=1.16; "
                                       "direct white-halo labels mitigate)",
                },
            },
        )

    print(result["qa"]["verdict"], result["files"])


if __name__ == "__main__":
    main()
