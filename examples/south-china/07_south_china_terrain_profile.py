"""South China terrain profiles from the real DEM, with a locator map.

Panels
    (a) locator: warm hillshade of the South China DEM with the four
        province outlines and the two transect lines (A-A', B-B').
    (b) west-east profile A-A' along 24.8 N from 104.6 to 120.2 E.
    (c) south-north profile B-B' along 110.5 E from 17.7 to 27.3 N.
Data    : data/real/south-china/dem/south_china_dem.npz (~1.1 km Terrarium
          DEM, Mapzen/AWS Open Data); Natural Earth 1:10m provinces.
Preset  : cartography (183 x 150 mm), warm palette.
Outputs : examples/south-china/output/07_south_china_terrain_profile.{png,pdf}
          plus sidecars.
Run     : .venv/bin/python examples/south-china/07_south_china_terrain_profile.py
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
from matplotlib.colors import Normalize, to_rgb

import _data as data
import _style as style
from gsvi.gradients import gradient_fill_between
from gsvi.presets import load_preset, matplotlib_rc
from gsvi.render import save_figure
from gsvi.terrain import blend_hillshade, grid_spacing_m, hillshade, terrain_profile

PRESET = "cartography"
STEM = ROOT / "examples/south-china/output/07_south_china_terrain_profile"
TITLE = "华南地形剖面（真实 DEM）"
SOURCE = "DEM: Terrarium/Mapzen (AWS Open Data), ~1.1 km; 仅地形可视化，非测绘成果"
SEA_COLOR = "#e8e2d6"
COAST = "#7a5a44"
TRANSECT_A = ((104.6, 24.8), (120.2, 24.8))
TRANSECT_B = ((110.5, 17.7), (110.5, 27.3))
WIDTH_MM, HEIGHT_MM = 183.0, 150.0


def _panel_letter(ax, letter: str) -> None:
    ax.text(0.012, 0.975, letter, transform=ax.transAxes, fontsize=11,
            fontweight="bold", ha="left", va="top", color=style.INK,
            zorder=30,
            bbox=dict(facecolor=style.PAPER, edgecolor="none",
                      alpha=0.85, pad=1.0))


def _style_profile(ax, result, title: str, letter: str) -> None:
    distance = result["distance_km"]
    elevation = np.maximum(result["elevation"], 0.0)
    ax.set_facecolor(style.PAPER)
    gradient_fill_between(
        ax, distance, elevation, cmap=style.HYPSOMETRIC_CMAP,
        alpha=0.92, zorder=1,
    )
    ax.plot(distance, elevation, color=style.ACCENTS[0], linewidth=1.0,
            zorder=2)
    peak = int(np.argmax(elevation))
    ax.scatter([distance[peak]], [elevation[peak]], s=18,
               color=style.ACCENTS[0], edgecolor="white", linewidth=0.6,
               zorder=4)
    ax.annotate(
        f"最高点 {elevation[peak]:.0f} m\n"
        f"({result['lon'][peak]:.2f}°E, {result['lat'][peak]:.2f}°N)",
        xy=(distance[peak], elevation[peak]),
        xytext=(6, -16), textcoords="offset points",
        fontsize=6.0, color=style.INK, zorder=5,
        arrowprops=dict(arrowstyle="-", color=style.ACCENTS[0],
                        linewidth=0.6),
    )
    ax.set_xlim(0, distance[-1])
    ax.set_ylim(0, max(300.0, elevation.max() * 1.18))
    ax.set_xlabel("沿线距离 (km)")
    ax.set_ylabel("海拔 (m)")
    ax.set_title(title, fontsize=8, pad=4, loc="left", color=style.INK)
    ax.tick_params(labelsize=6.2)
    ax.grid(color="#e8dfcf", linewidth=0.35)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    _panel_letter(ax, letter)


def main() -> None:
    elevation, extent, meta = data.load_dem()
    provinces = data.load_provinces()
    lon0, lon1, lat0, lat1 = extent
    ny, nx = elevation.shape
    lon = np.linspace(lon0, lon1, nx)
    lat = np.linspace(lat0, lat1, ny)

    land = elevation >= 0.0
    land_max = float(elevation[land].max())
    dx, dy = grid_spacing_m(extent, elevation.shape)
    z_fill = np.where(land, elevation, 0.0)
    shade = hillshade(z_fill, dx=dx, dy=dy, azimuth=315.0, altitude=45.0,
                      z_factor=2.0, multidirectional=True)
    lo, hi = np.percentile(shade[land], [2.0, 98.0])
    shade = np.clip((shade - lo) / max(float(hi - lo), 1e-9), 0.0, 1.0)
    tint = style.hypsometric_tint(
        np.where(land, elevation, np.nan), vmin=0.0, vmax=land_max,
        nan_color=SEA_COLOR,
    )
    rgb = blend_hillshade(tint, shade, alpha=0.40, mode="multiply")
    rgb[~land] = to_rgb(SEA_COLOR)

    profile_a = terrain_profile(elevation, extent, *TRANSECT_A, n=500)
    profile_b = terrain_profile(elevation, extent, *TRANSECT_B, n=500)

    preset = load_preset(PRESET)
    muted = style.MUTED
    aspect_ratio = 1.0 / np.cos(np.deg2rad((lat0 + lat1) / 2.0))

    with plt.rc_context(matplotlib_rc(preset)):
        fig = plt.figure(figsize=(WIDTH_MM / 25.4, HEIGHT_MM / 25.4),
                         facecolor=style.PAPER)
        fig.set_layout_engine("none")

        # ---- locator map --------------------------------------------------
        ax_map = fig.add_axes([0.050, 0.435, 0.340, 0.295],
                              facecolor=SEA_COLOR)
        ax_map.imshow(rgb, origin="lower", extent=extent, aspect="auto",
                      interpolation="bilinear", rasterized=True, zorder=1)
        ax_map.set_aspect(aspect_ratio, adjustable="box")
        provinces.boundary.plot(ax=ax_map, color="#5a4a3a",
                                linewidth=0.45, zorder=2)
        line_kw = dict(color=style.ACCENTS[0], linewidth=0.9, zorder=4)
        ax_map.plot([TRANSECT_A[0][0], TRANSECT_A[1][0]],
                    [TRANSECT_A[0][1], TRANSECT_A[0][1]], **line_kw)
        ax_map.plot([TRANSECT_B[0][0], TRANSECT_B[1][0]],
                    [TRANSECT_B[0][1], TRANSECT_B[1][1]],
                    color=style.ACCENTS[1], linewidth=0.9, zorder=4)
        for label, xy, offset in (
            ("A", (TRANSECT_A[0][0], 24.8), (3, 3)),
            ("A′", (TRANSECT_A[1][0], 24.8), (-22, -12)),
            ("B", (110.5, TRANSECT_B[0][1]), (3, 2)),
            ("B′", (110.5, TRANSECT_B[1][1]), (3, -8)),
        ):
            ax_map.annotate(label, xy=xy, xytext=offset,
                            textcoords="offset points", fontsize=6.4,
                            fontweight="bold", color=style.INK, zorder=6,
                            path_effects=None)
        ax_map.set_xlim(lon0, lon1)
        ax_map.set_ylim(lat0, lat1)
        ax_map.set_xticks([105, 110, 115, 120])
        ax_map.set_yticks([18, 21, 24, 27])
        ax_map.set_xticklabels([f"{v}°E" for v in [105, 110, 115, 120]])
        ax_map.set_yticklabels([f"{v}°N" for v in [18, 21, 24, 27]])
        ax_map.tick_params(labelsize=6.0, length=2.0, pad=1.2)
        ax_map.set_xlabel("经度 (°E)", fontsize=6.6, labelpad=1.5)
        ax_map.set_ylabel("纬度 (°N)", fontsize=6.6, labelpad=1.5)
        for spine in ax_map.spines.values():
            spine.set_linewidth(0.6)
            spine.set_edgecolor("#5a4a3a")
        _panel_letter(ax_map, "a")

        # ---- profiles -----------------------------------------------------
        ax_a = fig.add_axes([0.465, 0.565, 0.495, 0.275])
        _style_profile(
            ax_a, profile_a,
            "A–A′：24.8°N 东西向剖面（桂西—两广丘陵—粤东—闽南）",
            "b",
        )
        ax_b = fig.add_axes([0.465, 0.155, 0.495, 0.275])
        _style_profile(
            ax_b, profile_b,
            "B–B′：110.5°E 南北向剖面（海南岛—雷州半岛—广西—南岭）",
            "c",
        )

        fig.text(0.052, 0.365, "剖面摘要", ha="left", va="top",
                 fontsize=7.2, fontweight="bold", color=style.INK)
        fig.text(
            0.052, 0.338,
            f"A–A′  东西向 24.8°N · 104.6–120.2°E\n"
            f"        长 {profile_a['distance_km'][-1]:.0f} km · "
            f"最高 {profile_a['elevation'].max():.0f} m\n"
            f"B–B′  南北向 110.5°E · 17.7–27.3°N\n"
            f"        长 {profile_b['distance_km'][-1]:.0f} km · "
            f"最高 {profile_b['elevation'].max():.0f} m",
            ha="left", va="top", fontsize=6.3, color=muted, linespacing=1.5,
        )
        fig.text(0.5, 0.972, TITLE, ha="center", va="top", fontsize=9.5,
                 fontweight="bold", color=style.INK)
        fig.text(0.5, 0.940,
                 "双线性采样 · 距离为 Haversine 沿线距离 · 海面按 0 m 显示",
                 ha="center", va="center", fontsize=7, color=muted)
        fig.text(0.045, 0.028, SOURCE, ha="left", va="bottom",
                 fontsize=6.2, color=muted)
        fig.text(0.045, 0.010,
                 "无垂直基准改正 · 剖面经过 DEM 重采样，不代表测量断面 · 省界为示意性数据",
                 ha="left", va="bottom", fontsize=6.2, color=muted)

        result = save_figure(
            fig, STEM, preset=PRESET, formats=("png", "pdf"),
            meta={
                "title": TITLE,
                "subject": "South China west-east and south-north terrain "
                           "profiles from a real Terrarium DEM",
                "keywords": "South China, DEM, terrain profile, transect, "
                            "hillshade, warm palette, Terrarium, Mapzen",
                "script": str(Path(__file__)),
                "canvas_mm": [WIDTH_MM, HEIGHT_MM],
                "profiles": {
                    "A-A'": {
                        "start": list(TRANSECT_A[0]),
                        "end": list(TRANSECT_A[1]),
                        "samples": 500,
                        "distance_km": round(float(profile_a["distance_km"][-1]), 1),
                        "max_elevation_m": round(float(profile_a["elevation"].max()), 1),
                    },
                    "B-B'": {
                        "start": list(TRANSECT_B[0]),
                        "end": list(TRANSECT_B[1]),
                        "samples": 500,
                        "distance_km": round(float(profile_b["distance_km"][-1]), 1),
                        "max_elevation_m": round(float(profile_b["elevation"].max()), 1),
                    },
                },
                "data": {
                    "synthetic": False,
                    "source": meta.get("source"),
                    "url": meta.get("url"),
                    "resolution_m": meta.get("approximate_resolution_m"),
                    "vertical_units": meta.get("vertical_units"),
                    "license": meta.get("license"),
                    "retrieved": meta.get("retrieved"),
                    "extent": list(extent),
                    "shape": [ny, nx],
                    "provenance": SOURCE,
                },
            },
        )
        plt.close(fig)

    print(result["qa"]["verdict"], result["files"])


if __name__ == "__main__":
    main()
