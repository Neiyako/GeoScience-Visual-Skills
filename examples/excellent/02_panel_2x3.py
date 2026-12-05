"""Six-panel environmental plate: geography, relief, water, anomaly, time, skill.

Panels: (a) study-area map (rivers, lakes, stations, scale bar, north arrow);
(b) DEM with hypsometric tint and hillshade; (c) annual precipitation masked
to the island; (d) zero-centred temperature anomaly; (e) Hovmoller diagram;
(f) Taylor diagram with direct labels.
Data: ``gsvi.data`` synthetic fixtures only (seeds 31, 7, 11, 13, 19, 109);
no network, no Natural Earth; the island is drawn with ``add_geometries``.
Projection: Albers Equal Area, central lon 5 E / lat 45 N, SP 40/50 N;
shared extent (0, 10, 40, 50) in panels a-d.
Preset: nature, 183 x 120 mm; all text at or above 6.5 pt.
Output: examples/excellent/output/02_panel_2x3.{png,pdf} plus sidecars.
Run: ``.venv/bin/python examples/excellent/02_panel_2x3.py``.

The hillshade z-factor 2.0 is a stated lighting enhancement only; elevations,
colour limits and the elevation colorbar remain true metres.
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
import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import numpy as np
import shapely
from matplotlib.cm import ScalarMappable
from matplotlib.colors import Normalize, TwoSlopeNorm, to_rgb
from scipy.ndimage import gaussian_filter

from gsvi.advanced import hovmoller, taylor_diagram, taylor_stats
from gsvi.cartography import nice_number, north_arrow, scale_bar
from gsvi.data import (model_ensemble, synth_dem, synth_precip_field,
                       synth_temperature_anomaly, synthetic_geography, time_space_field)
from gsvi.palettes import subset_palette, to_cmap
from gsvi.presets import load_preset, matplotlib_rc
from gsvi.render import save_figure
from gsvi.terrain import blend_hillshade, grid_spacing_m, hillshade, hypsometric_tint

PRESET = "nature"
OUT = ROOT / "examples/excellent/output"
STEM = OUT / "02_panel_2x3"
TITLE = "Synthetic environmental system: a six-panel overview"
EXTENT = (0.0, 10.0, 40.0, 50.0)
PROJ = ccrs.AlbersEqualArea(central_longitude=5.0, central_latitude=45.0,
                            standard_parallels=(40.0, 50.0))
# Explicit plate geometry: three column left edges and two row bottoms are
# shared by all panels, so frames and letters stack in true columns.
WIDTH_MM, HEIGHT_MM = 183.0, 120.0
ROW_H_MM = 38.0
ROW1_Y0_MM = 70.0
ROW2_Y0_MM = 16.0
COL_X0_MM = (14.0, 72.0, 130.0)
GEO = synthetic_geography(extent=EXTENT, seed=31)
LAND, STATIONS = GEO["land"], GEO["stations"]
CFG = load_preset(PRESET).raw["map"]
WATER, LAND_FILL, BOUNDARY = CFG["water"], CFG["land"], CFG["boundary"]
# nature.yaml puts a playful display face first in font.latin; a journal plate
# needs one neutral sans face. Pin Arial with deterministic fallbacks and use
# the same face for math so the plate has a single type family.
FONT_STACK = ["Arial", "Helvetica", "DejaVu Sans"]
MATH_FACE = "Arial"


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


def plate_rc() -> dict:
    """Preset rc with the plate's pinned Arial type stack."""
    rc = matplotlib_rc(PRESET)
    rc.update({
        "font.family": FONT_STACK,
        "font.sans-serif": FONT_STACK,
        "figure.constrained_layout.use": False,  # explicit panel rectangles
        "mathtext.fontset": "custom",
        "mathtext.rm": MATH_FACE,
        "mathtext.it": f"{MATH_FACE}:italic",
        "mathtext.bf": f"{MATH_FACE}:bold",
        # The custom fontset still resolves the (unused) calligraphic slot;
        # leaving it at "cursive" makes font_manager probe Apple Chancery.
        "mathtext.cal": f"{MATH_FACE}:italic",
    })
    return rc


def panel_letter(fig, letter, x_mm, y_mm):
    """Lowercase panel letter in figure coordinates on a shared baseline."""
    fig.text(x_mm / WIDTH_MM, y_mm / HEIGHT_MM, letter, ha="right", va="bottom",
             fontsize=10, fontweight="bold", color="#1a1a1a")


def graticule(ax):
    """Shared 2-degree graticule; labels only on left and bottom."""
    gl = ax.gridlines(
        crs=ccrs.PlateCarree(), draw_labels=True,
        xlocs=[1, 3, 5, 7, 9], ylocs=[41, 43, 45, 47, 49],
        x_inline=False, y_inline=False, rotate_labels=False,
        linewidth=0.28, color="#bdbdbd", linestyle=":", alpha=0.65, zorder=9,
    )
    gl.top_labels = gl.right_labels = False
    gl.xlabel_style = gl.ylabel_style = {"size": 6.5, "color": "#4d4d4d"}
    # Creating gridlines can reset an empty GeoAxes to the global extent.
    ax.set_extent(EXTENT, crs=ccrs.PlateCarree())
    return gl


def compact_colorbar(fig, mappable, ax, label, ticks=None):
    """One thin labelled colorbar, 2 mm right of its panel; 6.5 pt text.

    Uses an explicit cax so the colorbar never resizes its panel (the fixed
    column and row edges stay exactly aligned).
    """
    pos = ax.get_position()
    cax = fig.add_axes([pos.x1 + 2.0 / WIDTH_MM, pos.y0,
                        2.2 / WIDTH_MM, pos.height])
    cb = fig.colorbar(mappable, cax=cax)
    cb.outline.set_visible(False)
    cb.ax.tick_params(labelsize=6.5, length=2.0, width=0.5, pad=1.5)
    cb.set_label(label, fontsize=6.5, labelpad=1.5, color="#1a1a1a")
    if ticks is not None:
        cb.set_ticks(ticks)
    return cb


def map_base(ax, fill, edge=None, lw=0.55, zorder=1):
    """Common extent, ocean face and land geometry for panels a-d."""
    ax.set_extent(EXTENT, crs=ccrs.PlateCarree())
    ax.set_facecolor(WATER)
    ax.add_geometries([LAND], ccrs.PlateCarree(), facecolor=fill,
                      edgecolor=edge or "none", linewidth=lw, zorder=zorder)


def main() -> dict:
    # --- data ---------------------------------------------------------------
    elevation, _, dem_meta = synth_dem(shape=(360, 360), extent=EXTENT, seed=7)
    dx, dy = grid_spacing_m(EXTENT, elevation.shape)
    shade = hillshade(elevation, dx=dx, dy=dy, azimuth=315.0, altitude=45.0,
                      z_factor=2.0, multidirectional=True)
    lo, hi = np.percentile(shade, [2, 98])
    shade = np.clip((shade - lo) / max(float(hi - lo), 1e-9), 0.0, 1.0)
    tint = hypsometric_tint(elevation, cmap="gsvi-hypsometric", vmin=0.0, vmax=7000.0)
    dem_rgb = blend_hillshade(tint, shade, alpha=0.45, mode="multiply")
    dlon, dlat = np.meshgrid(np.linspace(EXTENT[0], EXTENT[1], elevation.shape[1]),
                             np.linspace(EXTENT[2], EXTENT[3], elevation.shape[0]))
    dem_rgb[~shapely.contains_xy(LAND, dlon, dlat)] = to_rgb(WATER)

    p_lon, p_lat, precip, precip_meta = synth_precip_field(
        extent=EXTENT, shape=(200, 200), seed=11)
    plon, plat = np.meshgrid(p_lon, p_lat)
    precip_land = np.ma.masked_where(~shapely.contains_xy(LAND, plon, plat), precip)

    a_lon, a_lat, anomaly, anom_meta = synth_temperature_anomaly(
        extent=EXTENT, shape=(200, 200), seed=13)
    alon, alat = np.meshgrid(a_lon, a_lat)
    anomaly_land = np.ma.masked_where(~shapely.contains_xy(LAND, alon, alat), anomaly)
    anom_limit = nice_number(float(np.abs(anomaly[shapely.contains_xy(LAND, alon, alat)]).max()))
    anom_norm = TwoSlopeNorm(vmin=-anom_limit, vcenter=0.0, vmax=anom_limit)

    time, space, wave, wave_meta = time_space_field(n_time=240, n_space=120, seed=19)
    wave_display = gaussian_filter(wave, sigma=(1.2, 1.2))
    # Colour limits follow the displayed (smoothed) field, not the raw noise.
    wave_limit = float(np.ceil(np.abs(wave_display).max() * 10.0) / 10.0)
    wave_norm = TwoSlopeNorm(vmin=-wave_limit, vcenter=0.0, vmax=wave_limit)

    ensemble = model_ensemble(n=140, seed=109)
    obs = ensemble["observation"].to_numpy()
    models = {name: ensemble[name] for name in ("Model 1", "Model 2", "Model 3", "Model 4")}
    model_colors = list(subset_palette("okabe-ito", [0, 1, 2, 4]).colors)

    with plt.rc_context(plate_rc()):
        fig = plt.figure(figsize=(WIDTH_MM / 25.4, HEIGHT_MM / 25.4), layout="none")
        fig.set_layout_engine("none")
        # Measure the shared projected aspect once, then place all six axes at
        # explicit figure coordinates (no constrained layout reflow).
        ax_a = fig.add_axes([0.07, 0.55, 0.16, 0.32], projection=PROJ)
        ax_a.set_extent(EXTENT, crs=ccrs.PlateCarree())
        x0x, x1x = ax_a.get_xlim()
        y0y, y1y = ax_a.get_ylim()
        map_w_mm = ROW_H_MM * (x1x - x0x) / (y1y - y0y)

        def cell(col: int, row: int) -> list[float]:
            y0 = ROW1_Y0_MM if row == 0 else ROW2_Y0_MM
            return [COL_X0_MM[col] / WIDTH_MM, y0 / HEIGHT_MM,
                    map_w_mm / WIDTH_MM, ROW_H_MM / HEIGHT_MM]

        ax_a.set_position(cell(0, 0))
        ax_b = fig.add_axes(cell(1, 0), projection=PROJ)
        ax_c = fig.add_axes(cell(2, 0), projection=PROJ)
        ax_d = fig.add_axes(cell(0, 1), projection=PROJ)
        ax_e = fig.add_axes(cell(1, 1))
        # Polar f fills the full row height; its left edge is the third column.
        ax_f = fig.add_axes(
            [COL_X0_MM[2] / WIDTH_MM, ROW2_Y0_MM / HEIGHT_MM,
             ROW_H_MM / WIDTH_MM, ROW_H_MM / HEIGHT_MM], projection="polar")

        # (a) study area -----------------------------------------------------
        map_base(ax_a, LAND_FILL, BOUNDARY, 0.6)
        for river in GEO["rivers"]:
            ax_a.add_geometries([river], ccrs.PlateCarree(), facecolor="none",
                                edgecolor="#2b6d8f", linewidth=0.55, zorder=3)
        ax_a.add_geometries(GEO["lakes"], ccrs.PlateCarree(), facecolor=WATER,
                            edgecolor="#2b6d8f", linewidth=0.4, zorder=3)
        ax_a.scatter(STATIONS["lon"], STATIONS["lat"], transform=ccrs.PlateCarree(),
                     s=4.5, facecolor="#b5483a", edgecolor="white", linewidth=0.25,
                     zorder=5, label="Station")
        point = LAND.representative_point()
        ax_a.text(point.x, point.y, "Synthetic Island", transform=ccrs.PlateCarree(),
                  ha="center", va="center", fontsize=6.5, style="italic", color="#1a1a1a",
                  zorder=6, path_effects=[pe.withStroke(linewidth=1.8, foreground="white")])
        graticule(ax_a)
        scale_bar(ax_a, length_km=200, location=(0.055, 0.055), height=0.011,
                  segments=4, preset=PRESET)
        north_arrow(
            ax_a, location=(0.915, 0.855), size=0.045, preset=PRESET,
            rotation_deg=_true_north_rotation(ax_a, (0.915, 0.855)),
        )
        ax_a.legend(loc="upper left", fontsize=6.5, frameon=True,
                    facecolor="white", edgecolor="none", framealpha=1.0,
                    handletextpad=0.3, borderpad=0.2, markerscale=1.3)
        panel_letter(fig, "a", COL_X0_MM[0] - 0.9, ROW1_Y0_MM + ROW_H_MM + 0.8)

        # (b) DEM ------------------------------------------------------------
        map_base(ax_b, WATER)
        ax_b.imshow(dem_rgb, origin="lower", extent=EXTENT, aspect="equal",
                    transform=ccrs.PlateCarree(), interpolation="bilinear",
                    rasterized=True, zorder=2)
        ax_b.add_geometries([LAND], ccrs.PlateCarree(), facecolor="none",
                            edgecolor=BOUNDARY, linewidth=0.55, zorder=4)
        graticule(ax_b)
        compact_colorbar(fig, ScalarMappable(norm=Normalize(0, 7000),
                                             cmap=to_cmap("gsvi-hypsometric")),
                         ax_b, "Elevation (m)", ticks=[0, 2000, 4000, 6000, 7000])
        panel_letter(fig, "b", COL_X0_MM[1] - 0.9, ROW1_Y0_MM + ROW_H_MM + 0.8)

        # (c) precipitation --------------------------------------------------
        map_base(ax_c, LAND_FILL)
        mesh_c = ax_c.pcolormesh(
            plon, plat, precip_land, transform=ccrs.PlateCarree(),
            cmap=to_cmap("gsvi-monsoon"), vmin=0.0, vmax=2200.0,
            shading="auto", rasterized=True, zorder=2)
        ax_c.add_geometries([LAND], ccrs.PlateCarree(), facecolor="none",
                            edgecolor=BOUNDARY, linewidth=0.55, zorder=4)
        graticule(ax_c)
        compact_colorbar(fig, mesh_c, ax_c, "Precipitation (mm yr$^{-1}$)",
                         ticks=[0, 500, 1000, 1500, 2000, 2200])
        panel_letter(fig, "c", COL_X0_MM[2] - 0.9, ROW1_Y0_MM + ROW_H_MM + 0.8)

        # (d) temperature anomaly -------------------------------------------
        map_base(ax_d, LAND_FILL)
        anom_mesh = ax_d.pcolormesh(
            alon, alat, anomaly_land, transform=ccrs.PlateCarree(),
            cmap=to_cmap("vik"), norm=anom_norm, shading="auto",
            rasterized=True, zorder=2)
        # Contour the unmasked field inside an eroded land mask. Contouring the
        # coast-masked array makes the zero line follow the mask edge; the
        # eroded interior keeps the line a true zero crossing.
        contour_inside = shapely.contains_xy(LAND.buffer(-0.12), alon, alat)
        anomaly_contour = np.ma.masked_where(~contour_inside, anomaly)
        ax_d.contour(a_lon, a_lat, anomaly_contour, levels=[0.0], colors="#1a1a1a",
                     linewidths=0.7, transform=ccrs.PlateCarree(), zorder=4)
        ax_d.add_geometries([LAND], ccrs.PlateCarree(), facecolor="none",
                            edgecolor=BOUNDARY, linewidth=0.55, zorder=5)
        graticule(ax_d)
        compact_colorbar(fig, anom_mesh, ax_d, "Anomaly (°C)",
                         ticks=[-5, -4, -2, 0, 2, 4, 5])
        panel_letter(fig, "d", COL_X0_MM[0] - 0.9, ROW2_Y0_MM + ROW_H_MM + 0.8)

        # (e) Hovmoller ------------------------------------------------------
        mesh_e = hovmoller(ax_e, time, space, wave_display, cmap="vik",
                           norm=wave_norm, shading="gouraud", rasterized=True)
        ax_e.set_xlabel("Time (days)", fontsize=7)
        ax_e.set_ylabel("Distance (km)", fontsize=7)
        ax_e.set_xticks([0, 60, 120, 180, 240])
        ax_e.set_yticks([0, 20, 40, 60])
        # Frame e on all four sides like the map panels.
        for name in ("top", "right"):
            ax_e.spines[name].set_visible(True)
            ax_e.spines[name].set_linewidth(0.6)
            ax_e.spines[name].set_color("#1a1a1a")
        compact_colorbar(fig, mesh_e, ax_e, "Amplitude (a.u.)",
                         ticks=[-wave_limit, -wave_limit / 2, 0,
                                wave_limit / 2, wave_limit])
        panel_letter(fig, "e", COL_X0_MM[1] - 0.9, ROW2_Y0_MM + ROW_H_MM + 0.8)

        # (f) Taylor ---------------------------------------------------------
        taylor_diagram(ax_f, obs, models, colors=model_colors, normalize=True,
                       show_rms=False)
        legend = ax_f.get_legend()
        if legend is not None:
            legend.remove()
        # Six angular ticks, not the helper's twelve: the labels collide at 55 mm.
        corr_ticks = [1.0, 0.9, 0.7, 0.5, 0.3]
        ax_f.set_xticks([np.arccos(c) for c in corr_ticks])
        ax_f.set_xticklabels([f"{c:g}" for c in corr_ticks], fontsize=6.5)
        # Sector polar axes place radial labels under the bottom frame, where
        # they hit the note; draw a short radial axis on a clear ray instead,
        # with tick marks and the axis name.
        ax_f.set_yticks([0.5, 1.0])
        ax_f.set_yticklabels([])
        theta_axis = np.deg2rad(67.5)
        ax_f.plot([theta_axis, theta_axis], [0.15, 1.02], color="#4d4d4d",
                  linewidth=0.5, zorder=7)
        for radius in (0.5, 1.0):
            arc_theta = np.linspace(theta_axis - 0.025, theta_axis + 0.025, 9)
            ax_f.plot(arc_theta, np.full_like(arc_theta, radius),
                      color="#4d4d4d", linewidth=0.5, zorder=7)
            ax_f.text(theta_axis, radius, f"{radius:.1f}", fontsize=6.5,
                      color="#4d4d4d", ha="center", va="center", zorder=8,
                      bbox={"boxstyle": "square,pad=0.05", "facecolor": "white",
                            "edgecolor": "none", "alpha": 0.75})
        ax_f.text(theta_axis, 0.72, "σ/σobs", fontsize=6.5, color="#4d4d4d",
                  rotation=67.5, ha="center", va="center", zorder=8,
                  bbox={"boxstyle": "square,pad=0.08", "facecolor": "white",
                        "edgecolor": "none", "alpha": 0.85})
        offsets = {"Model 1": (9, -2), "Model 2": (5, -7),
                   "Model 3": (5, -8), "Model 4": (5, -2)}
        for i, (name, series) in enumerate(models.items()):
            st = taylor_stats(obs, series)
            ax_f.annotate(f"M{i + 1}", (np.arccos(np.clip(st["corr"], 0, 1)),
                                        st["std"] / st["obs_std"]),
                          xytext=offsets[name], textcoords="offset points",
                          fontsize=6.5, color="#1a1a1a", ha="left", va="center")
        ax_f.annotate("Obs", (0.0, 1.0), xytext=(-4, 5), textcoords="offset points",
                      fontsize=6.5, color="#1a1a1a", ha="right", va="bottom")
        ax_f.collections[0].set_clip_on(False)
        ax_f.text(0.5, -0.10, "M1-M4: models; star = observed\n"
                  "radius σ/σobs; angle = arccos(r)",
                  transform=ax_f.transAxes, fontsize=6.5, color="#4d4d4d",
                  ha="center", va="top", clip_on=False)
        panel_letter(fig, "f", COL_X0_MM[2] - 0.9, ROW2_Y0_MM + ROW_H_MM + 0.8)

        # shared title and one provenance line ------------------------------
        fig.suptitle(TITLE, fontsize=9, fontweight="bold", color="#1a1a1a",
                     y=0.970)
        fig.text(0.5, 0.018,
                 "Synthetic data; fictional geography. Panels a-d share the Albers "
                 "Equal Area projection and extent; hillshade z-factor 2.0 is a "
                 "stated lighting enhancement.",
                 ha="center", va="bottom", fontsize=6.5, color="#4d4d4d")

        result = save_figure(
            fig, STEM, preset=PRESET, formats=("png", "pdf"),
            meta={
                "title": TITLE,
                "subject": "Six-panel journal plate: study area, DEM, precipitation, "
                           "temperature anomaly, Hovmoller diagram, Taylor diagram",
                "keywords": "multi-panel, Albers Equal Area, hillshade, precipitation, "
                            "temperature anomaly, Hovmoller, Taylor diagram, synthetic",
                "script": str(Path(__file__).resolve()),
                "figure_mm": [183, 120],
                "projection": "AlbersEqualArea(central lon 5E, lat 45N, SP 40/50N)",
                "shared_extent_a_to_d": list(EXTENT),
                "hillshade": {"z_factor": 2.0, "multidirectional": True,
                              "contrast_stretch": "2-98 percentile",
                              "blend": "multiply, alpha 0.45"},
                "color_limits": {"elevation_m": [0, 7000],
                                 "precipitation_mm_yr": [0, 2200],
                                 "anomaly_degC": [-anom_limit, anom_limit],
                                 "wave_amplitude": [-wave_limit, wave_limit]},
                "data": {
                    "synthetic": True,
                    "generators": ["synthetic_geography(seed=31)", "synth_dem(seed=7)",
                                   "synth_precip_field(seed=11)",
                                   "synth_temperature_anomaly(seed=13)",
                                   "time_space_field(seed=19)",
                                   "model_ensemble(n=140, seed=109)"],
                    "dem": dem_meta,
                    "precipitation": precip_meta,
                    "anomaly": anom_meta,
                    "wave": {**wave_meta,
                             "display_smoothing": "Gaussian sigma=1.2 bins"},
                    "note": "Fictional geography; synthetic fields, not observations.",
                },
            },
        )
        plt.close(fig)
    return result


if __name__ == "__main__":
    out = main()
    print("wrote:", ", ".join(out["files"]))
    print("QA:", out["qa"]["verdict"], out["qa"]["counts"])
    for row in out["qa"]["checks"]:
        if row["status"] != "pass":
            print(row["status"].upper(), row["id"], "-", row["message"])
