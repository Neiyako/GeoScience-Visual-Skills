"""Bad versus corrected choices in one 2 x 2 teaching comparison.

Panels: (a) BAD bar chart: y-axis truncated at 50, rainbow category colours,
        decorative gradient plus offset "3D" shadow, and a generic "y" axis
        title with no units.
        (b) GOOD bar chart: same five values, honest zero baseline, one
        semantic qualitative palette, direct value labels and units.
        (c) BAD map: Mercator at 58-70 N with a forced non-equal aspect,
        which inflates area; rainbow continuous field, no scale bar and no
        map-level source note.
        (d) GOOD map: Albers Equal Area, scale bar, graticule labels and a
        labelled precipitation colorbar.
Data:   Synthetic only. Five fixed response-index values (a, b); deterministic
        Gaussian-bump precipitation field over the fictional gsvi.data.synth_land
        island at 0-20 E, 58-70 N (c, d).
Preset: nature (183 x 140 mm, 300 dpi). Fonts are pinned to Arial/Helvetica
        7-10 pt here because the preset's Latin fallback list starts with
        Comic Sans MS; check/cross marks fall back to DejaVu Sans and math to
        STIX, as Arial has no U+2713/U+2717 glyphs.
Output: examples/bad-practices/output/01_bad_vs_good.{png,pdf}
        plus .meta.json and .qa.json sidecars.
Run:    .venv/bin/python examples/bad-practices/01_bad_vs_good.py

The bad panels are deliberately wrong but kept legible: each violation is
named in its one-line caption and again in the companion README table.
"""
from __future__ import annotations

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))

import matplotlib

matplotlib.use("Agg")
import cartopy.crs as ccrs
import matplotlib.pyplot as plt
import numpy as np
import shapely
from matplotlib.patches import Rectangle
from scipy import ndimage

from gsvi import cartography as gc
from gsvi import style
from gsvi.data import synth_land
from gsvi.palettes import get_palette
from gsvi.presets import matplotlib_rc
from gsvi.render import save_figure

OUT = ROOT / "examples/bad-practices/output"
STEM = OUT / "01_bad_vs_good"
PRESET = "nature"
INK = "#1a1a1a"
MUTED = "#4d4d4d"
BAD = "#b5483a"   # preset highlight red
GOOD = "#2f7d4f"
EXTENT = (0.0, 20.0, 58.0, 70.0)
VMIN, VMAX = 0.0, 2500.0
COLOR_TICKS = [0, 500, 1000, 1500, 2000, 2500]

SITES = ["Site 1", "Site 2", "Site 3", "Site 4", "Site 5"]
VALUES = np.array([58.0, 61.0, 60.0, 66.0, 72.0])
# Journal font stack, pinned here rather than inherited: nature.yaml lists
# "Comic Sans MS" first, so on machines that have it the whole figure renders
# in Comic Sans. DejaVu Sans is the last-resort face and covers the tick/cross
# glyphs Arial lacks.
JOURNAL_FONTS = ["Arial", "Helvetica", "DejaVu Sans"]
FONT_RC = {"font.family": JOURNAL_FONTS, "font.sans-serif": JOURNAL_FONTS}
# Layout rect leaves an outer band for the shared title and provenance line
# while keeping >= 2 mm of white between the canvas edge and any ink.
LAYOUT_RECT = (0.05, 0.06, 0.90, 0.87)


def precip_field(lon, lat):
    """Deterministic positive synthetic precipitation-like field (mm yr-1)."""
    lon2d, lat2d = np.meshgrid(lon, lat)
    wet = 1900 * np.exp(-(((lon2d - 8.5) / 3.8) ** 2 + ((lat2d - 65.0) / 3.0) ** 2))
    plume = 850 * np.exp(-(((lon2d - 14.0) / 4.2) ** 2 + ((lat2d - 61.0) / 3.0) ** 2))
    dry = -700 * np.exp(-(((lon2d - 3.0) / 2.8) ** 2 + ((lat2d - 61.5) / 2.6) ** 2))
    band = 500 * np.exp(-((lat2d - 63.5) / 1.0) ** 2) * np.exp(-((lon2d - 9.0) / 7.0) ** 2)
    rng = np.random.default_rng(11)
    noise = ndimage.gaussian_filter(rng.normal(size=lon2d.shape), sigma=6) * 250
    return np.clip(wet + plume + dry + band + noise + 300, 40, None)


def header(fig, cell, letter, is_good, caption):
    """Panel letter, verdict marker and caption anchored to a subplot cell.

    Figure coordinates keep the two rows aligned: the right column's header
    starts at the cell's left edge, not at an aspect-constrained map's edge.
    """
    y = cell.y1 + 0.5 / 140.0  # 0.5 mm above the cell top
    fig.text(cell.x0 - 1.0 / 183.0, y, letter, ha="right", va="bottom",
             fontsize=10, fontweight="bold", color=INK)
    fig.text(cell.x0 + 5.0 / 183.0, y, "✓" if is_good else "✗", ha="right",
             va="bottom", fontsize=12.5 if is_good else 10.5,
             fontweight="bold", color=GOOD if is_good else BAD)
    fig.text(cell.x0 + 8.0 / 183.0, y, caption, ha="left", va="bottom",
             fontsize=7.2, fontweight="normal", color=INK)


def bad_bars(ax):
    x = np.arange(len(VALUES))
    width = 0.62
    jet = plt.get_cmap("jet")
    colors = [jet(v) for v in np.linspace(0.06, 0.94, len(VALUES))]
    for xi, value, color in zip(x, VALUES, colors):
        # Offset dark rectangle fakes a cast shadow; the gradient body fakes
        # depth. Both are decoration on unordered categories.
        ax.add_patch(Rectangle((xi - width / 2 + 0.07, 0.0), width, value,
                               facecolor="#1a1a1a", alpha=0.18, edgecolor="none",
                               zorder=2))
        rgb = np.asarray(color[:3])
        start = 1.0 - 0.55 * (1.0 - rgb)
        grad = np.linspace(start, rgb, 256).reshape(-1, 1, 3)
        ax.imshow(grad, extent=[xi - width / 2, xi + width / 2, 0, value],
                  origin="lower", aspect="auto", interpolation="bicubic", zorder=3)
        ax.add_patch(Rectangle((xi - width / 2, 0), width, value, facecolor="none",
                               edgecolor="white", linewidth=0.5, zorder=3.2))
    ax.set_xlim(-0.6, len(VALUES) - 0.4)
    ax.set_ylim(50, 78)  # truncated: zero baseline is hidden
    ax.set_xticks(x, SITES, fontsize=7)
    ax.set_yticks([50, 55, 60, 65, 70, 75])
    ax.set_xlabel("Site", labelpad=1.0)
    ax.set_ylabel("y")  # generic letter, no variable name and no units
    # Broken-axis mark and callout: placed between the '50' and '55' tick
    # labels so the slash never touches either numeral.
    for dy in (0.0, 0.022):
        ax.plot([-0.045, 0.045], [0.058 + dy, 0.103 + dy], transform=ax.transAxes,
                color=INK, linewidth=1.0, clip_on=False, zorder=6)
    ax.text(0.015, 0.95, "axis starts at 50", transform=ax.transAxes,
            ha="left", va="top", fontsize=7, color=BAD,
            bbox={"facecolor": "white", "edgecolor": "none", "alpha": 0.85, "pad": 1.2},
            zorder=7)


def good_bars(ax):
    x = np.arange(len(VALUES))
    colors = list(get_palette("okabe-ito").colors[: len(VALUES)])
    ax.bar(x, VALUES, width=0.62, color=colors, edgecolor="white",
           linewidth=0.5, zorder=2)
    for xi, value in zip(x, VALUES):
        ax.text(xi, value + 1.2, f"{value:.0f}", ha="center", va="bottom",
                fontsize=7, color=INK)
    ax.set_xlim(-0.6, len(VALUES) - 0.4)
    ax.set_ylim(0, 80)  # honest zero baseline
    ax.set_xticks(x, SITES, fontsize=7)
    ax.set_yticks([0, 20, 40, 60, 80])
    ax.set_xlabel("Site", labelpad=1.0)
    ax.set_ylabel("Response (index points)")


def draw_map(ax, lon2d, lat2d, field_land, land, map_cfg, cmap):
    ax.set_facecolor(map_cfg["water"])
    ax.add_geometries([land], ccrs.PlateCarree(), facecolor=map_cfg["land"],
                      edgecolor="none", zorder=1)
    mesh = ax.pcolormesh(lon2d, lat2d, field_land, transform=ccrs.PlateCarree(),
                         cmap=cmap, shading="auto", vmin=VMIN, vmax=VMAX, zorder=2)
    ax.add_geometries([land], ccrs.PlateCarree(), facecolor="none",
                      edgecolor=map_cfg["boundary"], linewidth=0.5, zorder=3)
    ax.spines["geo"].set_linewidth(0.6)
    ax.spines["geo"].set_edgecolor(INK)
    return mesh


def main() -> dict:
    """Render inside the pinned journal font stack, then save and QA."""
    with plt.rc_context(FONT_RC):
        return _render()


def _render() -> dict:
    land = synth_land(extent=EXTENT, seed=31)
    lon = np.linspace(EXTENT[0], EXTENT[1], 220)
    lat = np.linspace(EXTENT[2], EXTENT[3], 220)
    lon2d, lat2d = np.meshgrid(lon, lat)
    field = precip_field(lon, lat)
    inside = shapely.contains_xy(land, lon2d, lat2d)
    field_land = np.ma.masked_where(~inside, field)
    map_cfg = {"land": "#f2efe9", "water": "#dce8ee", "boundary": "#9a9a9a"}
    cmap_good = plt.get_cmap("gsvi_gsvi-monsoon")

    fig = plt.figure(figsize=(183 / 25.4, 140 / 25.4))
    # Reserve a top band for the one shared title and a bottom band for the
    # one provenance line; captions live above each panel as its subtitle.
    # The inset rect keeps all ink clear of the canvas edge by >2 mm.
    fig.get_layout_engine().set(rect=LAYOUT_RECT)
    gs = fig.add_gridspec(2, 2, hspace=0.26)
    ax_a = fig.add_subplot(gs[0, 0])
    ax_b = fig.add_subplot(gs[0, 1])
    ax_c = fig.add_subplot(gs[1, 0], projection=ccrs.Mercator(central_longitude=10))
    ax_d = fig.add_subplot(gs[1, 1], projection=ccrs.AlbersEqualArea(
        central_longitude=10, central_latitude=64, standard_parallels=(60, 68)))

    # (a) BAD bars ---------------------------------------------------------
    bad_bars(ax_a)
    # (b) GOOD bars --------------------------------------------------------
    good_bars(ax_b)

    # (c) BAD map: Mercator at high latitude, rainbow, no furniture --------
    ax_c.set_extent(EXTENT, crs=ccrs.PlateCarree())
    ax_c.set_aspect("auto")  # fill the cell: aspect distortion on top of Mercator
    mesh_bad = draw_map(ax_c, lon2d, lat2d, field_land, land, map_cfg,
                        plt.get_cmap("jet"))
    style.add_colorbar(fig, mesh_bad, ax_c, preset=PRESET,
                       label="Rainfall", ticks=COLOR_TICKS,
                       orientation="horizontal", fraction=0.06, pad=0.07,
                       aspect=28, shrink=0.95)

    # (d) GOOD map: equal area with scale bar, graticule and colorbar ------
    ax_d.set_extent(EXTENT, crs=ccrs.PlateCarree())
    mesh = draw_map(ax_d, lon2d, lat2d, field_land, land, map_cfg, cmap_good)
    gl = style.style_geoaxes(ax_d, preset=PRESET, xlocs=range(0, 21, 5),
                             ylocs=range(58, 71, 3), linewidth=0.35,
                             alpha=0.65, rotate_labels=False)
    gl.top_labels = False
    gl.right_labels = False
    gc.scale_bar(ax_d, length_km=200, location=(0.06, 0.06), preset=PRESET)
    cb_d = style.add_colorbar(fig, mesh, ax_d, preset=PRESET,
                              label=r"Precipitation (mm yr$^{-1}$)",
                              ticks=COLOR_TICKS, orientation="horizontal",
                              fraction=0.06, pad=0.07, aspect=28, shrink=0.55)

    fig.suptitle("Bad practice versus corrected choice: axes, colour and projection",
                 y=0.975, va="top",
                 fontsize=10, fontweight="bold", color=INK)
    fig.text(0.5, 0.022,
             "Synthetic teaching example: fixed response indices and a synthetic "
             "precipitation field over a fictional island; not observations. "
             "Preset: nature, 183 × 140 mm.",
             ha="center", va="bottom", fontsize=7, color=MUTED)

    # Settle the aspect-constrained d map, then align its horizontal colorbar
    # to the map frame and place all four headers on their subplot cells.
    fig.canvas.draw()
    fig.set_layout_engine("none")  # freeze the solved layout for the final save
    pos_d = ax_d.get_position()
    cax_box = cb_d.ax.get_position()
    cb_d.ax.set_position([pos_d.x0 - 5.0 / 2161, cax_box.y0,
                          pos_d.width + 10.0 / 2161, cax_box.height])
    # Constrained layout moves the axes themselves, not the gridspec slots;
    # read the settled axes positions so each header sits at its cell edge.
    pa, pb, pc = (ax.get_position() for ax in (ax_a, ax_b, ax_c))
    from matplotlib.transforms import Bbox
    cells = {
        "a": pa, "b": pb, "c": pc,
        "d": Bbox.from_extents(pb.x0, pos_d.y0, pb.x1, pc.y1),
    }
    header(fig, cells["a"], "a", False,
           "Truncated axis + rainbow 3D bars + 'y' label")
    header(fig, cells["b"], "b", True,
           "Zero baseline + one palette + values + units")
    header(fig, cells["c"], "c", False,
           "Mercator area + stretched aspect + rainbow + no scale")
    header(fig, cells["d"], "d", True,
           "Equal-area + scale bar + labelled key with units")

    return save_figure(
        fig,
        STEM,
        preset=PRESET,
        formats=("png", "pdf"),
        meta={
            "title": "Bad practice versus corrected choice",
            "subject": "2x2 teaching comparison: truncated axes, rainbow colour, "
                       "Mercator area distortion versus corrected choices",
            "keywords": "bad practice, truncated axis, rainbow, Mercator, equal area, teaching",
            "script": str(Path(__file__).resolve()),
            "data": {
                "synthetic": True,
                "generators": ["fixed response indices", "precip_field(seed=11)",
                               "synth_land(seed=31)"],
                "extent": list(EXTENT),
                "note": "Fictional geography; synthetic field; not observations.",
            },
            "projection": {
                "bad": "Mercator (ellipsoidal), central longitude 10 E, 58-70 N",
                "good": "Albers Equal Area, central longitude 10 E, "
                        "central latitude 64 N, standard parallels 60/68 N",
            },
        },
    )


if __name__ == "__main__":
    with plt.rc_context(matplotlib_rc(PRESET)):
        result = main()
    report = result["qa"]
    print("QA verdict:", report["verdict"], report["counts"])
    for item in result["files"]:
        print("wrote", item)
    for row in report["checks"]:
        if row["status"] != "pass":
            print(row["status"].upper(), row["id"], "-", row["message"])
