"""Study-area map with a synthetic locator inset.

Chart      : provincial study-area map of a fictional island, with a red
             study-area box [3, 7, 43, 47], direct province labels, a
             locator inset built from the same synthetic land polygon.
Data       : gsvi.data.synthetic_geography() (seed 31) -- synthetic data,
             fictional geography; no real place names, no network access.
Projection : ccrs.AlbersEqualArea(central_longitude=5, central_latitude=45,
             standard_parallels=(40, 50)), main extent [-0.8, 10.8, 39.2, 50.8];
             inset in Plate Carree at [-2, 12, 38, 52].
Preset     : cartography (183 x 120 mm), two-column plate: compact map on
             the left, locator and sector key on the right. Qualitative
             subset journal-earth[0, 2, 3, 6, 8] for the five province
             fills; measured CONDITIONAL_PASS (greyscale dL*=1.2),
             mitigated by direct labels on every province.
Outputs    : examples/cartography/output/08_inset_locator.{png,pdf}
             plus .qa.json and .meta.json sidecars.
Run        : .venv/bin/python examples/cartography/08_inset_locator.py
"""
from __future__ import annotations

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
from matplotlib.patches import Patch

from gsvi.cartography import (
    add_locator_inset,
    north_arrow,
    scale_bar,
    study_area_box,
)
from gsvi.data import synthetic_geography
from gsvi.palettes import subset_palette
from gsvi.presets import load_preset, matplotlib_rc
from gsvi.render import save_figure

PRESET = "cartography"
STEM = ROOT / "examples/cartography/output/08_inset_locator"
PROJECTION = ccrs.AlbersEqualArea(
    central_longitude=5, central_latitude=45, standard_parallels=(40, 50)
)
EXTENT = (-0.8, 10.8, 39.2, 50.8)
STUDY = (3.0, 7.0, 43.0, 47.0)
SUBSET = [0, 2, 3, 6, 8]
# The representative point of Sector B sits on the 3E study-box edge; move
# that one direct label east so the red frame line cannot cut through it.
LABEL_OVERRIDES = {"Sector B": (4.15, 43.8)}


def main() -> None:
    geo = synthetic_geography()
    land = geo["land"]
    provinces = geo["provinces"]
    colors = list(subset_palette("journal-earth", SUBSET).colors)
    if len(colors) != len(provinces):
        raise RuntimeError(
            f"palette subset has {len(colors)} colours for {len(provinces)} provinces"
        )

    preset = load_preset(PRESET)
    map_cfg = preset.raw["map"]
    ink = preset.raw["ink"]["primary"]
    muted = preset.raw["ink"].get("secondary", "#4d4d4d")
    tick_pt = preset.raw["font"]["tick_size"]

    rc = matplotlib_rc(preset)
    # The cartography preset lists Comic Sans ahead of Times New Roman, and
    # gsvi.fonts resolves the chain to the first available face. Pin the
    # intended serif for this plate so on-page text and the embedded PDF
    # fonts match the design system.
    serif_chain = ["Times New Roman", "DejaVu Serif"]
    rc["font.family"] = serif_chain
    rc["font.serif"] = serif_chain

    with plt.rc_context(rc):
        fig = plt.figure(figsize=(183 / 25.4, 120 / 25.4))
        fig.set_layout_engine("none")
        # The Albers frame is about 73 x 94 mm (aspect 0.78). Match the axes
        # box to that aspect so the map fills the left column. savefig.bbox
        # is "standard", so the right column is deliberate space for the
        # locator and the sector key, not a margin removed by a tight save.
        ax = fig.add_axes([0.062, 0.12, 0.40, 0.78], projection=PROJECTION)
        ax.set_extent(EXTENT, crs=ccrs.PlateCarree())
        ax.set_facecolor(map_cfg["water"])

        # Layer stack: land -> provinces -> crisp coast outline -> box.
        ax.add_geometries(
            [land], crs=ccrs.PlateCarree(), facecolor=map_cfg["land"],
            edgecolor=map_cfg["boundary"], linewidth=0.7, zorder=1,
        )
        for province, color in zip(provinces, colors):
            ax.add_geometries(
                [province["geometry"]], crs=ccrs.PlateCarree(),
                facecolor=color, edgecolor="#5f5f5f", linewidth=0.35,
                zorder=2,
            )
        ax.add_geometries(
            [land], crs=ccrs.PlateCarree(), facecolor="none",
            edgecolor=map_cfg["boundary"], linewidth=0.9, zorder=3,
        )

        # Graticule subordinate to the fills; labels bottom and left only.
        gl = ax.gridlines(
            crs=ccrs.PlateCarree(), draw_labels=True,
            xlocs=np.arange(0, 11, 2), ylocs=np.arange(40, 51, 2),
            color=map_cfg["graticule"], linewidth=0.35, linestyle="-",
            alpha=0.8, zorder=4,
        )
        gl.top_labels = False
        gl.right_labels = False
        gl.rotate_labels = False
        gl.xformatter = LongitudeFormatter(zero_direction_label=False,
                                           dateline_direction_label=False)
        gl.yformatter = LatitudeFormatter()
        gl.xlabel_style = {"size": tick_pt, "color": muted}
        gl.ylabel_style = {"size": tick_pt, "color": muted}

        for province in provinces:
            if province["name"] in LABEL_OVERRIDES:
                x, y = LABEL_OVERRIDES[province["name"]]
            else:
                point = province["geometry"].representative_point()
                x, y = point.x, point.y
            ax.text(
                x, y, province["name"],
                transform=ccrs.PlateCarree(), ha="center", va="center",
                fontsize=7.5, color=ink, zorder=6,
                path_effects=[pe.withStroke(linewidth=2.0, foreground="white")],
            )

        study_box = study_area_box(ax, STUDY, preset=preset)
        study_box.set_path_effects(
            [pe.withStroke(linewidth=2.6, foreground="white")]
        )
        ax.text(
            (STUDY[0] + STUDY[1]) / 2, STUDY[3] + 0.25, "Study area",
            transform=ccrs.PlateCarree(), ha="center", va="bottom",
            fontsize=7.5, color=map_cfg["highlight"], zorder=7,
            path_effects=[pe.withStroke(linewidth=2.0, foreground="white")],
        )

        # Explicit 200 km: the Albers frame is wider than the centreline, so
        # the helper's frame-derived default would overstate the ground width.
        bar = scale_bar(
            ax, length_km=200, preset=preset, location=(0.66, 0.055),
            label=False,
        )
        # The 8E meridian runs through the scale label; a white backing keeps
        # the text legible where the graticule crosses it.
        ax.text(
            bar["x0"] + bar["fraction"] / 2, bar["y0"] + 0.012 + 0.006,
            "200 km", transform=ax.transAxes, ha="center", va="bottom",
            fontsize=tick_pt, color=ink, zorder=21,
            bbox={"facecolor": "white", "edgecolor": "none", "alpha": 1.0,
                  "pad": 1.2},
        )
        # Albers meridians converge by ~3.9 degrees at the arrow location
        # (10.5E, 48.5N); tilt the arrow toward local true north.
        north_arrow(ax, preset=preset, location=(0.90, 0.80),
                    rotation_deg=3.9)

        # The sector key sits directly under the locator and shares its left
        # and right edges, so the right column reads as one block.
        handles = [
            Patch(facecolor=color, edgecolor="#5f5f5f", linewidth=0.35)
            for color in colors
        ]
        handles.append(Patch(facecolor="none", edgecolor=map_cfg["highlight"],
                             linewidth=0.9))
        fig.legend(
            handles,
            [province["name"] for province in provinces] + ["Study area"],
            loc="upper left", bbox_to_anchor=(0.655, 0.44, 0.29, 0.0),
            mode="expand", ncol=2, frameon=False,
            fontsize=preset.raw["font"]["legend_size"],
            title="Sectors and study area",
            title_fontsize=preset.raw["font"]["legend_size"],
            handlelength=1.4, handleheight=1.0, borderaxespad=0.0,
            columnspacing=1.2, labelspacing=0.45,
        )

        fig.suptitle(
            "Study area and locator", x=0.5, y=0.965,
            fontsize=preset.raw["font"]["title_size"], fontweight="bold",
        )
        fig.text(
            0.5, 0.032,
            "Synthetic data — fictional geography  ·  Main map: Albers "
            "Equal Area  ·  Locator inset: Plate Carree",
            ha="center", va="bottom", fontsize=6.5, color=muted,
        )
        fig.text(
            0.655, 0.28, "Projection / CRS",
            ha="left", va="top", fontsize=7, fontweight="bold", color=ink,
        )
        fig.text(
            0.655, 0.245,
            "Main map: Albers Equal Area (WGS 84)\n"
            "central meridian 5°E, parallels 40°/50°N\n"
            "Locator inset: Plate Carree (unprojected)\n"
            "Data: synthetic geography (seed 31)",
            ha="left", va="top", fontsize=6.5, color=muted, linespacing=1.45,
        )

        # Reserve a square slot for the locator; the hidden anchor only
        # supplies its position, so a synthetic land branch is used (no
        # Natural Earth request).
        anchor = fig.add_axes([0.655, 0.47, 0.29, 0.44], frameon=False)
        anchor.set_visible(False)
        iax = add_locator_inset(
            fig, anchor,
            study_extent=STUDY,
            extent=[-2, 12, 38, 52],
            loc="lower left",
            width=1.0,
            height=1.0,
            pad=0.0,
            land_geometry=land,
            preset=PRESET,
        )
        iax.set_title("Locator", fontsize=6.5, color=ink, pad=2.5)

        result = save_figure(
            fig, STEM, preset=preset, formats=("png", "pdf"),
            meta={
                "title": "Study area and locator",
                "subject": "Study-area map with a synthetic locator inset",
                "keywords": "study area, locator inset, provinces, Albers, "
                            "synthetic geography",
                "script": __file__,
                "data": {
                    **geo["meta"],
                    "projection": "AlbersEqualArea(5, 45, parallels=(40, 50))",
                    "extent": list(EXTENT),
                    "study_extent": list(STUDY),
                    "inset_extent": [-2, 12, 38, 52],
                    "palette_subset": f"journal-earth{SUBSET}",
                    "palette_verdict": "CONDITIONAL_PASS (greyscale dL*=1.2; "
                                       "direct labels mitigate)",
                },
            },
        )

    print(result["qa"]["verdict"], result["files"])


if __name__ == "__main__":
    main()
