"""Regional comparison of synthetic precipitation over a fictional island.

Chart:      2 x 2 quadrant comparison (NW / NE / SW / SE) of one annual
            precipitation field, masked to the synthetic land; identical
            vmin/vmax and palette in every panel, one shared horizontal
            colorbar, a scale bar per panel (the ground width differs by
            latitude band), one north arrow and labelled graticules.
Data:       gsvi.data.synthetic_geography(seed=31) and
            gsvi.data.synth_precip_field(shape=(220, 220), seed=11);
            the field is masked to the island with shapely.contains_xy.
Projection: Plate Carree (equirectangular; Cartopy GeoAxes), north-up in every
            panel. The 5 x 5 degree quadrants are equal-sized frames for pattern
            comparison, not area measurement; each scale bar is computed from
            the true ground width at that panel's central latitude.
Preset:     cartography (183 x 150 mm), sequential palette gsvi-monsoon.
Output:     examples/cartography/output/07_multi_region.{png,pdf}
            plus .meta.json and .qa.json sidecars.
Run:        .venv/bin/python examples/cartography/07_multi_region.py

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
from gsvi import style
from gsvi.data import synth_precip_field, synthetic_geography
from gsvi.palettes import to_cmap
from gsvi.presets import load_preset, matplotlib_rc
from gsvi.render import save_figure

OUT = ROOT / "examples/cartography/output"
PRESET = "cartography"
EXTENT = (0.0, 10.0, 40.0, 50.0)
SHAPE = (220, 220)
VMIN, VMAX = 0.0, 2200.0
TICKS = [0, 500, 1000, 1500, 2000]

PROJ = ccrs.PlateCarree()

REGIONS = [
    ("a", "Northwest", (0.0, 5.0, 45.0, 50.0)),
    ("b", "Northeast", (5.0, 10.0, 45.0, 50.0)),
    ("c", "Southwest", (0.0, 5.0, 40.0, 45.0)),
    ("d", "Southeast", (5.0, 10.0, 40.0, 45.0)),
]


def main() -> None:
    geo = synthetic_geography(extent=EXTENT, seed=31)
    land = geo["land"]
    lon, lat, precip, field_meta = synth_precip_field(
        extent=EXTENT, shape=SHAPE, seed=11
    )

    # One field, one mask, reused by every panel: the panels differ only in
    # extent, never in data, scaling or palette.
    lon2d, lat2d = np.meshgrid(lon, lat)
    inside = shapely.contains_xy(land, lon2d, lat2d)
    precip_land = np.ma.masked_where(~inside, precip)

    preset = load_preset(PRESET)
    map_cfg = preset.raw["map"]
    ink = preset.raw["ink"]
    tick_size = float(preset.raw["font"]["tick_size"])
    cmap = to_cmap("gsvi-monsoon")

    # The shared cartography preset lists Comic Sans MS ahead of Times New
    # Roman, which would set every label in a playful face. Pin the intended
    # serif stack (Times first) for this figure without editing the shared
    # preset file.
    rc = matplotlib_rc(PRESET)
    serif_stack = [
        name for name in rc["font.family"] if "comic sans" not in name.lower()
    ]
    rc["font.family"] = serif_stack
    rc["font.serif"] = serif_stack

    with plt.rc_context(rc):
        fig, axs = plt.subplots(
            2, 2, figsize=(183 / 25.4, 150 / 25.4),
            subplot_kw={"projection": PROJ},
        )
        # A little more air between rows so row 1's longitude labels do not
        # crowd the row 2 panel titles.
        fig.get_layout_engine().set(h_pad=0.05)
        mesh = None
        for index, (letter, label, extent) in enumerate(REGIONS):
            ax = axs.flat[index]
            ax.set_extent(extent, crs=ccrs.PlateCarree())
            ax.set_facecolor(map_cfg["water"])

            # Layer order: land fill -> thematic raster -> coastline ->
            # graticule -> furniture. Boundaries stay subordinate to the data.
            ax.add_geometries(
                [land], ccrs.PlateCarree(), facecolor=map_cfg["land"],
                edgecolor="none", zorder=1,
            )
            mesh = ax.pcolormesh(
                lon2d, lat2d, precip_land, transform=ccrs.PlateCarree(),
                cmap=cmap, vmin=VMIN, vmax=VMAX, shading="auto",
                rasterized=True, zorder=2,
            )
            ax.add_geometries(
                [land], ccrs.PlateCarree(), facecolor="none",
                edgecolor=map_cfg["boundary"], linewidth=0.6, zorder=3,
            )

            lon0, lon1, lat0, lat1 = extent
            xlocs = np.arange(lon0, lon1 + 0.01, 2.5)
            ylocs = np.arange(lat0, lat1 + 0.01, 2.5)
            # Graticule lines only; labels are set as ordinary ticks so the
            # extent edges (0/5/10 E, 40/45/50 N) are labelled too.
            style.style_geoaxes(
                ax, preset=PRESET, labels=False,
                xlocs=xlocs, ylocs=ylocs,
                linewidth=0.35, alpha=0.7, zorder=4.0,
            )
            ax.set_xticks(xlocs, crs=ccrs.PlateCarree())
            ax.set_xticklabels([gc.fmt_lon(value) for value in xlocs])
            ax.set_yticks(ylocs, crs=ccrs.PlateCarree())
            ax.set_yticklabels([gc.fmt_lat(value) for value in ylocs])
            ax.tick_params(length=2.5, pad=2.0)

            # A bar on every panel: the same 100 km bar is ~8 % longer in
            # axes fraction on the northern (47.5 N) panels than on the
            # southern (42.5 N) ones, so a single shared bar labelled
            # "scale identical" would be slightly false.
            gc.scale_bar(ax, location=(0.06, 0.055), preset=PRESET)
            # White halo keeps the km label legible where the bar crosses the
            # dark end of the sequential ramp (panel b).
            for text in ax.texts:
                if "km" in text.get_text():
                    text.set_path_effects(
                        [pe.withStroke(linewidth=1.4, foreground="white")]
                    )

            ax.set_title(label, pad=4)
            ax.text(
                -0.10, 1.02, letter, transform=ax.transAxes,
                ha="right", va="bottom", fontsize=11, fontweight="bold",
                color=ink["primary"], clip_on=False,
            )

        # The arrow is placed over open water in the NW corner of panel a.
        gc.north_arrow(axs.flat[0], location=(0.90, 0.82), preset=PRESET)

        cbar = fig.colorbar(
            mesh, ax=axs, orientation="horizontal", fraction=0.05,
            pad=0.035, shrink=0.55, aspect=42,
        )
        cbar.set_label(r"Precipitation (mm yr$^{-1}$)")
        cbar.set_ticks(TICKS)
        cbar.ax.tick_params(length=2.5)
        cbar.outline.set_visible(True)
        cbar.outline.set_linewidth(0.4)
        cbar.outline.set_edgecolor(map_cfg["boundary"])

        fig.suptitle("Regional comparison of synthetic precipitation")
        fig.supxlabel(
            "Synthetic data — fictional geography",
            fontsize=tick_size - 0.5, color=ink["secondary"], style="italic",
        )

        result = save_figure(
            fig,
            OUT / "07_multi_region",
            preset=PRESET,
            formats=("png", "pdf"),
            meta={
                "title": "Regional comparison of synthetic precipitation",
                "subject": (
                    "Four-region precipitation comparison on fictional "
                    "geography; Plate Carree"
                ),
                "keywords": (
                    "multi-panel, regional comparison, shared scale, "
                    "precipitation, Plate Carree, synthetic geography"
                ),
                "script": __file__,
                "data": {
                    **geo["meta"],
                    **field_meta,
                    "shape": list(SHAPE),
                    "mask": "shapely.contains_xy(land)",
                    "vmin": VMIN,
                    "vmax": VMAX,
                    "regions": {
                        label: list(extent) for _, label, extent in REGIONS
                    },
                    "projection": "PlateCarree (equirectangular, north-up)",
                },
            },
        )

    print("QA verdict:", result["qa"]["verdict"] if result["qa"] else "NOT_RUN")
    for item in result["files"]:
        print("wrote", item)


if __name__ == "__main__":
    main()
