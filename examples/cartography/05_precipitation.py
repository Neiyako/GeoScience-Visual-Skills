"""Thematic annual-precipitation map of the fictional synthetic island.

Chart:      annual precipitation raster with 500-2000 mm isohyets, station dots
            and full map furniture (graticule, scale bar, north arrow, colorbar).
Data:       gsvi.data.synthetic_geography() and synth_precip_field(shape=(220, 220));
            the field is masked to the land polygon with shapely.contains_xy.
Projection: Albers Equal Area, central longitude 5 E, central latitude 45 N,
            standard parallels 41.7 N / 48.3 N (Cartopy GeoAxes).
Preset:     cartography; sequential palette gsvi-monsoon.
Output:     examples/cartography/output/05_precipitation.{png,pdf}
            plus .meta.json and .qa.json sidecars.
Run:        .venv/bin/python examples/cartography/05_precipitation.py

Synthetic data - fictional geography; synthetic climatology, not observations.
"""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))

import matplotlib

matplotlib.use("Agg")
import cartopy.crs as ccrs
import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import numpy as np
import shapely

from gsvi import cartography as gc
from gsvi import fonts, style
from gsvi.data import synth_precip_field, synthetic_geography
from gsvi.palettes import to_cmap
from gsvi.presets import load_preset, matplotlib_rc
from gsvi.render import save_figure

OUT = ROOT / "examples/cartography/output"
PRESET = "cartography"
LEVELS = [500, 1000, 1500, 2000]

geo = synthetic_geography()
land = geo["land"]
stations = geo["stations"]
lon, lat, precip, field_meta = synth_precip_field(shape=(220, 220))

# Mask the gridded field to the island; everything offshore becomes transparent
# and shows the preset water fill. contains_xy excludes the coastline itself.
lon2d, lat2d = np.meshgrid(lon, lat)
inside = shapely.contains_xy(land, lon2d, lat2d)
precip_land = np.ma.masked_where(~inside, precip)

projection = ccrs.AlbersEqualArea(
    central_longitude=5.0,
    central_latitude=45.0,
    standard_parallels=(41.7, 48.3),
)

map_cfg = load_preset(PRESET).raw["map"]
precip_cmap = to_cmap("gsvi-monsoon")
ink = "#1a1a1a"

# The cartography brief calls for a Times serif, but design-presets/
# cartography.yaml still lists Comic Sans MS first in its Latin chain, which
# matplotlib_rc() resolves verbatim. That preset file is owned elsewhere in
# this repair, so pin the serif chain for this figure instead of inheriting
# the accidental face, and refuse to render if it is unavailable. STIX Two
# Text is left out on purpose: the installed face has no bold weight and
# matplotlib mis-selects it for bold text (findfont warning, weight 400).
SERIF_CHAIN = ["Times New Roman", "DejaVu Serif"]
if not fonts.font_available(SERIF_CHAIN[0]):
    raise RuntimeError(
        f"{SERIF_CHAIN[0]} is not installed; refusing to render in a fallback face"
    )
rc = matplotlib_rc(PRESET)
rc["font.family"] = SERIF_CHAIN
rc["font.serif"] = SERIF_CHAIN

with plt.rc_context(rc):
    fig = plt.figure(figsize=(183 / 25.4, 120 / 25.4))
    ax = fig.add_subplot(1, 1, 1, projection=projection)
    ax.set_extent([-3.0, 13.0, 39.5, 50.5], crs=ccrs.PlateCarree())

    # Layer stack: ocean -> land -> thematic raster -> isohyets -> coast ->
    # stations -> graticule -> furniture. Boundaries stay subordinate to data.
    ax.add_geometries(
        [land], ccrs.PlateCarree(), facecolor=map_cfg["land"],
        edgecolor="none", zorder=1,
    )

    mesh = ax.pcolormesh(
        lon2d, lat2d, precip_land, transform=ccrs.PlateCarree(),
        cmap=precip_cmap, shading="auto", vmin=0, vmax=2200, zorder=2,
    )

    # Two-pass isohyets: a pale halo keeps the thin dark line legible over both
    # the light and the dark end of the sequential ramp.
    ax.contour(
        lon2d, lat2d, precip_land, levels=LEVELS, transform=ccrs.PlateCarree(),
        colors="white", linewidths=1.3, alpha=0.75, zorder=3,
    )
    iso = ax.contour(
        lon2d, lat2d, precip_land, levels=LEVELS, transform=ccrs.PlateCarree(),
        colors=ink, linewidths=0.55, zorder=3.1,
    )
    iso_labels = ax.clabel(
        iso, levels=LEVELS, fmt=lambda value: f"{value:.0f}",
        inline=True, inline_spacing=3, fontsize=6.5, colors=ink,
    )
    for label in iso_labels:
        label.set_path_effects([pe.withStroke(linewidth=1.6, foreground="white")])

    ax.add_geometries(
        [land], ccrs.PlateCarree(), facecolor="none",
        edgecolor=map_cfg["boundary"], linewidth=0.55, zorder=4,
    )

    ax.scatter(
        stations["lon"], stations["lat"], transform=ccrs.PlateCarree(),
        s=7, facecolor=map_cfg["highlight"], edgecolor="white",
        linewidth=0.35, zorder=5, label="Station",
    )

    gl = style.style_geoaxes(
        ax, preset=PRESET, xlocs=range(-2, 13, 2), ylocs=range(40, 51, 2),
        linewidth=0.35, alpha=0.7, zorder=4.2, rotate_labels=False,
    )
    gl.top_labels = False
    gl.right_labels = False

    style.add_colorbar(
        fig, mesh, ax, preset=PRESET,
        label=r"Precipitation (mm yr$^{-1}$)",
        ticks=[0, 500, 1000, 1500, 2000],
    )

    # The central meridian is vertical in this Albers sheet, so the arrow is
    # placed on it (top centre) rather than in a corner where convergence grows.
    gc.scale_bar(ax, length_km=250, location=(0.06, 0.05), preset=PRESET)
    gc.north_arrow(ax, location=(0.50, 0.88), preset=PRESET)

    ax.legend(
        loc="lower right", frameon=False, fontsize=7,
        handletextpad=0.3, borderpad=0.35, labelspacing=0.2,
        markerscale=1.4,
    )
    ax.set_title("Synthetic annual precipitation", pad=4)
    fig.supxlabel(
        "Synthetic climatology; not observations - fictional geography",
        fontsize=6.5, color="#4d4d4d",
    )

    result = save_figure(
        fig,
        OUT / "05_precipitation",
        preset=PRESET,
        formats=("png", "pdf"),
        meta={
            "title": "Synthetic annual precipitation",
            "subject": "Thematic precipitation map, Albers Equal Area",
            "keywords": "precipitation, isohyet, stations, thematic map, Albers",
            "script": __file__,
            "data": {
                "synthetic": True,
                "generator": "synth_precip_field",
                "seed": field_meta["seed"],
                "shape": [220, 220],
                "units": field_meta["units"],
                "mask": "shapely.contains_xy(land)",
                "note": "Synthetic climatology; not observations",
            },
            "projection": "Albers Equal Area, central lon 5E, lat 45N, SP 41.7/48.3N",
        },
    )

# Font guard because the shared QA does not assert the typeface: confirm the
# embedded PDF fonts are the pinned Times serif rather than a silent fallback.
qa_checks = (result["qa"] or {}).get("checks", [])
font_row = next(
    (c for c in qa_checks if c["id"] == "output.pdf_fonts_present"), {}
)
embedded = [
    f["base_font"] for f in font_row.get("evidence", {}).get("fonts", [])
]
if not any("Times" in name for name in embedded) or any(
    "Comic" in name for name in embedded
):
    raise RuntimeError(f"unexpected embedded fonts: {embedded}")

print("QA verdict:", result["qa"]["verdict"] if result["qa"] else "NOT_RUN")
for item in result["files"]:
    print("wrote", item)
