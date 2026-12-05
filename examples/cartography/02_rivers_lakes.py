"""Hydrography and station map of a fictional island.

Chart:       land, major/minor rivers, lakes and a 40-station network whose
             markers are sized by value and coloured by category.
Data:        gsvi.data.synthetic_geography() (seed 31) — synthetic only.
Projection:  Albers Equal Area, central meridian 5°E, standard parallels 40°/50°N.
Preset:      cartography, 183 x 120 mm.
Outputs:     examples/cartography/output/02_rivers_lakes.{png,pdf}
             plus .qa.json and .meta.json sidecars.
Run:         .venv/bin/python examples/cartography/02_rivers_lakes.py
"""
from __future__ import annotations

from pathlib import Path
import math
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

from cartopy import crs as ccrs
from cartopy.mpl.gridliner import LatitudeFormatter, LongitudeFormatter

from gsvi.cartography import north_arrow, scale_bar
from gsvi.data import synthetic_geography
from gsvi.palettes import subset_palette
from gsvi.presets import load_preset, matplotlib_rc
from gsvi.render import save_figure

OUT = ROOT / "examples/cartography/output"
STEM = OUT / "02_rivers_lakes"
PRESET = "cartography"
INK = "#1a1a1a"
MUTED = "#4d4d4d"
RIVER = "#43789a"
LAKE_EDGE = "#5b8299"


def _true_north_rotation(ax, location):
    """Rotation for a true-north arrow on a non-north-up GeoAxes."""
    x, y = location
    px, py = ax.transData.inverted().transform(ax.transAxes.transform((x, y)))
    lon, lat = ccrs.PlateCarree().transform_point(px, py, ax.projection)
    px_n, py_n = ax.projection.transform_point(
        lon, lat + 0.05, ccrs.PlateCarree()
    )
    theta = math.degrees(math.atan2(-(px_n - px), py_n - py))
    x0, x1 = ax.get_xlim()
    y0, y1 = ax.get_ylim()
    return math.degrees(math.atan2(
        (y1 - y0) * math.sin(math.radians(theta)),
        (x1 - x0) * math.cos(math.radians(theta)),
    ))



def station_size(value):
    """Marker area (pt^2) as a readable function of the station value."""
    return 12.0 + 2.3 * np.asarray(value, dtype=float)


def main() -> dict:
    preset = load_preset(PRESET)
    water = preset.raw["map"]["water"]
    land_fill = preset.raw["map"]["land"]
    boundary = preset.raw["map"]["boundary"]
    graticule = preset.raw["map"]["graticule"]
    tick_pt = preset.raw["font"]["tick_size"]
    legend_pt = preset.raw["font"]["legend_size"]

    geo = synthetic_geography()
    land = geo["land"]
    rivers = geo["rivers"]
    lakes = geo["lakes"]
    stations = geo["stations"]

    projection = ccrs.AlbersEqualArea(
        central_longitude=5, central_latitude=45, standard_parallels=(40, 50)
    )

    fig = plt.figure(figsize=(183 / 25.4, 120 / 25.4))
    # Manual axes and legends: no layout engine, so the exact canvas keeps the
    # designed positions and no gridspec warning is raised at save time.
    fig.set_layout_engine("none")
    ax = fig.add_axes([0.055, 0.135, 0.47, 0.735], projection=projection)
    ax.set_facecolor(water)
    ax.set_extent((-0.8, 10.8, 39.5, 50.5), crs=ccrs.PlateCarree())

    # Land, drawn from the synthetic polygon — no Natural Earth request.
    ax.add_geometries(
        [land], crs=ccrs.PlateCarree(), facecolor=land_fill,
        edgecolor=boundary, linewidth=0.8, zorder=1,
    )

    # Rivers: width hierarchy from length, major channels drawn wider.
    max_length = max(r.length for r in rivers)
    for river in sorted(rivers, key=lambda r: r.length, reverse=True):
        ax.add_geometries(
            [river], crs=ccrs.PlateCarree(), facecolor="none",
            edgecolor=RIVER, linewidth=0.75 + 1.15 * (river.length / max_length),
            zorder=3,
        )

    # Lakes: water fill with a darker outline.
    ax.add_geometries(
        lakes, crs=ccrs.PlateCarree(), facecolor=water,
        edgecolor=LAKE_EDGE, linewidth=0.8, zorder=4,
    )

    # Stations: qualitative three-colour subset of gsvi-earth, sized by value.
    # A white halo under every marker separates near-coincident stations (the
    # Lowland/Coastal pair at ~5.6E, 46.4N would otherwise read as one dot).
    colors = list(subset_palette("gsvi-earth", [0, 1, 2]).colors)
    cat_color = {"Coastal": colors[0], "Upland": colors[1], "Lowland": colors[2]}
    for category in ("Lowland", "Upland", "Coastal"):
        sub = stations[stations["category"] == category]
        ax.scatter(
            sub["lon"], sub["lat"], s=station_size(sub["value"]) * 1.55,
            facecolor="white", edgecolor="white", linewidth=0,
            transform=ccrs.PlateCarree(), zorder=7.5,
        )
    for category in ("Lowland", "Upland", "Coastal"):
        sub = stations[stations["category"] == category]
        ax.scatter(
            sub["lon"], sub["lat"], s=station_size(sub["value"]),
            facecolor=cat_color[category], edgecolor=INK, linewidth=0.45,
            transform=ccrs.PlateCarree(), zorder=8,
        )

    # Graticule with labelled lon/lat on bottom and left only.
    gl = ax.gridlines(
        crs=ccrs.PlateCarree(), draw_labels=True,
        xlocs=np.arange(0, 11, 2), ylocs=np.arange(40, 51, 2),
        linewidth=0.35, color=graticule, zorder=2,
    )
    gl.top_labels = False
    gl.right_labels = False
    gl.rotate_labels = False
    gl.xformatter = LongitudeFormatter(zero_direction_label=False,
                                       dateline_direction_label=False)
    gl.yformatter = LatitudeFormatter()
    gl.xlabel_style = {"size": tick_pt, "color": MUTED}
    gl.ylabel_style = {"size": tick_pt, "color": MUTED}

    scale_bar(ax, preset=PRESET, location=(0.06, 0.06))
    north_arrow(
        ax, preset=PRESET, location=(0.92, 0.84),
        rotation_deg=_true_north_rotation(ax, (0.92, 0.84)),
    )

    # ---- legends, outside the map on the right -----------------------------
    hydro_handles = [
        Line2D([], [], color=RIVER, linewidth=1.9, label="Major river"),
        Line2D([], [], color=RIVER, linewidth=0.9, label="Minor river"),
        Patch(facecolor=water, edgecolor=LAKE_EDGE, linewidth=0.8, label="Lake"),
    ]
    cat_handles = [
        Line2D([], [], marker="o", linestyle="", markersize=6.2,
               markerfacecolor=cat_color[c], markeredgecolor=INK,
               markeredgewidth=0.5, label=c)
        for c in ("Lowland", "Upland", "Coastal")
    ]
    size_values = (5, 20, 35)
    size_handles = [
        Line2D([], [], marker="o", linestyle="",
               markersize=np.sqrt(station_size(v)), markerfacecolor="#8c8c8c",
               markeredgecolor=INK, markeredgewidth=0.5, label=f"{v}")
        for v in size_values
    ]

    common = dict(loc="upper left", frameon=True, framealpha=1.0,
                  facecolor="white", edgecolor=boundary, fontsize=legend_pt,
                  borderpad=0.55, labelspacing=0.42, handletextpad=0.7,
                  handlelength=1.8)
    leg_hydro = fig.legend(handles=hydro_handles, title="Hydrography",
                           bbox_to_anchor=(0.545, 0.845), **common)
    leg_hydro.get_title().set_fontsize(legend_pt)
    leg_hydro.get_title().set_fontweight("bold")

    leg_cat = fig.legend(handles=cat_handles, title="Station category",
                         bbox_to_anchor=(0.545, 0.605), **common)
    leg_cat.get_title().set_fontsize(legend_pt)
    leg_cat.get_title().set_fontweight("bold")

    leg_size = fig.legend(handles=size_handles, title="Station value (a.u.)",
                          bbox_to_anchor=(0.545, 0.365), **common)
    leg_size.get_title().set_fontsize(legend_pt)
    leg_size.get_title().set_fontweight("bold")

    # The right 28.7% of the canvas is deliberately free of data; fill it with
    # the projection/CRS and provenance notes instead of leaving it blank.
    muted = MUTED
    fig.text(
        0.735, 0.80, "Projection / CRS",
        ha="left", va="top", fontsize=7.5, fontweight="bold", color=INK,
    )
    fig.text(
        0.735, 0.755,
        "Albers Equal Area (WGS 84)\n"
        "Central meridian 5°E\n"
        "Standard parallels 40°N / 50°N\n"
        "Extent 0.8°W–10.8°E, 39.5°N–50.5°N",
        ha="left", va="top", fontsize=6.5, color=muted, linespacing=1.45,
    )
    fig.text(
        0.735, 0.60, "Data & source",
        ha="left", va="top", fontsize=7.5, fontweight="bold", color=INK,
    )
    fig.text(
        0.735, 0.555,
        "Synthetic geography (seed 31)\n"
        "Rivers, lakes and 40 stations\n"
        "Station categories are synthetic\n"
        "attributes unrelated to location\n"
        "Graticule 2°; scale bar 250 km",
        ha="left", va="top", fontsize=6.5, color=muted, linespacing=1.45,
    )

    # With the note column filling the right margin, map + legends + notes
    # span the canvas almost symmetrically; centre the title and footer on
    # the canvas itself (the previous content-block centre sat ~7% left).
    content_x = 0.5

    fig.suptitle("Synthetic river network and stations", fontsize=11,
                 fontweight="bold", color=INK, y=0.965, x=content_x)
    fig.text(content_x, 0.022,
             "Synthetic data — fictional geography  ·  Albers Equal Area "
             "(WGS 84; 5°E, 40°/50°N)",
             ha="center", va="bottom", fontsize=6.5, color=MUTED)
    fig.text(content_x, 0.047,
             "Station categories are synthetic attributes, unrelated to "
             "geographic position.",
             ha="center", va="bottom", fontsize=6.5, color=MUTED)

    return save_figure(
        fig,
        STEM,
        preset=PRESET,
        formats=("png", "pdf"),
        meta={
            "title": "Synthetic river network and stations",
            "subject": "Hydrography and station network on a fictional island",
            "keywords": "hydrography, rivers, lakes, stations, Albers, synthetic",
            "script": str(Path(__file__).resolve()),
            "projection": "Albers Equal Area (central meridian 5E, "
                          "standard parallels 40N/50N)",
            "figure_mm_actual": {"width": 183, "height": 120},
            "palette_subset_used": {"gsvi-earth": [0, 1, 2]},
            "data": {
                "synthetic": True,
                "generators": ["synthetic_geography(seed=31)"],
            },
        },
    )


if __name__ == "__main__":
    with plt.rc_context(matplotlib_rc(PRESET)):
        result = main()
    report = result["qa"]
    print(report["verdict"], report["counts"])
    for row in report["checks"]:
        if row["status"] != "pass":
            print(row["status"].upper(), row["id"], "-", row["message"])
