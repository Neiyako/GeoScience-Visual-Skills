"""3D terrain surface of East China from a real ~1 km Terrarium DEM (PyVista).

Chart     : structured terrain surface warped by elevation, cropped to the
            East China land core, with a bright hypsometric land ramp over
            a light-grey sea at 0 m, a neutral bounding outline, labelled
            axes and an "Elevation (m)" scalar bar. The reader gains the
            ridge/valley continuity that a flat tinted map hides, at the cost
            of precise height reading, so the scalar bar and axes carry the
            scale.
Data      : real, cached: ``data/real/east-china/dem/east_china_dem.npz``
            (key ``elevation``, float32 m, row 0 south; key ``extent`` =
            [lon0, lon1, lat0, lat1]). Provenance in the sibling
            ``east_china_dem.json``: Terrarium elevation tiles (Mapzen
            terrain, AWS Open Data), zoom 7, ~1 km grid, retrieved
            2026-12-05. Negative values are sea floor; coastlines are not
            authoritative. No network access.
Crop      : requested lon 114.5-121.5 E, lat 24.5-35.5 N; the nearest
            source nodes give the actual extent recorded in .meta.json. This
            removes the southern and eastern open ocean while keeping the
            coast.
Sampling  : crop first, then every second row/column (stride 2) of the
            source grid, giving about 320 x 425 nodes (~2 km); the lon/lat
            proportion of the array is preserved.
Units     : x/y are local kilometres about the cropped extent centre:
            x = (lon - lon_c) * 111.32 * cos(lat_c), y = (lat - lat_c) *
            111.32. z = max(elevation_m, 0) / 1000 * 60, so the vertical axis
            is in kilometres and the surface is vertically exaggerated by a
            factor of 60 (stated on the figure and in this docstring).
            Sea cells below 0 m are omitted from the land mesh; a flat, unlit
            light-grey (#e8e8e8) plane at 0 m fills the sea, so there are no
            holes and the hypsometric ramp is not diluted at the coast. The
            scalar bar therefore reports surface elevation 0 m upward.
Preset    : 3d (white studio, Comic Sans MS / Xiaolai, neutral axes, no 2D
            chart frame).
Outputs   : examples/real/output/07_east_china_terrain_3d.png (+ .meta.json
            and .qa.json sidecars, plus a _preview.png thumbnail).
            Main figure 2400 x 1600 px at 300 dpi.
Run       : ``.venv/bin/python examples/real/07_east_china_terrain_3d.py``
            from the project root.

Perspective is off (oblique orthographic camera, azimuth 135 deg, elevation
25 deg); the stated vertical exaggeration is the only geometric distortion.
All text is English because the default VTK font has no Chinese glyphs. See
the .qa.json verdict; the source note on the figure reads "DEM:
Terrarium/Mapzen (AWS Open Data), ~1 km; visualization only".
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))

import matplotlib

matplotlib.use("Agg")

import numpy as np
import pyvista as pv
from matplotlib.colors import LinearSegmentedColormap

from gsvi.render import save_pyvista

DATA = ROOT / "data/real/east-china/dem/east_china_dem.npz"
DATA_JSON = ROOT / "data/real/east-china/dem/east_china_dem.json"
OUT = ROOT / "examples/real/output"
STEM = OUT / "07_east_china_terrain_3d"

CROP = (114.5, 121.5, 24.5, 35.5)   # lon0, lon1, lat0, lat1
STRIDE = 2                          # crop -> about 320 x 425 nodes
VE = 60.0                           # vertical exaggeration, stated on figure
AZIMUTH = 135.0                     # degrees from +x (east) toward +y (north)
ELEVATION = 25.0                    # degrees above the horizon
ZOOM = 1.87                          # tuned to fill the frame with margins
SEA_COLOR = "#e8e8e8"               # low-weight sea surface
KM_PER_DEG_LAT = 111.32

TITLE = f"East China terrain - 3D surface (VE x{VE:g})"
SUBTITLE = ("Terrarium DEM ~1 km, AWS Open Data | crop 114.5-121.5 E / 24.5-35.5 N")
SOURCE_NOTE = "DEM: Terrarium/Mapzen (AWS Open Data), ~1 km; visualization only"

TITLE_FONT = 30
META_FONT = 26              # 26 px @ 300 dpi = 6.24 pt, above the 6 pt QA floor

# Bright hypsometric ramp: pale lowlands, green hills, brown mountains, white
# peaks. Positions are re-based to the plotted maximum so the highest terrain
# reaches the top colour.
HYPSO_STOPS_M = (
    (0.0, "#d4e3a2"),       # pale yellow-green plain
    (300.0, "#a3c46f"),
    (700.0, "#6f9f58"),     # green hills
    (1000.0, "#9a8a4f"),    # olive-brown mountain flanks
    (1500.0, "#8f5f3a"),    # brown mountains
    (2200.0, "#c9a77a"),
)
HYPSO_TOP = "#f7f7f7"


def _crop_dem(
    elevation: np.ndarray, extent: tuple[float, float, float, float]
) -> tuple[np.ndarray, tuple[float, float, float, float]]:
    """Crop to CROP, snapping to the nearest source nodes."""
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


def load_dem() -> tuple[np.ndarray, tuple[float, float, float, float], dict,
                        list[int], tuple[float, float]]:
    """Load, crop and decimate the cached DEM; return provenance as well."""
    payload = np.load(DATA, allow_pickle=False)
    elevation = payload["elevation"].astype(np.float64)
    extent = tuple(float(v) for v in payload["extent"])   # lon0, lon1, lat0, lat1
    provenance = json.loads(DATA_JSON.read_text(encoding="utf-8"))
    original_shape = list(elevation.shape)         # (ny, nx) before any change
    source_range = (float(elevation.min()), float(elevation.max()))

    cropped, crop_extent = _crop_dem(elevation, extent)
    return (cropped[::STRIDE, ::STRIDE], crop_extent, provenance,
            original_shape, source_range)


def build_grid(
    elevation: np.ndarray, extent: tuple[float, float, float, float]
) -> pv.StructuredGrid:
    """StructuredGrid in local kilometres; sea clipped to 0 m, z in km x VE."""
    lon0, lon1, lat0, lat1 = extent
    lon_c, lat_c = 0.5 * (lon0 + lon1), 0.5 * (lat0 + lat1)
    km_per_deg_lon = KM_PER_DEG_LAT * np.cos(np.deg2rad(lat_c))

    ny, nx = elevation.shape
    lon = np.linspace(lon0, lon1, nx)
    lat = np.linspace(lat0, lat1, ny)
    lon2d, lat2d = np.meshgrid(lon, lat)          # shape (ny, nx)

    x = (lon2d - lon_c) * km_per_deg_lon           # km east of centre
    y = (lat2d - lat_c) * KM_PER_DEG_LAT           # km north of centre
    surface = np.maximum(elevation, 0.0)           # land height, sea at 0 m
    z = surface / 1000.0 * VE                      # km, exaggerated

    points = np.column_stack([x.ravel(), y.ravel(), z.ravel()])
    grid = pv.StructuredGrid()
    grid.points = points
    grid.dimensions = (nx, ny, 1)                  # x varies fastest
    grid["Elevation (m)"] = surface.ravel()
    return grid


def hypsometric_cmap(vmax: float, n: int = 512) -> LinearSegmentedColormap:
    """Bright land ramp, with the highest plotted terrain at white."""
    stops = [(0.0, HYPSO_STOPS_M[0][1])]
    stops += [(elev / vmax, colour) for elev, colour in HYPSO_STOPS_M[1:]
              if elev < vmax]
    stops.append((1.0, HYPSO_TOP))
    return LinearSegmentedColormap.from_list(
        "gsvi-hypsometric-bright", stops, N=n
    )


def main() -> dict:
    elevation, extent, provenance, original_shape, source_range = load_dem()
    grid = build_grid(elevation, extent)
    surface_max = float(elevation.max())
    vmin, vmax = 0.0, 500.0 * np.ceil(surface_max / 500.0)   # clean ticks

    cmap = hypsometric_cmap(float(vmax))           # bright land ramp; sea is grey
    pv.OFF_SCREEN = True
    plotter = pv.Plotter(off_screen=True, window_size=(2400, 1600))
    plotter.set_background("white")

    # Flat, unlit grey sea at 0 m; land cells are extracted separately so the
    # hypsometric ramp is never blended into the sea colour at low elevations.
    x0, x1, y0, y1 = grid.bounds[0], grid.bounds[1], grid.bounds[2], grid.bounds[3]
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
            "title": "",                       # set manually to clear the top label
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
    plotter.add_mesh(grid.outline(), color="#666666", line_width=1.6)

    # Directional key/fill lights (offscreen VTK shadows are unavailable here).
    plotter.remove_all_lights()
    key = pv.Light(position=(-1200.0, 900.0, 1400.0), focal_point=(0.0, 0.0, 0.0),
                   light_type="scene light")
    key.intensity = 1.15
    plotter.add_light(key)
    fill = pv.Light(position=(900.0, -1200.0, 700.0), focal_point=(0.0, 0.0, 0.0),
                    light_type="scene light")
    fill.intensity = 0.40
    plotter.add_light(fill)

    # x and y endpoint tick labels would collide at the front corner; the
    # axis titles carry the km units and the ranges are recorded in .meta.json.
    plotter.show_bounds(
        bounds=grid.bounds,
        location="outer",
        grid=False,
        show_xlabels=False,
        show_ylabels=False,
        show_zlabels=False,                        # VTK labels collide at the oblique corner
        xtitle="x (km east)",
        ytitle="y (km north)",
        ztitle=f"z (km, VE x{VE:g})",
        font_size=26,
        color="#333333",
        padding=0.0,
    )

    plotter.add_text(
        TITLE,
        position=(0.5, 0.940),
        font_size=TITLE_FONT,
        color="#1a1a1a",
        viewport=True,
    ).prop.justification_horizontal = "center"
    plotter.add_text(
        SUBTITLE,
        position=(0.5, 0.898),
        font_size=META_FONT,
        color="#555555",
        viewport=True,
    ).prop.justification_horizontal = "center"
    plotter.add_text(
        "Elevation (m)",
        position=(0.965, 0.700),               # right-aligned above the bar
        font_size=26,
        color="#222222",
        viewport=True,
    ).prop.justification_horizontal = "right"
    plotter.add_text(
        SOURCE_NOTE,
        position=(0.015, 0.035),
        font_size=META_FONT,
        color="#555555",
        viewport=True,
    )

    # Oblique orthographic camera from the south-east, low over the sea.
    centre = np.array(grid.center, dtype=float)
    span = max(float(np.ptp(grid.bounds[0:2])), float(np.ptp(grid.bounds[2:4])),
               float(np.ptp(grid.bounds[4:6])))
    az, el = np.deg2rad(AZIMUTH), np.deg2rad(ELEVATION)
    distance = 3.0 * span
    position = centre + distance * np.array([
        np.cos(el) * np.cos(az), np.cos(el) * np.sin(az), np.sin(el)
    ])
    plotter.camera_position = [tuple(position), tuple(centre), (0.0, 0.0, 1.0)]
    plotter.enable_parallel_projection()           # orthographic, measurement-safe
    plotter.camera.zoom(ZOOM)                      # fill the frame, keep margins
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
            "subject": f"East China terrain from a real Terrarium DEM, cropped "
                       f"to 114.5-121.5 E / 24.5-35.5 N, 3D surface in local km, "
                       f"VE x{VE:g}",
            "keywords": "DEM, East China, terrain, 3D surface, PyVista, vertical "
                        "exaggeration, Terrarium, Mapzen, AWS Open Data",
            "script": str(Path(__file__)),
            "chart": "3D surface (StructuredGrid)",
            "engine": "PyVista",
            "palette": {"terrain": "custom bright hypsometric (0 m pale "
                                  "yellow-green, 1500 m brown, top white) on "
                                  "#e8e8e8 sea plane"},
            "vertical_exaggeration": VE,
            "vertical_units": f"km (elevation_km x {VE:g})",
            "horizontal_units": "km (local, origin at cropped extent centre; "
                                "cos(lat) scaling)",
            "vertical_axis": f"z = max(elevation_m, 0) / 1000 * {VE:g}",
            "horizontal_origin": {
                "lon": 0.5 * (extent[0] + extent[1]),
                "lat": 0.5 * (extent[2] + extent[3]),
            },
            "camera": f"oblique orthographic, azimuth {AZIMUTH:g} deg, "
                      f"elevation {ELEVATION:g} deg, zoom {ZOOM:g}",
            "camera_position_km": camera_km,
            "parallel_projection": True,
            "scalar_bar": f"Elevation (m), {vmin:g} to {vmax:g} m; sea surface "
                          f"grey at 0 m",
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
                "cropped_elevation_range_m": [round(float(elevation.min()), 1),
                                              round(surface_max, 1)],
                "shown_range_m": [vmin, float(vmax)],
                "sea_fraction_before_clip": round(float((elevation < 0).mean()), 4),
                "land_cells_plotted": int(land.n_cells),
                "sea_treatment": "negative elevations omitted from the land mesh; "
                                 "a flat, unlit #e8e8e8 sea plane sits at 0 m",
                "provenance": "Cached Terrarium/Mapzen tiles; visualization only, "
                              "coastlines are not authoritative.",
            },
        },
    )
    plotter.close()

    # Small preview for visual sign-off (not part of the QA contract).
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
    print("preview:", STEM.with_name(STEM.name + "_preview.png"))
    print("QA:", out["qa"]["verdict"], out["qa"]["counts"])
