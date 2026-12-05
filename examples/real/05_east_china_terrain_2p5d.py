"""East China terrain as a hypsometric 2.5D surface from the real cached DEM.

Chart    : orthographic 3D surface of the East China DEM (Terrarium/Mapzen
           tiles, ~1 km), land only, hypsometric face colours and LightSource
           illumination (azimuth 315 deg, altitude 45 deg). A flat pale-blue
           sea plane at 0 m gives coastal context without inventing bathy-
           metry; the 0 m land-mask edge is the coastline. Vertical
           exaggeration VE = 30 is carried by the axes box and stated on the
           z axis and in the subtitle. Scalar bar "Elevation (m)" spans the
           land range (0-2937 m; the high ground in the north-west corner is
           the Taihang edge of the tile box, not the East China plain; the tile
           box also clips the northern tip of Taiwan).
Data     : data/real/east-china/dem/east_china_dem.npz, keys ``elevation``
           (float32, row 0 = south, shape 1290 x 964) and ``extent``
           [lon0, lon1, lat0, lat1]; metadata in the sibling .json. Negative
           values are sea floor; no vertical-datum correction. Cached by
           scripts/fetch_real_data.py; this script never touches the network.
Sampling : every 4th row/column -> 323 x 241 samples (~240 lon x 320 lat,
           step 4), keeping the source lon/lat proportion; ~4.2 x 5.7 km cells.
Preset   : nature (183 x 140 mm).
Outputs  : examples/real/output/05_east_china_terrain_2p5d.{png,pdf}
           plus .qa.json and .meta.json sidecars.
Run      : .venv/bin/python examples/real/05_east_china_terrain_2p5d.py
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
from matplotlib.colors import LightSource, Normalize, to_rgb

from gsvi.palettes import to_cmap
from gsvi.presets import matplotlib_rc
from gsvi.render import save_figure
from gsvi.terrain import blend_hillshade, grid_spacing_m, hypsometric_tint

PRESET = "nature"
STEM = ROOT / "examples/real/output/05_east_china_terrain_2p5d"
DEM = ROOT / "data/real/east-china/dem/east_china_dem.npz"
DEM_META = ROOT / "data/real/east-china/dem/east_china_dem.json"
TITLE = "华东地形 2.5D（真实 DEM）"
VE = 30.0
STEP = 4  # 1290 x 964 -> 323 x 241 samples, about 240 lon x 320 lat
SEA_COLOR = "#dce8ee"
COAST_COLOR = "#3f6273"
SOURCE = "DEM: Terrarium/Mapzen (AWS Open Data), ~1 km; 仅地形可视化，非测绘成果"


def _load_dem() -> tuple[np.ndarray, tuple[float, float, float, float], dict]:
    with np.load(DEM) as payload:
        elevation = np.asarray(payload["elevation"], dtype=float)
        extent = tuple(float(v) for v in payload["extent"])
    meta = json.loads(DEM_META.read_text(encoding="utf-8"))
    return elevation, extent, meta


def main() -> dict:
    elevation, extent, data_meta = _load_dem()
    lon0, lon1, lat0, lat1 = extent
    ny, nx = elevation.shape
    lon = np.linspace(lon0, lon1, nx)
    lat = np.linspace(lat0, lat1, ny)

    # Every 4th sample keeps the source lon/lat proportion: 323 rows (lat) x
    # 241 columns (lon), close to the requested 240 x 320 grid.
    z = elevation[::STEP, ::STEP]
    lon_ds = lon[::STEP]
    lat_ds = lat[::STEP]
    ny_ds, nx_ds = z.shape
    land = z >= 0.0
    land_min = float(z[land].min())
    land_max = float(z[land].max())

    # Sea floor is not bathymetry here: hold it at 0 m and paint it flat blue.
    z_display = np.where(land, z, 0.0)
    z_km = z_display / 1000.0
    z_top_km = float(np.ceil(land_max / 1000.0))

    # Lighting in true metre spacing, with the same VE as the geometry.
    dx, dy = grid_spacing_m(extent, z.shape)
    tint = hypsometric_tint(
        np.where(land, z, np.nan), cmap="gsvi-hypsometric",
        vmin=land_min, vmax=land_max, nan_color=SEA_COLOR,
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
    cmap = to_cmap("gsvi-hypsometric")
    lon_grid, lat_grid = np.meshgrid(lon_ds, lat_ds)

    # Physical spans for a 1:1:1 box; z is in true km and VE lives in the box.
    x_span = (lon1 - lon0) * 111.32 * np.cos(np.deg2rad((lat0 + lat1) / 2.0))
    y_span = (lat1 - lat0) * 110.57

    rc = matplotlib_rc(PRESET)
    rc["figure.constrained_layout.use"] = False  # manual room for z axis and bar
    with plt.rc_context(rc):
        fig = plt.figure(figsize=(183 / 25.4, 140 / 25.4))
        ax = fig.add_axes([0.035, 0.085, 0.775, 0.80], projection="3d")
        ax.set_proj_type("ortho")

        ax.plot_surface(
            lon_grid, lat_grid, z_km, facecolors=rgb, rstride=1, cstride=1,
            linewidth=0.0, antialiased=False, shade=False,
        )
        # Coastline as the edge of the land mask, drawn on the 0 m plane.
        ax.contour(
            lon_grid, lat_grid, land.astype(float), levels=[0.5],
            zdir="z", offset=0.002, colors=COAST_COLOR, linewidths=0.45,
        )

        # The VE lives here: x/y are physical km, z is km scaled by VE.
        ax.set_box_aspect((x_span, y_span, z_top_km * VE), zoom=1.42)
        ax.set_xlim(lon0, lon1)
        ax.set_ylim(lat0, lat1)
        ax.set_zlim(0.0, z_top_km)
        ax.set_xticks([114, 117, 120, 123])
        ax.set_yticks([24, 30, 36])
        ax.set_zticks([0, 3])
        ax.set_zticklabels([])
        ax.zaxis.set_tick_params(pad=-6)
        ax.zaxis._axinfo["juggled"] = (0, 1, 2)

        ax.set_xlabel("经度 (°E)", labelpad=10)
        ax.set_ylabel("纬度 (°N)", labelpad=20)
        ax.set_zlabel("")
        ax.view_init(elev=24, azim=-60)
        # The default mplot3d z label lands on the colour bar; place it in the
        # left gutter instead, with the VE stated in the text itself.
        fig.text(0.048, 0.52, f"海拔 z（km，垂直夸张 ×{VE:g}）", rotation=90,
                 ha="center", va="center", fontsize=7.5, color="#222222")

        for axis in (ax.xaxis, ax.yaxis, ax.zaxis):
            axis.pane.set_facecolor((1.0, 1.0, 1.0, 0.0))
            axis.pane.set_edgecolor("#cccccc")
            axis._axinfo["grid"]["color"] = (0.88, 0.88, 0.88, 0.7)

        sm = ScalarMappable(norm=norm, cmap=cmap)
        sm.set_array([])
        cax = fig.add_axes([0.845, 0.285, 0.018, 0.49])
        cbar = fig.colorbar(sm, cax=cax)
        cbar.set_label("Elevation (m)", labelpad=6)
        cbar.set_ticks([0, 500, 1000, 1500, 2000, 2500, 3000])
        cbar.ax.tick_params(labelsize=7, length=2.5, width=0.5, pad=2)
        cbar.ax.grid(False)
        cbar.ax.yaxis.grid(False)
        cbar.outline.set_visible(True)
        cbar.outline.set_linewidth(0.4)
        cbar.outline.set_edgecolor("#999999")

        fig.text(0.5, 0.972, TITLE, ha="center", va="top", fontsize=9,
                 fontweight="bold", color="#1a1a1a")
        fig.text(
            0.5, 0.936,
            f"垂直夸张 VE = {VE:g}  ·  降采样 {nx_ds}×{ny_ds}"
            f"（约 4.2 × 5.7 km 网格，原始 ~1 km）  ·  "
            "长三角 / 山东丘陵 / 武夷山地形对比",
            ha="center", va="center", fontsize=7, color="#4d4d4d",
        )
        fig.text(0.5, 0.030, SOURCE, ha="center", va="bottom",
                 fontsize=6.3, color="#4d4d4d")
        fig.text(
            0.5, 0.012,
            "无垂直基准改正  ·  负值为海底，图内仅以 0 m 平面示意  ·  范围含台湾北端  ·  "
            "西北缘最高点 2937 m 属太行山中段（非华东平原）",
            ha="center", va="bottom", fontsize=6.3, color="#4d4d4d",
        )

        result = save_figure(
            fig, STEM, preset=PRESET, formats=("png", "pdf"),
            meta={
                "title": TITLE,
                "subject": "2.5D hypsometric terrain surface of the real East China DEM",
                "keywords": "East China, DEM, Terrarium, Mapzen, 2.5D terrain, "
                            "hypsometric, LightSource, vertical exaggeration",
                "script": str(Path(__file__)),
                "vertical_exaggeration": VE,
                "vertical_units": "km (z surface, VE x30), m (colour bar)",
                "camera": {"elevation_deg": 32, "azimuth_deg": -60,
                           "projection": "orthographic"},
                "sampling": {
                    "source_shape": [ny, nx],
                    "display_shape": [ny_ds, nx_ds],
                    "step": STEP,
                    "cell_km": [round(dx / 1000.0, 2), round(dy / 1000.0, 2)],
                    "rule": "every 4th row/column; lon/lat proportion kept",
                },
                "lighting": {"azimuth_deg": 315, "altitude_deg": 45,
                             "vertical_exaggeration": VE,
                             "model": "matplotlib.colors.LightSource.hillshade",
                             "blend": "multiply", "blend_alpha": 0.38,
                             "contrast_stretch": "2-98 percentile on land",
                             "note": "true metre spacing; lighting only"},
                "sea": {
                    "rule": "elev < 0 held at 0 m and painted flat pale blue",
                    "plane_m": 0.0,
                    "note": "not bathymetry; coastline is the land-mask edge",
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
    return result


if __name__ == "__main__":
    out = main()
    print("wrote:", ", ".join(out["files"]))
    print("QA:", out["qa"]["verdict"], out["qa"]["counts"])
    for row in out["qa"]["checks"]:
        if row["status"] != "pass":
            print(row["status"].upper(), row["id"], "-", row["message"])
