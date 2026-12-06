"""South China terrain as a warm hypsometric 2.5D surface from the real DEM.

Chart    : orthographic 3D surface of the South China DEM (Terrarium/Mapzen
           tiles, ~1.1 km), land only, warm hypsometric face colours and
           LightSource illumination (azimuth 315 deg, altitude 45 deg). A flat
           pale sand plane at 0 m gives coastal context without inventing
           bathymetry; the 0 m land-mask edge is the coastline. Vertical
           exaggeration VE = 30 is carried by the axes box and stated on the
           z axis and in the subtitle.
Data     : data/real/south-china/dem/south_china_dem.npz, keys ``elevation``
           (float32, row 0 = south, shape 867 x 1456) and ``extent``
           [lon0, lon1, lat0, lat1]; metadata in the sibling .json. Negative
           values are sea floor; no vertical-datum correction. Cached by
           scripts/fetch_south_china.py; this script never touches the network.
Sampling : every 4th row/column -> 217 x 364 samples (~4.4 km cells).
Preset   : nature (183 x 140 mm), warm palette.
Outputs  : examples/south-china/output/03_south_china_terrain_2p5d.{png,pdf}
           plus sidecars.
Run      : .venv/bin/python examples/south-china/03_south_china_terrain_2p5d.py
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
from matplotlib.colors import LightSource, Normalize, to_rgb

import _data as data
import _style as style
from gsvi.presets import matplotlib_rc
from gsvi.render import save_figure
from gsvi.terrain import blend_hillshade, grid_spacing_m

PRESET = "nature"
STEM = ROOT / "examples/south-china/output/03_south_china_terrain_2p5d"
TITLE = "华南地形 2.5D（真实 DEM）"
VE = 30.0
STEP = 4
SEA_COLOR = "#e6e0d4"
COAST_COLOR = "#7a5a44"
SOURCE = "DEM: Terrarium/Mapzen (AWS Open Data), ~1.1 km; 仅地形可视化，非测绘成果"


def main() -> None:
    elevation, extent, data_meta = data.load_dem()
    lon0, lon1, lat0, lat1 = extent
    ny, nx = elevation.shape
    lon = np.linspace(lon0, lon1, nx)
    lat = np.linspace(lat0, lat1, ny)

    z = elevation[::STEP, ::STEP]
    lon_ds = lon[::STEP]
    lat_ds = lat[::STEP]
    ny_ds, nx_ds = z.shape
    land = z >= 0.0
    land_min = float(z[land].min())
    land_max = float(z[land].max())

    z_display = np.where(land, z, 0.0)
    z_km = z_display / 1000.0
    z_top_km = float(np.ceil(land_max / 1000.0))

    dx, dy = grid_spacing_m(extent, z.shape)
    tint = style.hypsometric_tint(
        np.where(land, z, np.nan), vmin=land_min, vmax=land_max,
        nan_color=SEA_COLOR,
    )
    light = LightSource(azdeg=315.0, altdeg=45.0)
    shade = light.hillshade(
        np.where(land, z, 0.0), vert_exag=VE, dx=dx, dy=dy, fraction=1.0,
    )
    lo, hi = np.percentile(shade[land], [2.0, 98.0])
    shade = np.clip((shade - lo) / max(float(hi - lo), 1e-9), 0.0, 1.0)
    rgb = blend_hillshade(tint, shade, alpha=0.38, mode="multiply")
    rgb[~land] = to_rgb(SEA_COLOR)

    norm = Normalize(vmin=land_min, vmax=land_max)
    lon_grid, lat_grid = np.meshgrid(lon_ds, lat_ds)

    x_span = (lon1 - lon0) * 111.32 * np.cos(np.deg2rad((lat0 + lat1) / 2.0))
    y_span = (lat1 - lat0) * 110.57

    rc = matplotlib_rc(PRESET)
    rc["figure.constrained_layout.use"] = False
    with plt.rc_context(rc):
        fig = plt.figure(figsize=(183 / 25.4, 140 / 25.4), facecolor=style.PAPER)
        ax = fig.add_axes([0.02, 0.085, 0.76, 0.80], projection="3d")
        ax.set_proj_type("ortho")
        ax.set_facecolor(style.PAPER)

        ax.plot_surface(
            lon_grid, lat_grid, z_km, facecolors=rgb, rstride=1, cstride=1,
            linewidth=0.0, antialiased=False, shade=False,
        )
        ax.contour(
            lon_grid, lat_grid, land.astype(float), levels=[0.5],
            zdir="z", offset=0.002, colors=COAST_COLOR, linewidths=0.45,
        )

        ax.set_box_aspect((x_span, y_span, z_top_km * VE), zoom=1.42)
        ax.set_xlim(lon0, lon1)
        ax.set_ylim(lat0, lat1)
        ax.set_zlim(0.0, z_top_km)
        ax.set_xticks([110, 115, 120])
        ax.set_yticks([18, 22, 26])
        ax.set_zticks([0, 3])
        ax.set_zticklabels([])
        ax.zaxis.set_tick_params(pad=-6)
        ax.zaxis._axinfo["juggled"] = (0, 1, 2)

        ax.set_xlabel("经度 (°E)", labelpad=10)
        ax.set_ylabel("")
        ax.view_init(elev=24, azim=-60)
        fig.text(0.044, 0.52, f"海拔 z（km，垂直夸张 ×{VE:g}）", rotation=90,
                 ha="center", va="center", fontsize=7.0, color=style.INK)

        for axis in (ax.xaxis, ax.yaxis, ax.zaxis):
            axis.pane.set_facecolor((1.0, 1.0, 1.0, 0.0))
            axis.pane.set_edgecolor("#d8cdbd")
            axis._axinfo["grid"]["color"] = (0.88, 0.83, 0.76, 0.7)

        sm = ScalarMappable(norm=norm, cmap=style.HYPSOMETRIC_CMAP)
        sm.set_array([])
        cax = fig.add_axes([0.915, 0.285, 0.016, 0.49])
        cbar = fig.colorbar(sm, cax=cax)
        cbar.set_label("Elevation (m)", labelpad=6)
        cbar.set_ticks([0, 500, 1000, 1500, 2000, 2500, 3000])
        cbar.ax.tick_params(labelsize=7, length=2.5, width=0.5, pad=2)
        cbar.outline.set_linewidth(0.4)
        cbar.outline.set_edgecolor("#a89880")

        fig.text(0.5, 0.972, TITLE, ha="center", va="top", fontsize=9,
                 fontweight="bold", color=style.INK)
        fig.text(
            0.5, 0.936,
            f"垂直夸张 VE = {VE:g}  ·  降采样 {nx_ds}×{ny_ds}"
            f"（约 4.4 km 网格，原始 ~1.1 km）  ·  "
            "两广丘陵 / 海南岛 / 武夷山地形对比",
            ha="center", va="center", fontsize=7, color=style.MUTED,
        )
        fig.text(0.5, 0.030, SOURCE, ha="center", va="bottom",
                 fontsize=6.3, color=style.MUTED)
        fig.text(
            0.5, 0.012,
            "无垂直基准改正  ·  负值为海底，图内仅以 0 m 平面示意  ·  "
            "范围含越南北部、台湾海峡与部分南海海域",
            ha="center", va="bottom", fontsize=6.3, color=style.MUTED,
        )

        result = save_figure(
            fig, STEM, preset=PRESET, formats=("png", "pdf"),
            meta={
                "title": TITLE,
                "subject": "2.5D warm hypsometric terrain surface of the real South China DEM",
                "keywords": "South China, DEM, Terrarium, Mapzen, 2.5D terrain, "
                            "hypsometric, warm palette",
                "script": str(Path(__file__)),
                "vertical_exaggeration": VE,
                "vertical_units": "km (z surface, VE x30), m (colour bar)",
                "camera": {"elevation_deg": 24, "azimuth_deg": -60,
                           "projection": "orthographic"},
                "sampling": {
                    "source_shape": [ny, nx],
                    "display_shape": [ny_ds, nx_ds],
                    "step": STEP,
                    "cell_km": [round(dx / 1000.0, 2), round(dy / 1000.0, 2)],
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
                    "land_min_m": round(land_min, 1),
                    "land_max_m": round(land_max, 1),
                    "provenance": SOURCE,
                },
            },
        )
        plt.close(fig)

    print(result["qa"]["verdict"], result["files"])


if __name__ == "__main__":
    main()
