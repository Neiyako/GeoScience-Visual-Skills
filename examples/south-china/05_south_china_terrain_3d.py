"""3D terrain surface of South China from a real ~1.1 km Terrarium DEM (PyVista).

Chart     : structured terrain surface warped by elevation, cropped to the
            South China land core, with a warm hypsometric land ramp over a
            light sand sea at 0 m, a neutral bounding outline, labelled axes
            and an "Elevation (m)" scalar bar.
Data      : real, cached: ``data/real/south-china/dem/south_china_dem.npz``
            (key ``elevation``, float32 m, row 0 south; key ``extent`` =
            [lon0, lon1, lat0, lat1]). Provenance in the sibling
            ``south_china_dem.json``: Terrarium elevation tiles (Mapzen
            terrain, AWS Open Data), zoom 7, ~1.1 km grid, retrieved
            2026-12-06. Negative values are sea floor. No network access.
Crop      : requested lon 104.5-120.5 E, lat 17.5-27.5 N; every second
            row/column after cropping (~2.2 km nodes).
Units     : x/y are local kilometres about the cropped extent centre;
            z = max(elevation_m, 0) / 1000 * 60, vertical exaggeration x60.
Preset    : 3d (white studio, neutral axes).
Outputs   : examples/south-china/output/05_south_china_terrain_3d.png
            (+ .meta.json and .qa.json sidecars, plus a _preview.png).
Run       : .venv/bin/python examples/south-china/05_south_china_terrain_3d.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(HERE))

import matplotlib

matplotlib.use("Agg")

import numpy as np
import pyvista as pv
from matplotlib.colors import LinearSegmentedColormap

import _data as data
from gsvi.render import save_pyvista

OUT = ROOT / "examples/south-china/output"
STEM = OUT / "05_south_china_terrain_3d"

CROP = (104.5, 120.5, 17.5, 27.5)
STRIDE = 2
VE = 60.0
AZIMUTH = 135.0
ELEVATION = 25.0
ZOOM = 1.62
SEA_COLOR = "#efe9dc"
KM_PER_DEG_LAT = 111.32

TITLE = f"South China terrain - 3D surface (VE x{VE:g})"
SUBTITLE = ("Terrarium DEM ~1.1 km, AWS Open Data | 104.5-120.5 E / 17.5-27.5 N")
SOURCE_NOTE = "DEM: Terrarium/Mapzen (AWS Open Data), ~1.1 km; visualization only"

TITLE_FONT = 30
META_FONT = 26

# Warm hypsometric ramp: pale sand lowlands, amber hills, rust mountains,
# cream peaks.
HYPSO_STOPS_M = (
    (0.0, "#f2d9a0"),
    (300.0, "#e9bb68"),
    (700.0, "#dd9a45"),
    (1200.0, "#cc7a36"),
    (2000.0, "#b05a2e"),
    (2600.0, "#7d3622"),
)
HYPSO_TOP = "#f7ead2"


def _crop_dem(elevation, extent):
    lon0, lon1, lat0, lat1 = extent
    ny, nx = elevation.shape
    lon = np.linspace(lon0, lon1, nx)
    lat = np.linspace(lat0, lat1, ny)
    ix0 = int(np.argmin(np.abs(lon - CROP[0])))
    ix1 = int(np.argmin(np.abs(lon - CROP[1])))
    iy0 = int(np.argmin(np.abs(lat - CROP[2])))
    iy1 = int(np.argmin(np.abs(lat - CROP[3])))
    if ix0 > ix1:
        ix0, ix1 = ix1, ix0
    if iy0 > iy1:
        iy0, iy1 = iy1, iy0
    sub = elevation[iy0:iy1 + 1, ix0:ix1 + 1]
    sub_extent = (float(lon[ix0]), float(lon[ix1]),
                  float(lat[iy0]), float(lat[iy1]))
    return sub, sub_extent


def load_dem():
    elevation, extent, provenance = data.load_dem()
    original_shape = list(elevation.shape)
    source_range = (float(elevation.min()), float(elevation.max()))
    cropped, crop_extent = _crop_dem(elevation, extent)
    return (cropped[::STRIDE, ::STRIDE], crop_extent, provenance,
            original_shape, source_range)


def build_grid(elevation, extent) -> pv.StructuredGrid:
    lon0, lon1, lat0, lat1 = extent
    lon_c, lat_c = 0.5 * (lon0 + lon1), 0.5 * (lat0 + lat1)
    km_per_deg_lon = KM_PER_DEG_LAT * np.cos(np.deg2rad(lat_c))

    ny, nx = elevation.shape
    lon = np.linspace(lon0, lon1, nx)
    lat = np.linspace(lat0, lat1, ny)
    lon2d, lat2d = np.meshgrid(lon, lat)

    x = (lon2d - lon_c) * km_per_deg_lon
    y = (lat2d - lat_c) * KM_PER_DEG_LAT
    surface = np.maximum(elevation, 0.0)
    z = surface / 1000.0 * VE

    points = np.column_stack([x.ravel(), y.ravel(), z.ravel()])
    grid = pv.StructuredGrid()
    grid.points = points
    grid.dimensions = (nx, ny, 1)
    grid["Elevation (m)"] = surface.ravel()
    return grid


def hypsometric_cmap(vmax: float, n: int = 512) -> LinearSegmentedColormap:
    stops = [(0.0, HYPSO_STOPS_M[0][1])]
    stops += [(elev / vmax, colour) for elev, colour in HYPSO_STOPS_M[1:]
              if elev < vmax]
    stops.append((1.0, HYPSO_TOP))
    return LinearSegmentedColormap.from_list("gsvi-warm-hypsometric-3d",
                                             stops, N=n)


def main() -> dict:
    elevation, extent, provenance, original_shape, source_range = load_dem()
    grid = build_grid(elevation, extent)
    surface_max = float(elevation.max())
    vmin, vmax = 0.0, 500.0 * np.ceil(surface_max / 500.0)

    cmap = hypsometric_cmap(float(vmax))
    pv.OFF_SCREEN = True
    plotter = pv.Plotter(off_screen=True, window_size=(2400, 1600))
    plotter.set_background("white")

    x0, x1 = grid.bounds[0], grid.bounds[1]
    y0, y1 = grid.bounds[2], grid.bounds[3]
    sea = pv.Plane(center=((x0 + x1) / 2, (y0 + y1) / 2, -0.05),
                   direction=(0.0, 0.0, 1.0),
                   i_size=x1 - x0, j_size=y1 - y0)
    plotter.add_mesh(sea, color=SEA_COLOR, lighting=False)

    land = grid.threshold(1e-6, scalars="Elevation (m)", all_scalars=False)
    plotter.add_mesh(
        land,
        scalars="Elevation (m)",
        cmap=cmap,
        clim=(vmin, float(vmax)),
        smooth_shading=True,
        ambient=0.20,
        diffuse=0.80,
        specular=0.0,
        scalar_bar_args={
            "title": "",
            "vertical": True,
            "position_x": 0.930,
            "position_y": 0.25,
            "width": 0.028,
            "height": 0.40,
            "n_labels": 6,
            "fmt": "%.0f",
            "label_font_size": 26,
            "color": "#222222",
            "outline": True,
            "background_color": "white",
        },
    )
    plotter.add_mesh(grid.outline(), color="#8a7560", line_width=1.6)

    plotter.remove_all_lights()
    key = pv.Light(position=(-1200.0, 900.0, 1400.0), focal_point=(0.0, 0.0, 0.0),
                   light_type="scene light")
    key.intensity = 1.15
    plotter.add_light(key)
    fill = pv.Light(position=(900.0, -1200.0, 700.0), focal_point=(0.0, 0.0, 0.0),
                    light_type="scene light")
    fill.intensity = 0.40
    plotter.add_light(fill)

    plotter.show_bounds(
        bounds=grid.bounds,
        location="outer",
        grid=False,
        show_xlabels=False,
        show_ylabels=False,
        show_zlabels=False,
        xtitle="x (km east)",
        ytitle="y (km north)",
        ztitle=f"z (km, VE x{VE:g})",
        font_size=26,
        color="#4a3d33",
        padding=0.0,
    )

    plotter.add_text(
        TITLE, position=(0.5, 0.940), font_size=TITLE_FONT,
        color="#1a1a1a", viewport=True,
    ).prop.justification_horizontal = "center"
    plotter.add_text(
        SUBTITLE, position=(0.5, 0.898), font_size=META_FONT,
        color="#555555", viewport=True,
    ).prop.justification_horizontal = "center"
    plotter.add_text(
        "Elevation (m)", position=(0.965, 0.700), font_size=26,
        color="#222222", viewport=True,
    ).prop.justification_horizontal = "right"
    plotter.add_text(
        SOURCE_NOTE, position=(0.015, 0.035), font_size=META_FONT,
        color="#555555", viewport=True,
    )

    centre = np.array(grid.center, dtype=float)
    span = max(float(np.ptp(grid.bounds[0:2])), float(np.ptp(grid.bounds[2:4])),
               float(np.ptp(grid.bounds[4:6])))
    az, el = np.deg2rad(AZIMUTH), np.deg2rad(ELEVATION)
    distance = 3.0 * span
    position = centre + distance * np.array([
        np.cos(el) * np.cos(az), np.cos(el) * np.sin(az), np.sin(el)
    ])
    plotter.camera_position = [tuple(position), tuple(centre), (0.0, 0.0, 1.0)]
    plotter.enable_parallel_projection()
    plotter.camera.zoom(ZOOM)
    plotter.reset_camera_clipping_range()
    camera_km = [round(float(v), 1) for v in plotter.camera.position]
    plotter.enable_anti_aliasing("ssaa")

    result = save_pyvista(
        plotter,
        STEM.with_suffix(".png"),
        width=2400,
        height=1600,
        dpi=300,
        text_sizes_px={
            "title": TITLE_FONT,
            "subtitle": META_FONT,
            "scalar bar title": 26,
            "scalar bar tick labels": 26,
            "axis titles": 26,
            "source note": META_FONT,
        },
        meta={
            "title": TITLE,
            "subject": "South China terrain from a real Terrarium DEM, 3D surface "
                       "in local km, VE x60, warm palette",
            "keywords": "DEM, South China, terrain, 3D surface, PyVista, "
                        "vertical exaggeration, Terrarium, Mapzen, warm palette",
            "script": str(Path(__file__)),
            "chart": "3D surface (StructuredGrid)",
            "engine": "PyVista",
            "palette": {"terrain": "warm hypsometric (sand 0 m, amber 700 m, "
                                  "rust 2000 m, cream top) on #efe9dc sea plane"},
            "vertical_exaggeration": VE,
            "vertical_units": f"km (elevation_km x {VE:g})",
            "horizontal_units": "km (local, origin at cropped extent centre)",
            "camera": f"oblique orthographic, azimuth {AZIMUTH:g} deg, "
                      f"elevation {ELEVATION:g} deg, zoom {ZOOM:g}",
            "camera_position_km": camera_km,
            "parallel_projection": True,
            "data": {
                "source": provenance.get("source", ""),
                "url": provenance.get("url", ""),
                "license": provenance.get("license", ""),
                "retrieved": provenance.get("retrieved", ""),
                "original_shape": original_shape,
                "crop_requested": list(CROP),
                "extent": list(extent),
                "downsample_stride": STRIDE,
                "shape": list(elevation.shape),
                "approximate_resolution_m": provenance.get("approximate_resolution_m"),
                "units": "m",
                "source_elevation_range_m": [round(source_range[0], 1),
                                             round(source_range[1], 1)],
                "shown_range_m": [vmin, float(vmax)],
                "sea_treatment": "negative elevations omitted from the land mesh; "
                                 "a flat, unlit #efe9dc sea plane sits at 0 m",
                "provenance": "Cached Terrarium/Mapzen tiles; visualization only, "
                              "coastlines are not authoritative.",
            },
        },
    )
    plotter.close()

    from PIL import Image

    preview = STEM.with_name(STEM.name + "_preview.png")
    with Image.open(STEM.with_suffix(".png")) as im:
        small = im.copy()
    small.thumbnail((1200, 800))
    small.save(preview, dpi=(150, 150))
    return result


if __name__ == "__main__":
    out = main()
    print("wrote:", out["file"])
    print("QA:", out["qa"]["verdict"], out["qa"]["counts"])
