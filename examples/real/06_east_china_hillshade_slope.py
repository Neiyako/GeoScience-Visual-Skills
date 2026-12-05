"""East China relief analysis: multidirectional hillshade, slope, aspect, tint.

Panels   : 2 x 2 on the real cached East China DEM (~1 km, Terrarium/Mapzen).
           (a) multidirectional hillshade (4 azimuths, 0-1 greyscale);
           (b) slope in degrees from the true cell spacing (z-factor 1);
           (c) aspect in compass degrees on the cyclic "twilight" ramp
               (0 = north, clockwise; flat cells undefined);
           (d) hypsometric tint blended with the hillshade.
Data     : data/real/east-china/dem/east_china_dem.npz, keys ``elevation``
           (float32, row 0 = south, shape 1290 x 964) and ``extent``
           [lon0, lon1, lat0, lat1]; metadata in the sibling .json. Negative
           values are sea floor; no vertical-datum correction. Cached; this
           script never touches the network.
Mask     : every panel masks elev < 0 to the same light grey, labelled
           "海面/无数据"; aspect additionally masks cells flatter than 0.01
           degree, which have no defined direction.
Derivation: dx/dy from gsvi.terrain.grid_spacing_m on the full grid
           (about 1.05 x 1.43 km at 31.25 N), so slope is physical (z = 1).
           The hillshade is a visual layer with a stated z-factor of 2.
Preset   : cartography (183 x 140 mm); x = longitude, y = latitude, with the
           latitude-corrected aspect (1 / cos 31.25 deg) so the map is not
           stretched. Not a survey product.
Outputs  : examples/real/output/06_east_china_hillshade_slope.{png,pdf}
           plus .qa.json and .meta.json sidecars.
Run      : .venv/bin/python examples/real/06_east_china_hillshade_slope.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.cm import ScalarMappable
from matplotlib.colors import Normalize, to_rgb

from gsvi.palettes import to_cmap
from gsvi.presets import load_preset, matplotlib_rc
from gsvi.render import save_figure
from gsvi.terrain import (
    blend_hillshade,
    grid_spacing_m,
    hillshade,
    hypsometric_tint,
    slope_aspect,
)

PRESET = "cartography"
STEM = ROOT / "examples/real/output/06_east_china_hillshade_slope"
DEM = ROOT / "data/real/east-china/dem/east_china_dem.npz"
DEM_META = ROOT / "data/real/east-china/dem/east_china_dem.json"
TITLE = "华东地形：光照、坡度与坡向（真实 DEM）"
SOURCE = "DEM: Terrarium/Mapzen (AWS Open Data), ~1 km; 仅地形可视化，非测绘成果"
SEA_GRAY = "#e7e7e7"
COAST = "#5c6b70"
HILLSHADE_Z = 2.0  # visual lighting only; slope stays at z = 1
WIDTH_MM, HEIGHT_MM = 183.0, 140.0


def _load_dem() -> tuple[np.ndarray, tuple[float, float, float, float], dict]:
    with np.load(DEM) as payload:
        elevation = np.asarray(payload["elevation"], dtype=float)
        extent = tuple(float(v) for v in payload["extent"])
    meta = json.loads(DEM_META.read_text(encoding="utf-8"))
    return elevation, extent, meta


def _stretch(shade: np.ndarray, land: np.ndarray) -> np.ndarray:
    lo, hi = np.percentile(shade[land], [2.0, 98.0])
    return np.clip((shade - lo) / max(float(hi - lo), 1e-9), 0.0, 1.0)


def _map_axes(fig, x: float, y: float, width: float, height: float, aspect: float):
    ax = fig.add_axes([x, y, width, height])
    ax.set_aspect(aspect, adjustable="box")
    ax.set_facecolor(SEA_GRAY)
    return ax


def _style_map(ax, extent, letter: str):
    lon0, lon1, lat0, lat1 = extent
    ax.set_xlim(lon0, lon1)
    ax.set_ylim(lat0, lat1)
    ax.set_xticks([114, 117, 120, 123])
    ax.set_yticks([24, 28, 32, 36])
    ax.set_xticklabels([f"{v}°E" for v in [114, 117, 120, 123]])
    ax.set_yticklabels([f"{v}°N" for v in [24, 28, 32, 36]])
    ax.tick_params(labelsize=6.5, length=2.2, width=0.5, pad=1.5)
    ax.set_xlabel("经度 (°E)", fontsize=7.5, labelpad=2.0)
    ax.set_ylabel("纬度 (°N)", fontsize=7.5, labelpad=2.0)
    for spine in ax.spines.values():
        spine.set_linewidth(0.6)
        spine.set_edgecolor("#3a3a3a")


def _colorbar(fig, mappable, cax, label: str, ticks, ticklabels=None):
    cb = fig.colorbar(mappable, cax=cax)
    cb.set_label(label, fontsize=7.5, labelpad=3.0)
    cb.set_ticks(ticks)
    if ticklabels is not None:
        cb.set_ticklabels(ticklabels)
    cb.ax.tick_params(labelsize=6.5, length=2.2, width=0.5, pad=1.5)
    cb.ax.grid(False)
    cb.outline.set_visible(True)
    cb.outline.set_linewidth(0.4)
    cb.outline.set_edgecolor("#888888")
    return cb


def main() -> dict:
    elevation, extent, data_meta = _load_dem()
    lon0, lon1, lat0, lat1 = extent
    ny, nx = elevation.shape
    lon = np.linspace(lon0, lon1, nx)
    lat = np.linspace(lat0, lat1, ny)
    lon2d, lat2d = np.meshgrid(lon, lat)
    lat_mid = (lat0 + lat1) / 2.0
    aspect_ratio = 1.0 / np.cos(np.deg2rad(lat_mid))

    land = elevation >= 0.0
    sea = ~land
    land_max = float(elevation[land].max())
    dx, dy = grid_spacing_m(extent, elevation.shape)

    # Gradients use sea level (0 m) at the coast, then the sea is masked out.
    z_fill = np.where(land, elevation, 0.0)
    slope, aspect = slope_aspect(z_fill, dx=dx, dy=dy, z_factor=1.0)
    shade = _stretch(
        hillshade(z_fill, dx=dx, dy=dy, azimuth=315.0, altitude=45.0,
                  z_factor=HILLSHADE_Z, multidirectional=True),
        land,
    )

    tint = hypsometric_tint(
        np.where(land, elevation, np.nan), cmap="gsvi-hypsometric",
        vmin=0.0, vmax=land_max, nan_color=SEA_GRAY,
    )
    rgb = blend_hillshade(tint, shade, alpha=0.45, mode="multiply")
    rgb[sea] = to_rgb(SEA_GRAY)

    slope_vmax = float(np.ceil(slope[land].max()))
    slope_m = np.ma.masked_where(sea, slope)
    aspect_m = np.ma.masked_where(sea | np.isnan(aspect), aspect)
    shade_m = np.ma.masked_where(sea, shade)

    preset = load_preset(PRESET)
    muted = preset.raw["ink"].get("secondary", "#4d4d4d")
    panel_size = preset.raw["font"].get("panel_size", 12)
    cmap_hyp = to_cmap("gsvi-hypsometric")
    cmap_c = to_cmap("twilight")
    cmap_c.set_bad(SEA_GRAY)

    with plt.rc_context(matplotlib_rc(preset)):
        fig = plt.figure(figsize=(WIDTH_MM / 25.4, HEIGHT_MM / 25.4))
        fig.set_layout_engine("none")

        col1, col2 = 0.080, 0.400
        row1, row2 = 0.555, 0.140
        panel_w, panel_h = 0.160, 0.340
        axs = {
            "a": _map_axes(fig, col1, row1, panel_w, panel_h, aspect_ratio),
            "b": _map_axes(fig, col2, row1, panel_w, panel_h, aspect_ratio),
            "c": _map_axes(fig, col1, row2, panel_w, panel_h, aspect_ratio),
            "d": _map_axes(fig, col2, row2, panel_w, panel_h, aspect_ratio),
        }

        # (a) multidirectional illumination, fixed 0-1 greyscale.
        im_a = axs["a"].imshow(
            shade_m, origin="lower", extent=extent, aspect="auto",
            cmap="gray", vmin=0.0, vmax=1.0, interpolation="nearest",
            rasterized=True, zorder=2,
        )
        # (b) physical slope, sequential magnitude, round upper bound.
        im_b = axs["b"].imshow(
            slope_m, origin="lower", extent=extent, aspect="auto",
            cmap=to_cmap("cividis"), vmin=0.0, vmax=slope_vmax,
            interpolation="nearest", rasterized=True, zorder=2,
        )
        # (c) aspect on a cyclic ramp; grey carries sea and flat cells.
        im_c = axs["c"].imshow(
            aspect_m, origin="lower", extent=extent, aspect="auto",
            cmap=cmap_c, vmin=0.0, vmax=360.0, interpolation="nearest",
            rasterized=True, zorder=2,
        )
        # (d) hypsometric tint multiplied with the same hillshade.
        axs["d"].imshow(
            rgb, origin="lower", extent=extent, aspect="auto",
            interpolation="bilinear", rasterized=True, zorder=2,
        )

        # One coastline trace on every panel; mask boundary at 0.5.
        coast_mask = land.astype(float)
        for ax in axs.values():
            ax.contour(
                lon[::2], lat[::2], coast_mask[::2, ::2], levels=[0.5],
                colors=COAST, linewidths=0.35, zorder=3,
            )

        # imshow(aspect="auto") resets the axes aspect; re-apply the
        # latitude-corrected physical aspect after the rasters are placed.
        for ax in axs.values():
            ax.set_aspect(aspect_ratio, adjustable="box")

        for letter, ax in axs.items():
            _style_map(ax, extent, letter)
            # Panel letter inside the map corner, on a small white plate, so
            # it cannot collide with the shared tick labels between rows.
            ax.text(0.015, 0.985, letter, transform=ax.transAxes, ha="left",
                    va="top", fontsize=panel_size, fontweight="bold",
                    color="#1a1a1a", zorder=25,
                    bbox=dict(facecolor="white", edgecolor="none",
                              alpha=0.78, pad=1.0))

        cax_x = {"a": col1 + panel_w + 0.012, "b": col2 + panel_w + 0.012,
                 "c": col1 + panel_w + 0.012, "d": col2 + panel_w + 0.012}
        cax_y = {"a": row1 + 0.026, "b": row1 + 0.026,
                 "c": row2 + 0.026, "d": row2 + 0.026}
        cax_h = panel_h - 0.052
        cax_w = 0.011
        caxes = {
            key: fig.add_axes([cax_x[key], cax_y[key], cax_w, cax_h])
            for key in ("a", "b", "c", "d")
        }

        _colorbar(fig, im_a, caxes["a"], "光照强度 (0–1)", [0.0, 0.5, 1.0])
        _colorbar(fig, im_b, caxes["b"], "坡度 (°)",
                  [0, 5, 10, 15, 20, 25] if slope_vmax >= 25 else
                  np.arange(0, slope_vmax + 1, 5))
        _colorbar(fig, im_c, caxes["c"], "坡向 (°，0 = 北)", [0, 90, 180, 270, 360],
                  ["N", "E", "S", "W", "N"])
        _colorbar(
            fig,
            ScalarMappable(norm=Normalize(0.0, land_max), cmap=cmap_hyp),
            caxes["d"], "海拔 (m)", [0, 1000, 2000, 3000],
        )

        # Right-hand reading column: panel keys, processing, mask semantics.
        fig.text(0.675, 0.828, "面板", ha="left", va="top", fontsize=8,
                 fontweight="bold", color="#1a1a1a")
        fig.text(
            0.675, 0.795,
            "a  多方向山体阴影（0–1）\n"
            "b  坡度（°，由真实像元间距计算）\n"
            "c  坡向（°，0 = 北，顺时针）\n"
            "d  分层设色 + 山体阴影",
            ha="left", va="top", fontsize=6.5, color=muted, linespacing=1.45,
        )
        fig.text(0.675, 0.600, "处理与遮罩", ha="left", va="top", fontsize=8,
                 fontweight="bold", color="#1a1a1a")
        fig.text(
            0.675, 0.567,
            "• 山体阴影：4 方向，z = 2（仅光照）\n"
            "• 坡度/坡向：z = 1，真实间距\n"
            "  dx ≈ 1.05 km，dy ≈ 1.43 km\n"
            "• 灰 = 海面/无数据（DEM < 0；\n"
            "  坡向另含近水平像元）\n"
            "• 平原坡向破碎，方向意义有限\n"
            "• DEM 范围含台湾北端\n"
            "• 无垂直基准改正；海岸线非权威",
            ha="left", va="top", fontsize=6.5, color=muted, linespacing=1.45,
        )

        fig.suptitle(TITLE, fontsize=10.5, fontweight="bold", y=0.981)
        fig.text(
            0.5, 0.937,
            "多方向光照 · 坡度/坡向 · 分层设色；灰色为海面/无数据",
            ha="center", va="center", fontsize=7, color=muted,
        )
        fig.text(0.5, 0.030, SOURCE, ha="center", va="bottom",
                 fontsize=6.3, color=muted)
        fig.text(
            0.5, 0.012,
            f"坡度按 ~1 km 网格计算（dx ≈ {dx / 1000:.2f} km，"
            f"dy ≈ {dy / 1000:.2f} km）· 山体阴影 z = {HILLSHADE_Z:g}（仅光照）"
            " · 海岸线非权威",
            ha="center", va="bottom", fontsize=6.3, color=muted,
        )

        result = save_figure(
            fig, STEM, preset=PRESET, formats=("png", "pdf"),
            meta={
                "title": TITLE,
                "subject": "Hillshade, slope, aspect and hypsometric relief of the real East China DEM",
                "keywords": "East China, DEM, hillshade, slope, aspect, "
                            "hypsometric, Terrarium, Mapzen, real data",
                "script": str(Path(__file__)),
                "canvas_mm": [WIDTH_MM, HEIGHT_MM],
                "axes_geometry": {
                    "x": "longitude (°E), y = latitude (°N), shared extent",
                    "aspect": f"1 / cos({lat_mid:.2f}°) = {aspect_ratio:.3f}",
                    "note": "PlateCarree lon/lat grid, latitude-corrected "
                            "vertical aspect; not a survey projection",
                },
                "hillshade": {
                    "multidirectional": True,
                    "azimuths_deg": [225, 270, 315, 360],
                    "altitude_deg": 45,
                    "z_factor": HILLSHADE_Z,
                    "note": "visual lighting only; not a measured surface",
                    "contrast_stretch": "2-98 percentile on land",
                },
                "derivatives": {
                    "z_factor": 1.0,
                    "dx_m": round(dx, 1),
                    "dy_m": round(dy, 1),
                    "slope_max_deg": round(float(slope[land].max()), 2),
                    "slope_median_deg": round(float(np.median(slope[land])), 2),
                    "aspect_undefined_below_slope_deg": 0.01,
                    "flat_land_cells": int(np.isnan(aspect[land]).sum()),
                },
                "mask": {
                    "rule": "elev < 0 masked to #e7e7e7",
                    "aspect_flat": "undefined aspect cells share the same grey",
                    "note": "sea floor is not bathymetry",
                },
                "data": {
                    "synthetic": False,
                    "source": data_meta.get("source"),
                    "url": data_meta.get("url"),
                    "resolution_m": data_meta.get("approximate_resolution_m"),
                    "vertical_units": data_meta.get("vertical_units"),
                    "license": data_meta.get("license"),
                    "retrieved": data_meta.get("retrieved"),
                    "extent": list(extent),
                    "shape": [ny, nx],
                    "land_max_m": round(land_max, 1),
                    "provenance": SOURCE,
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
