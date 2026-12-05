"""2 x 2 publication plate: spatial and temporal structure of a fictional island.

Panels
    (a) Provinces of the synthetic island, Albers Equal Area, muted qualitative
        fills, coastline, scale bar and north arrow; no legend.
    (b) Annual precipitation on the same island, masked to land, sequential
        green ramp, labelled colorbar (mm yr-1).
    (c) Daily sensor series with a smoothed 95% interval and a 31-day rolling
        mean.
    (d) Space-time Hovmoller diagram of a propagating signal, diverging vik
        centred at zero with one smoothed zero contour, labelled colorbar
        (a.u.).

Data
    gsvi.data.synthetic_geography(seed=31); synth_precip_field(seed=11,
    shape=220x220) masked with shapely.contains_xy; sensor_series(seed=103,
    Sensor 1); time_space_field(seed=19, 240 d x 120 bins). All synthetic;
    no network access. Geography is fictional.

Preset
    agu (boxed axes, light grid, 8 pt) applied to a 183 x 150 mm canvas.
    Colours: journal-muted[3,4,5,6,7] province fills, gsvi-monsoon
    precipitation, okabe-ito/gsvi-glacier blues for the sensor series,
    vik for amplitude.

Outputs
    examples/excellent/output/01_panel_2x2.{png,pdf} plus .qa.json and
    .meta.json sidecars.

Run
    .venv/bin/python examples/excellent/01_panel_2x2.py
"""
from __future__ import annotations

from pathlib import Path
import math
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))

import matplotlib

matplotlib.use("Agg")
import cartopy.crs as ccrs
import matplotlib.dates as mdates
import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import numpy as np
import shapely
from cartopy.mpl.ticker import LatitudeFormatter, LongitudeFormatter
from matplotlib.colors import TwoSlopeNorm
from scipy.ndimage import gaussian_filter
from shapely.geometry import LineString

from gsvi import style
from gsvi.cartography import north_arrow, scale_bar
from gsvi.data import sensor_series, synth_precip_field, synthetic_geography, time_space_field
from gsvi.palettes import subset_palette, to_cmap
from gsvi.presets import load_preset, matplotlib_rc
from gsvi.qa import Check, aggregate, check, write_report
from gsvi.render import save_figure

PRESET = "agu"
STEM = ROOT / "examples/excellent/output/01_panel_2x2"
TITLE = "Synthetic island system: spatial and temporal structure"
FOOTER = "Synthetic data - fictional geography"
WIDTH_MM, HEIGHT_MM = 183.0, 150.0
# Explicit plate geometry: row height and column left edges are shared by the
# two rows, so panel frames and letters stack in true columns.
ROW_H_MM = 52.0
ROW1_Y0_MM = 84.0
ROW2_Y0_MM = 19.0
COL1_X0_MM = 15.0
COL2_X0_MM = 103.0
EXTENT = (-3.0, 13.0, 39.5, 50.5)
PROJ = ccrs.AlbersEqualArea(
    central_longitude=5, central_latitude=45, standard_parallels=(41.7, 48.3)
)
INK = "#1a1a1a"


def _true_north_rotation(ax, location):
    """Rotation that makes ``north_arrow`` point to true north on this axes."""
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


def plate_letter(fig, letter: str, x_mm: float, y_mm: float, preset) -> None:
    """Panel letter in figure coordinates, so stacked rows share one x."""
    fig.text(
        x_mm / WIDTH_MM, y_mm / HEIGHT_MM, letter, ha="right", va="bottom",
        fontsize=preset.raw["panels"]["label_size"],
        fontweight=preset.raw["panels"]["label_weight"], color=INK,
    )


def interior_label_anchor(polygon, half_height_deg: float = 0.26) -> shapely.Point:
    """Widest horizontal chord whose midpoint clears the polygon at the text
    box's top and bottom rows, so direct labels stay off boundaries."""
    minx, miny, maxx, maxy = polygon.bounds
    best_score, best = -1.0, polygon.representative_point()
    for y in np.linspace(miny + half_height_deg + 0.02,
                         maxy - half_height_deg - 0.02, 140):
        mid = None
        score = None
        for row in (y - half_height_deg, y, y + half_height_deg):
            inter = polygon.exterior.intersection(
                LineString([(minx - 1.0, row), (maxx + 1.0, row)]))
            pts = [pt for pt in getattr(inter, "geoms", [inter]) if hasattr(pt, "x")]
            if len(pts) < 2:
                score = None
                break
            xs = sorted(pt.x for pt in pts)
            if mid is None:
                mid = (xs[0] + xs[-1]) / 2.0
            if not (xs[0] < mid < xs[-1]):
                score = None
                break
            span = min(mid - xs[0], xs[-1] - mid)
            score = span if score is None else min(score, span)
        if score is not None and score > best_score:
            best_score, best = score, shapely.Point(mid, y)
    return best


def add_colorbar(fig, mappable, cax, preset, label: str, ticks=None):
    """Vertical colorbar in a pre-allocated axes; preset frame and type sizes."""
    cfg = preset.raw["colorbar"]
    cb = fig.colorbar(mappable, cax=cax)
    cb.outline.set_visible(bool(cfg.get("outline", False)))
    cb.ax.tick_params(labelsize=cfg.get("tick_labelsize", 7), length=2.5, width=0.5)
    if ticks is not None:
        cb.set_ticks(ticks)
    cb.set_label(label, fontsize=preset.raw["font"]["label_size"], color=INK)
    return cb


def style_map(ax, preset) -> None:
    """Shared basemap language: ocean, extent, 2-degree graticule with labels."""
    gl = style.style_geoaxes(
        ax, preset=preset, xlocs=range(-2, 13, 2), ylocs=range(40, 51, 2),
        linewidth=0.35, alpha=0.7, linestyle="-", zorder=6, rotate_labels=False,
    )
    # Creating gridlines on an empty GeoAxes leaves it at the global extent;
    # set the project extent afterwards so the map framing survives.
    ax.set_extent(EXTENT, crs=ccrs.PlateCarree())
    gl.top_labels = False
    gl.right_labels = False
    gl.xformatter = LongitudeFormatter()
    gl.yformatter = LatitudeFormatter()
    gl.xlabel_style = {"size": 7, "color": "#3a3a3a"}
    gl.ylabel_style = {"size": 7, "color": "#3a3a3a"}


def append_plate_checks(result: dict) -> dict:
    """Assert plate-specific requirements the shared inspectors cannot infer.

    The generic edge check samples 2% bands and treats a mostly-white band as
    intentional full bleed, so trim-flush ink still passes. A publication plate
    needs a measurable white margin, and its typeface must not depend on a
    playful preset font. Both are re-checked here on the actual outputs.
    """
    report = result["qa"]
    files = [Path(item) for item in result["files"]]
    png = next(item for item in files if item.suffix.lower() == ".png")
    pdf = next((item for item in files if item.suffix.lower() == ".pdf"), None)

    from PIL import Image

    with Image.open(png) as img:
        dpi = float(img.info.get("dpi", (300, 300))[0])
        pixels = np.asarray(img.convert("RGB"))
    ink = (pixels < 250).any(axis=2)
    rows, cols = np.nonzero(ink)
    px_mm = 25.4 / dpi
    margins = {
        "left": cols.min() * px_mm,
        "right": (pixels.shape[1] - 1 - cols.max()) * px_mm,
        "top": rows.min() * px_mm,
        "bottom": (pixels.shape[0] - 1 - rows.max()) * px_mm,
    }
    min_margin = min(margins.values())
    extra = [check(
        "visual.min_outer_margin", "visual", min_margin >= 2.0,
        f"smallest non-white margin is {min_margin:.2f} mm (>= 2.0 mm required)",
        evidence={key: round(value, 2) for key, value in margins.items()},
    )]

    if pdf is not None:
        row = next((item for item in report["checks"]
                    if item["id"] == "output.pdf_fonts_present"), None)
        families = [font["base_font"]
                    for font in (row or {}).get("evidence", {}).get("fonts", [])]
        banned = [family for family in families if "comic sans" in family.lower()]
        extra.append(check(
            "visual.font_family", "visual", not banned,
            "no Comic Sans in the PDF font inventory" if not banned
            else f"forbidden display face in PDF fonts: {banned}",
            evidence={"families": families, "forbidden": banned},
        ))

    merged = aggregate(
        [Check(**item) for item in report["checks"]] + extra, report["context"]
    )
    write_report(merged, png.with_suffix(".qa.json"))
    result["qa"] = merged
    return result


def main() -> dict:
    preset = load_preset(PRESET)
    map_cfg = preset.raw["map"]
    geo = synthetic_geography(seed=31)
    land, provinces = geo["land"], geo["provinces"]
    province_colors = list(subset_palette("journal-muted", [3, 4, 5, 6, 7]).colors)
    if len(province_colors) != len(provinces):
        raise RuntimeError("province palette subset and province count differ")

    lon, lat, precip, precip_meta = synth_precip_field(shape=(220, 220))
    lon2d, lat2d = np.meshgrid(lon, lat)
    precip_land = np.ma.masked_where(
        ~shapely.contains_xy(land, lon2d, lat2d), precip
    )

    sensor = sensor_series(n=365, n_sensors=1, seed=103)
    sensor = sensor[sensor["sensor"] == "Sensor 1"].sort_values("time")
    dates = sensor["time"].to_numpy()
    x_num = mdates.date2num(dates)
    values = sensor["value"].to_numpy(dtype=float)
    rolling = sensor["value"].rolling(31, center=True, min_periods=10).mean().to_numpy()
    # The generator's interval follows the noisy daily values; smooth both
    # edges over the same 31-day window so the band reads as a bounded ribbon.
    band_low = sensor["ci_low"].rolling(31, center=True, min_periods=1).mean().to_numpy()
    band_high = sensor["ci_high"].rolling(31, center=True, min_periods=1).mean().to_numpy()

    time, space, amplitude, hov_meta = time_space_field(n_time=240, n_space=120, seed=19)
    # Suppress the generator's 0.18 noise for display; the propagating
    # wavelength is far longer than this sigma, so the signal is preserved.
    amp_display = gaussian_filter(amplitude, sigma=(3.0, 3.0), mode="nearest")
    # Colour limits follow the displayed (smoothed) field, not the raw noise.
    limit = float(np.ceil(np.abs(amp_display).max() * 10.0) / 10.0)
    amp_norm = TwoSlopeNorm(vmin=-limit, vcenter=0.0, vmax=limit)

    rc = matplotlib_rc(preset)
    # The parent 'nature' preset lists Comic Sans MS first for playful
    # single-panel demos. That face is wrong for a journal plate and its
    # presence varies by machine, so pin a neutral sans stack for this figure
    # and leave the preset itself untouched.
    rc["font.family"] = "sans-serif"
    rc["font.sans-serif"] = ["Arial", "Helvetica", "DejaVu Sans"]
    rc["figure.constrained_layout.use"] = False  # fixed geometry below
    rc["savefig.bbox"] = "standard"  # exact 183 x 150 mm canvas
    with plt.rc_context(rc):
        fig = plt.figure(figsize=(WIDTH_MM / 25.4, HEIGHT_MM / 25.4), layout="none")
        # Fixed geometry (no constrained layout). Panels read a (top-left),
        # b (top-right), c (bottom-left), d (bottom-right). A provisional pair
        # of map axes gives the projected aspect; every axis is then placed at
        # an explicit figure coordinate so the two rows share column edges.
        ax_a = fig.add_axes([0.08, 0.56, 0.35, 0.34], projection=PROJ)
        ax_b = fig.add_axes([0.56, 0.56, 0.35, 0.34], projection=PROJ)
        style_map(ax_a, preset)
        style_map(ax_b, preset)

        x0x, x1x = ax_a.get_xlim()
        y0y, y1y = ax_a.get_ylim()
        map_w_mm = ROW_H_MM * (x1x - x0x) / (y1y - y0y)

        def cell(x_mm: float, y_mm: float) -> list[float]:
            return [x_mm / WIDTH_MM, y_mm / HEIGHT_MM,
                    map_w_mm / WIDTH_MM, ROW_H_MM / HEIGHT_MM]

        ax_a.set_position(cell(COL1_X0_MM, ROW1_Y0_MM))
        ax_b.set_position(cell(COL2_X0_MM, ROW1_Y0_MM))
        ax_c = fig.add_axes(cell(COL1_X0_MM, ROW2_Y0_MM))
        ax_d = fig.add_axes(cell(COL2_X0_MM, ROW2_Y0_MM))

        # One colorbar strip per row, 1.8 mm right of the panel edge.
        cb_x = (COL2_X0_MM + map_w_mm + 1.8) / WIDTH_MM
        cb_w = 3.6 / WIDTH_MM
        cax_b = fig.add_axes([cb_x, ROW1_Y0_MM / HEIGHT_MM, cb_w,
                              ROW_H_MM / HEIGHT_MM])
        cax_d = fig.add_axes([cb_x, ROW2_Y0_MM / HEIGHT_MM, cb_w,
                              ROW_H_MM / HEIGHT_MM])

        # ---- (a) provinces -------------------------------------------------

        ax_a.add_geometries([land], ccrs.PlateCarree(), facecolor=map_cfg["land"],
                            edgecolor="none", zorder=1)
        for province, color in zip(provinces, province_colors):
            ax_a.add_geometries([province["geometry"]], ccrs.PlateCarree(),
                                facecolor=color, edgecolor="#3a3a3a",
                                linewidth=0.45, zorder=2)
        ax_a.add_geometries([land], ccrs.PlateCarree(), facecolor="none",
                            edgecolor=map_cfg["boundary"], linewidth=0.7, zorder=3)
        for province in provinces:
            # Widest interior chord, not the representative point: labels then
            # sit clear of province lines, the coastline and the ocean.
            two_line = province["name"] == "Sector E"
            anchor = interior_label_anchor(province["geometry"], 0.28)
            ax_a.text(
                anchor.x, anchor.y,
                "Sector\nE" if two_line else province["name"],
                transform=ccrs.PlateCarree(), ha="center", va="center",
                fontsize=6.5, linespacing=1.0, color=INK, zorder=8,
                path_effects=[pe.withStroke(linewidth=2.0, foreground="white")],
            )
        scale_bar(ax_a, length_km=200, location=(0.06, 0.06), preset=preset)
        north_arrow(
            ax_a, location=(0.90, 0.85), preset=preset,
            rotation_deg=_true_north_rotation(ax_a, (0.90, 0.85)),
        )
        plate_letter(fig, "a", COL1_X0_MM - 0.8, ROW1_Y0_MM + ROW_H_MM + 0.8, preset)

        # ---- (b) precipitation --------------------------------------------

        ax_b.add_geometries([land], ccrs.PlateCarree(), facecolor=map_cfg["land"],
                            edgecolor="none", zorder=1)
        mesh = ax_b.pcolormesh(
            lon2d, lat2d, precip_land, transform=ccrs.PlateCarree(),
            cmap=to_cmap("gsvi-monsoon"), shading="auto", vmin=0, vmax=2200, zorder=2,
        )
        ax_b.add_geometries([land], ccrs.PlateCarree(), facecolor="none",
                            edgecolor=map_cfg["boundary"], linewidth=0.7, zorder=3)
        add_colorbar(fig, mesh, cax_b, preset, r"Precipitation (mm yr$^{-1}$)",
                     ticks=[0, 500, 1000, 1500, 2000, 2200])
        plate_letter(fig, "b", COL2_X0_MM - 0.8, ROW1_Y0_MM + ROW_H_MM + 0.8, preset)

        # ---- (c) sensor series --------------------------------------------
        series_col, band_col = "#4a9cbb", "#56B4E9"
        mean_col = "#0072B2"
        ax_c.fill_between(x_num, band_low, band_high, facecolor=band_col,
                          edgecolor=band_col, alpha=0.30, linewidth=0.4,
                          label="95% CI (31-day smoothed)", zorder=1)
        ax_c.plot(x_num, values, color=series_col, linewidth=0.6, alpha=0.9,
                  label="Observed", zorder=2)
        ax_c.plot(x_num, rolling, color=mean_col, linewidth=1.3,
                  label="31-day mean", zorder=3)
        ax_c.set_xlabel("Date (2022)")
        ax_c.set_ylabel("Sensor value (a.u.)")
        ax_c.set_xlim(x_num[0], x_num[-1])
        ax_c.set_ylim(7.5, 18.5)
        ax_c.xaxis.set_major_locator(mdates.MonthLocator(bymonth=[1, 4, 7, 10]))
        ax_c.xaxis.set_major_formatter(mdates.DateFormatter("%b"))
        ax_c.legend(loc="upper left", ncol=2, fontsize=6.5, frameon=False,
                    handlelength=1.2, columnspacing=0.8, handletextpad=0.4,
                    borderaxespad=0.2)
        ax_c.set_axisbelow(True)
        plate_letter(fig, "c", COL1_X0_MM - 0.8, ROW2_Y0_MM + ROW_H_MM + 0.8, preset)

        # ---- (d) Hovmoller -------------------------------------------------
        mesh_d = ax_d.pcolormesh(time, space, amp_display.T, cmap=to_cmap("vik"),
                                 norm=amp_norm, shading="gouraud", rasterized=True,
                                 zorder=1)
        ax_d.contour(time, space, amp_display.T, levels=[0.0], colors=INK,
                     linewidths=0.6, zorder=3)
        ax_d.set_xlabel("Time (days)")
        ax_d.set_ylabel("Distance (km)")
        ax_d.set_axisbelow(True)
        add_colorbar(fig, mesh_d, cax_d, preset, "Amplitude (a.u.)",
                     ticks=np.linspace(-limit, limit, 5))
        plate_letter(fig, "d", COL2_X0_MM - 0.8, ROW2_Y0_MM + ROW_H_MM + 0.8, preset)

        fig.suptitle(TITLE, fontsize=preset.raw["font"]["title_size"],
                     fontweight="bold", color=INK, y=0.975)
        fig.text(
            0.5, 0.030,
            f"{FOOTER}  ·  Albers Equal Area (WGS84; central meridian 5°E, "
            "parallels 41.7/48.3°N)",
            ha="center", va="bottom", fontsize=6.5,
            color=preset.raw["ink"]["secondary"],
        )

        result = save_figure(
            fig, STEM, preset=preset, formats=("png", "pdf"),
            meta={
                "title": TITLE,
                "subject": "2x2 plate: provinces, precipitation, sensor series, Hovmoller",
                "keywords": "multi-panel, Albers, precipitation, uncertainty, "
                            "Hovmoller, synthetic, fictional geography",
                "script": str(Path(__file__).resolve()),
                "figure_mm_actual": {"width": WIDTH_MM, "height": HEIGHT_MM},
                "palette_subset_used": {"province_fills": "journal-muted[3,4,5,6,7]",
                                        "precipitation": "gsvi-monsoon",
                                        "sensor": "okabe-ito + gsvi-glacier blues",
                                        "amplitude": "vik"},
                "color_limits": {"precipitation_mm_yr": [0, 2200],
                                 "amplitude_display_au": [-limit, limit]},
                "data": {
                    "geography": geo["meta"],
                    "precipitation": precip_meta,
                    "sensor": {"generator": "sensor_series", "seed": 103, "n": 365,
                               "sensor": "Sensor 1", "rolling_window_days": 31,
                               "ci_display_smoothing": "31-day centered mean"},
                    "hovmoller": {**hov_meta,
                                  "display_smoothing": "Gaussian sigma=3 bins"},
                    "palette_verdict": "CONDITIONAL_PASS (greyscale dL*=1.0-2.9; "
                                       "direct white-halo labels mitigate)",
                },
            },
        )

        result = append_plate_checks(result)

    report = result["qa"]
    print(report["verdict"], report["counts"])
    for row in report["checks"]:
        if row["status"] != "pass":
            print(row["status"].upper(), row["id"], "-", row["message"])
    return result


if __name__ == "__main__":
    main()
