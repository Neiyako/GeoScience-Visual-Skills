"""Synthetic temperature anomaly over a fictional island.

Chart       : filled signed anomaly map clipped to the synthetic land, with a
              heavy zero isoline, a two-slope zero-centred colour scale,
              graticule, scale bar and north arrow.
Data        : gsvi.data.synthetic_geography(seed=31) and
              gsvi.data.synth_temperature_anomaly(shape=(220, 220), seed=13);
              the field is masked to the island polygon. All synthetic.
Projection  : Lambert conformal conic, central longitude 5 deg E, standard
              parallels 40 deg N and 50 deg N (WGS84); north-up at the
              central meridian.
Preset      : cartography (183 x 120 mm), diverging palette gsvi-temperature.
Outputs     : examples/cartography/output/06_temperature_anomaly.{png,pdf}
              plus .qa.json and .meta.json sidecars.
Run         : .venv/bin/python examples/cartography/06_temperature_anomaly.py
"""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import TwoSlopeNorm
from matplotlib.path import Path as MplPath
from matplotlib.patches import PathPatch

import cartopy.crs as ccrs

from gsvi.cartography import nice_number, north_arrow, scale_bar
from gsvi.data import synth_temperature_anomaly, synthetic_geography
from gsvi.palettes import to_cmap
from gsvi.presets import load_preset, matplotlib_rc
from gsvi.render import save_figure

OUT = ROOT / "examples/cartography/output"
EXTENT = (0.0, 10.0, 40.0, 50.0)
SHAPE = (220, 220)
SEED = 13

# cartography.yaml lists Comic Sans ahead of Times New Roman and its `latin`
# chain is resolved in order, which overrides the preset's `family: serif`.
# Pin the serif face for this professional map rather than editing the shared
# preset, so title, graticule, scale bar and colorbar all render serif.
FONT_STACK = ["Times New Roman", "Times", "DejaVu Serif"]


def check_rendered_font(pdf: Path) -> dict[str, object]:
    """Assert the saved PDF embeds the pinned serif and no Comic Sans."""
    from pypdf import PdfReader

    names: list[str] = []
    for page in PdfReader(str(pdf)).pages:
        resources = page.get("/Resources") or {}
        for ref in (resources.get("/Font") or {}).values():
            font = ref.get_object() if hasattr(ref, "get_object") else ref
            names.append(str(font.get("/BaseFont", "")).lstrip("/"))
    decorative = [n for n in names if "ComicSans" in n]
    serif = [n for n in names if "Times" in n or "STIX" in n]
    ok = bool(names) and not decorative and bool(serif)
    return {"ok": ok, "fonts": names, "decorative": decorative}

# Small mid-latitude domain: Lambert conformal keeps scale and shape stable.
PROJ = ccrs.LambertConformal(
    central_longitude=5.0,
    central_latitude=45.0,
    standard_parallels=(40.0, 50.0),
)


def main() -> None:
    geo = synthetic_geography(extent=EXTENT, seed=31)
    land = geo["land"]
    lon, lat, anomaly, data_meta = synth_temperature_anomaly(
        extent=EXTENT, shape=SHAPE, seed=SEED
    )

    # Mask the gridded field to the fictional island; the water background
    # shows through the masked cells.
    lon2d, lat2d = np.meshgrid(lon, lat)
    land_path = MplPath(np.asarray(land.exterior.coords))
    inside = land_path.contains_points(
        np.column_stack([lon2d.ravel(), lat2d.ravel()])
    ).reshape(SHAPE)
    masked = np.ma.masked_where(~inside, anomaly)

    # Symmetric, rounded limits keep zero exactly at the palette midpoint.
    limit = nice_number(float(np.abs(anomaly[inside]).max()))
    norm = TwoSlopeNorm(vmin=-limit, vcenter=0.0, vmax=limit)
    cmap = to_cmap("gsvi-temperature")

    preset = load_preset("cartography")
    colors = preset.raw["map"]
    ink = preset.raw["ink"]
    tick_size = float(preset.raw["font"]["tick_size"])

    rc = matplotlib_rc("cartography")
    rc["font.family"] = FONT_STACK
    rc["font.serif"] = FONT_STACK
    with plt.rc_context(rc):
        fig, ax = plt.subplots(subplot_kw={"projection": PROJ})
        ax.set_extent(EXTENT, crs=ccrs.PlateCarree())
        ax.set_facecolor(colors["water"])

        # Bilinear interpolation avoids visible pcolormesh cells at 220 x 220;
        # the clip below still limits the field to the island.
        mesh = ax.imshow(
            anomaly, extent=EXTENT, origin="lower",
            cmap=cmap, norm=norm, interpolation="bilinear",
            transform=ccrs.PlateCarree(), rasterized=True, zorder=2,
        )
        # Clip the rectangular raster to the exact island outline.
        clip = PathPatch(
            MplPath(np.asarray(land.exterior.coords)),
            transform=ccrs.PlateCarree(), facecolor="none", edgecolor="none",
        )
        ax.add_patch(clip)
        mesh.set_clip_path(clip)

        # The zero boundary is the only thematic contour: data first, and a
        # dark line makes the sign change readable on a light midpoint.
        ax.contour(
            lon, lat, masked, levels=[0.0],
            colors=ink["primary"], linewidths=1.0,
            transform=ccrs.PlateCarree(), zorder=4,
        )

        # Coastline is subordinate to the field but defines the mask edge.
        ax.add_geometries(
            [land], crs=ccrs.PlateCarree(), facecolor="none",
            edgecolor=colors["boundary"], linewidth=0.8, zorder=5,
        )

        # auto_inline=False keeps labels on the map frame instead of
        # scattering them across the field on this non-rectangular projection.
        gl = ax.gridlines(
            crs=ccrs.PlateCarree(), draw_labels=True,
            xlocs=np.arange(0, 11, 2), ylocs=np.arange(40, 51, 2),
            x_inline=False, y_inline=False, auto_inline=False,
            rotate_labels=False,
            linewidth=0.4, color=colors["graticule"], linestyle=":",
            alpha=0.8, zorder=6,
        )
        gl.top_labels = False
        gl.right_labels = False
        gl.xlabel_style = {"size": tick_size, "color": ink["secondary"]}
        gl.ylabel_style = {"size": tick_size, "color": ink["secondary"]}

        scale_bar(ax, preset="cartography", location=(0.06, 0.055))
        north_arrow(ax, preset="cartography", location=(0.915, 0.85))

        ax.set_title("Synthetic temperature anomaly")

        cbar = fig.colorbar(
            mesh, ax=ax, fraction=0.045, aspect=22, shrink=0.9, pad=0.02
        )
        ticks = np.linspace(-limit, limit, 5)
        cbar.set_ticks(ticks)
        cbar.set_label("Anomaly (°C)")
        cbar.ax.tick_params(length=2.5)
        cbar.outline.set_visible(bool(preset.raw["colorbar"].get("outline", False)))

        # Anchored to the map rather than the figure: the equal-aspect GeoAxes
        # does not fill the 183 mm width, so figure-centred text drifts left
        # after the tight bounding box is cropped.
        ax.text(
            0.5, -0.075, "Synthetic data — fictional geography",
            transform=ax.transAxes, ha="center", va="top",
            fontsize=tick_size - 0.5, color=ink["secondary"],
            style="italic", clip_on=False,
        )

        result = save_figure(
            fig, OUT / "06_temperature_anomaly", preset="cartography",
            formats=("png", "pdf"),
            meta={
                "title": "Synthetic temperature anomaly",
                "subject": (
                    "Zero-centred temperature anomaly on fictional geography; "
                    "Lambert conformal conic projection"
                ),
                "keywords": (
                    "temperature anomaly, diverging, TwoSlopeNorm, "
                    "Lambert conformal, synthetic geography"
                ),
                "script": __file__,
                "data": {
                    **geo["meta"], **data_meta,
                    "shape": list(SHAPE), "masked_to_land": True,
                    "projection": "LambertConformal(5E, 40N/50N)",
                },
            },
        )

    font_qa = check_rendered_font(OUT / "06_temperature_anomaly.pdf")
    print(result["qa"]["verdict"], f"font={font_qa['fonts']}", result["files"])
    if not font_qa["ok"]:
        raise SystemExit(
            f"font QA failed: decorative fonts embedded: {font_qa['decorative']}"
        )


if __name__ == "__main__":
    main()
