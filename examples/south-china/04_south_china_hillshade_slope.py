"""South China relief analysis: hillshade, slope, aspect and warm tint.

Panels   : 2 x 2 on the real South China DEM (~1.1 km, Terrarium/Mapzen).
           (a) multidirectional hillshade (4 azimuths, 0-1 greyscale);
           (b) slope in degrees from the true cell spacing (z-factor 1);
           (c) aspect in compass degrees on the cyclic "twilight" ramp
               (0 = north, clockwise; flat cells undefined);
           (d) warm hypsometric tint blended with the hillshade.
Data     : data/real/south-china/dem/south_china_dem.npz, keys ``elevation``
           (float32, row 0 = south, shape 867 x 1456) and ``extent``
           [lon0, lon1, lat0, lat1]; metadata in the sibling .json. Negative
           values are sea floor; no vertical-datum correction. Cached; this
           script never touches the network.
Mask     : every panel masks elev < 0 to the same warm grey, labelled
           "海面/无数据"; aspect additionally masks cells flatter than 0.01
           degree, which have no defined direction.
Preset   : cartography (183 x 140 mm), warm palette.
Outputs  : examples/south-china/output/04_south_china_hillshade_slope.{png,pdf}
           plus sidecars.
Run      : .venv/bin/python examples/south-china/04_south_china_hillshade_slope.py
"""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(HERE))

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.cm import ScalarMappable
from matplotlib.colors import LinearSegmentedColormap, Normalize, to_rgb

import _data as data
import _style as style
from gsvi.palettes import to_cmap
from gsvi.presets import load_preset, matplotlib_rc
from gsvi.render import save_figure
from gsvi.terrain import blend_hillshade, grid_spacing_m, hillshade, slope_aspect

PRESET = "cartography"
STEM = ROOT / "examples/south-china/output/04_south_china_hillshade_slope"
TITLE = "华南地形：光照、坡度与坡向（真实 DEM）"
SOURCE = "DEM: Terrarium/Mapzen (AWS Open Data), ~1.1 km; 仅地形可视化，非测绘成果"
SEA_GRAY = "#e8e2d6"
COAST = "#7a5a44"
HILLSHADE_Z = 2.0
WIDTH_MM, HEIGHT_MM = 183.0, 140.0


def _stretch(shade: np.ndarray, land: np.ndarray) -> np.ndarray:
    lo, hi = np.percentile(shade[land], [2.0, 98.0])
    return np.clip((shade - lo) / max(float(hi - lo), 1e-9), 0.0, 1.0)


def _map_axes(fig, x, y, width, height, aspect):
    ax = fig.add_axes([x, y, width, height], facecolor=style.PAPER)
    ax.set_aspect(aspect, adjustable="box")
    return ax


def _style_map(ax, extent):
    lon0, lon1, lat0, lat1 = extent
    ax.set_xlim(lon0, lon1)
    ax.set_ylim(lat0, lat1)
    ax.set_xticks([105, 110, 115, 120])
    ax.set_yticks([18, 21, 24, 27])
    ax.set_xticklabels([f"{v}°E" for v in [105, 110, 115, 120]])
    ax.set_yticklabels([f"{v}°N" for v in [18, 21, 24, 27]])
    ax.tick_params(labelsize=6.2, length=2.2, width=0.5, pad=1.5)
    ax.set_xlabel("经度 (°E)", fontsize=7.2, labelpad=2.0)
    ax.set_ylabel("纬度 (°N)", fontsize=7.2, labelpad=2.0)
    for spine in ax.spines.values():
        spine.set_linewidth(0.6)
        spine.set_edgecolor("#5a4a3a")


def _colorbar(fig, mappable, cax, label, ticks, ticklabels=None):
    cb = fig.colorbar(mappable, cax=cax, orientation="horizontal")
    cb.set_label(label, fontsize=6.4, labelpad=1.5)
    cb.set_ticks(ticks)
    if ticklabels is not None:
        cb.set_ticklabels(ticklabels)
    cb.ax.tick_params(labelsize=6.2, length=2.2, width=0.5, pad=1.5)
    cb.outline.set_visible(True)
    cb.outline.set_linewidth(0.4)
    cb.outline.set_edgecolor("#a89880")
    return cb


def main() -> None:
    elevation, extent, data_meta = data.load_dem()
    lon0, lon1, lat0, lat1 = extent
    ny, nx = elevation.shape
    lon = np.linspace(lon0, lon1, nx)
    lat = np.linspace(lat0, lat1, ny)
    lat_mid = (lat0 + lat1) / 2.0
    aspect_ratio = 1.0 / np.cos(np.deg2rad(lat_mid))

    land = elevation >= 0.0
    sea = ~land
    land_max = float(elevation[land].max())
    dx, dy = grid_spacing_m(extent, elevation.shape)

    z_fill = np.where(land, elevation, 0.0)
    slope, aspect = slope_aspect(z_fill, dx=dx, dy=dy, z_factor=1.0)
    shade = _stretch(
        hillshade(z_fill, dx=dx, dy=dy, azimuth=315.0, altitude=45.0,
                  z_factor=HILLSHADE_Z, multidirectional=True),
        land,
    )

    tint = style.hypsometric_tint(
        np.where(land, elevation, np.nan), vmin=0.0, vmax=land_max,
        nan_color=SEA_GRAY,
    )
    rgb = blend_hillshade(tint, shade, alpha=0.45, mode="multiply")
    rgb[sea] = to_rgb(SEA_GRAY)

    slope_vmax = float(np.ceil(slope[land].max()))
    slope_m = np.ma.masked_where(sea, slope)
    aspect_m = np.ma.masked_where(sea | np.isnan(aspect), aspect)
    shade_m = np.ma.masked_where(sea, shade)

    preset = load_preset(PRESET)
    muted = style.MUTED
    panel_size = preset.raw["font"].get("panel_size", 12)
    cmap_aspect = LinearSegmentedColormap.from_list(
        "gsvi-warm-aspect",
        ["#7d1017", "#f04e2a", "#ffc247", "#fff3cf", "#7d1017"],
    )
    cmap_aspect.set_bad(SEA_GRAY)
    cmap_slope = style.SLOPE_CMAP

    with plt.rc_context(matplotlib_rc(preset)):
        fig = plt.figure(figsize=(WIDTH_MM / 25.4, HEIGHT_MM / 25.4),
                         facecolor=style.PAPER)
        fig.set_layout_engine("none")

        col1, col2 = 0.050, 0.405
        row1, row2 = 0.615, 0.215
        panel_w, panel_h = 0.300, 0.265
        axs = {
            "a": _map_axes(fig, col1, row1, panel_w, panel_h, aspect_ratio),
            "b": _map_axes(fig, col2, row1, panel_w, panel_h, aspect_ratio),
            "c": _map_axes(fig, col1, row2, panel_w, panel_h, aspect_ratio),
            "d": _map_axes(fig, col2, row2, panel_w, panel_h, aspect_ratio),
        }

        im_a = axs["a"].imshow(
            shade_m, origin="lower", extent=extent, aspect="auto",
            cmap="gray", vmin=0.0, vmax=1.0, interpolation="nearest",
            rasterized=True, zorder=2,
        )
        im_b = axs["b"].imshow(
            slope_m, origin="lower", extent=extent, aspect="auto",
            cmap=cmap_slope, vmin=0.0, vmax=slope_vmax,
            interpolation="nearest", rasterized=True, zorder=2,
        )
        im_c = axs["c"].imshow(
            aspect_m, origin="lower", extent=extent, aspect="auto",
            cmap=cmap_aspect, vmin=0.0, vmax=360.0,
            interpolation="nearest", rasterized=True, zorder=2,
        )
        axs["d"].imshow(
            rgb, origin="lower", extent=extent, aspect="auto",
            interpolation="bilinear", rasterized=True, zorder=2,
        )

        coast_mask = land.astype(float)
        for ax in axs.values():
            ax.contour(
                lon[::3], lat[::3], coast_mask[::3, ::3], levels=[0.5],
                colors=COAST, linewidths=0.35, zorder=3,
            )
            ax.set_aspect(aspect_ratio, adjustable="box")
            _style_map(ax, extent)

        for letter, ax in axs.items():
            ax.text(0.015, 0.975, letter, transform=ax.transAxes, ha="left",
                    va="top", fontsize=panel_size, fontweight="bold",
                    color=style.INK, zorder=25,
                    bbox=dict(facecolor=style.PAPER, edgecolor="none",
                              alpha=0.82, pad=1.0))

        cax_w, cax_h = 0.215, 0.009
        caxes = {
            "a": fig.add_axes([col1 + 0.010, row1 - 0.062, cax_w, cax_h]),
            "b": fig.add_axes([col2 + 0.010, row1 - 0.062, cax_w, cax_h]),
            "c": fig.add_axes([col1 + 0.010, row2 - 0.062, cax_w, cax_h]),
            "d": fig.add_axes([col2 + 0.010, row2 - 0.062, cax_w, cax_h]),
        }

        _colorbar(fig, im_a, caxes["a"], "光照强度 (0–1)", [0.0, 0.5, 1.0])
        _colorbar(fig, im_b, caxes["b"], "坡度 (°)",
                  [0, 10, 20, 30] if slope_vmax >= 30 else
                  np.arange(0, slope_vmax + 1, 5))
        _colorbar(fig, im_c, caxes["c"], "坡向 (°，0 = 北)", [0, 90, 180, 270, 360],
                  ["N", "E", "S", "W", "N"])
        _colorbar(
            fig,
            ScalarMappable(norm=Normalize(0.0, land_max),
                           cmap=style.HYPSOMETRIC_CMAP),
            caxes["d"], "海拔 (m)", [0, 1000, 2000, 3000],
        )

        # Right-hand reading column.
        tx = 0.750
        fig.text(tx, 0.850, "面板", ha="left", va="top", fontsize=8,
                 fontweight="bold", color=style.INK)
        fig.text(
            tx, 0.817,
            "a  多方向山体阴影（0–1）\n"
            "b  坡度（°，真实像元间距）\n"
            "c  坡向（°，0 = 北，顺时针）\n"
            "d  暖色分层设色 + 山体阴影",
            ha="left", va="top", fontsize=6.4, color=muted, linespacing=1.45,
        )
        fig.text(tx, 0.610, "处理与遮罩", ha="left", va="top", fontsize=8,
                 fontweight="bold", color=style.INK)
        fig.text(
            tx, 0.577,
            "• 山体阴影：4 方向，z = 2（仅光照）\n"
            "• 坡度/坡向：z = 1，真实间距\n"
            f"  dx ≈ {dx / 1000:.2f} km，dy ≈ {dy / 1000:.2f} km\n"
            "• 暖灰 = 海面/无数据（DEM < 0；\n"
            "  坡向另含近水平像元）\n"
            "• 平原坡向破碎，方向意义有限\n"
            "• 无垂直基准改正；海岸线非权威",
            ha="left", va="top", fontsize=6.4, color=muted, linespacing=1.45,
        )

        fig.text(0.5, 0.972, TITLE, ha="center", va="top", fontsize=10,
                 fontweight="bold", color=style.INK)
        fig.text(0.5, 0.936,
                 "多方向光照 · 坡度/坡向 · 暖色分层设色；暖灰为海面/无数据",
                 ha="center", va="center", fontsize=7, color=muted)
        fig.text(0.5, 0.030, SOURCE, ha="center", va="bottom",
                 fontsize=6.2, color=muted)
        fig.text(
            0.5, 0.012,
            f"坡度按 ~1.1 km 网格计算（dx ≈ {dx / 1000:.2f} km，"
            f"dy ≈ {dy / 1000:.2f} km）· 山体阴影 z = {HILLSHADE_Z:g}（仅光照）"
            " · 海岸线非权威",
            ha="center", va="bottom", fontsize=6.2, color=muted,
        )

        result = save_figure(
            fig, STEM, preset=PRESET, formats=("png", "pdf"),
            meta={
                "title": TITLE,
                "subject": "Hillshade, slope, aspect and warm hypsometric relief "
                           "of the real South China DEM",
                "keywords": "South China, DEM, hillshade, slope, aspect, "
                            "hypsometric, warm palette, Terrarium, Mapzen",
                "script": str(Path(__file__)),
                "canvas_mm": [WIDTH_MM, HEIGHT_MM],
                "axes_geometry": {
                    "x": "longitude (°E), y = latitude (°N), shared extent",
                    "aspect": f"1 / cos({lat_mid:.2f}°) = {aspect_ratio:.3f}",
                },
                "hillshade": {
                    "multidirectional": True,
                    "azimuths_deg": [225, 270, 315, 360],
                    "altitude_deg": 45,
                    "z_factor": HILLSHADE_Z,
                    "contrast_stretch": "2-98 percentile on land",
                },
                "derivatives": {
                    "z_factor": 1.0,
                    "dx_m": round(dx, 1),
                    "dy_m": round(dy, 1),
                    "slope_max_deg": round(float(slope[land].max()), 2),
                    "slope_median_deg": round(float(np.median(slope[land])), 2),
                    "flat_land_cells": int(np.isnan(aspect[land]).sum()),
                },
                "mask": {
                    "rule": "elev < 0 masked to #e8e2d6",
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

    print(result["qa"]["verdict"], result["files"])


if __name__ == "__main__":
    main()
