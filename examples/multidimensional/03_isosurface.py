"""Isosurfaces of a synthetic 3D scalar field (PyVista, offscreen).

Chart   : two nested isosurfaces (0.35 and 0.65) of a synthetic scalar volume,
          plus outline, axis-unit note, two-entry level key and title.
Data    : gsvi.data.volume_field(shape=(72, 72, 72), seed=23) - deterministic
          synthetic two-blob + plume field; no network, no real data.
Units   : x, y, z in arbitrary units (a.u.). The volume sits on an index grid
          with spacing 1 x 1 x 1 a.u. and origin (-1, -1, 0).
Vertical exaggeration: 1x (isotropic spacing; no vertical stretch applied).
Preset  : design-presets/3d.yaml; qualitative journal-earth colours.
Output  : examples/multidimensional/output/03_isosurface.png (+ .meta/.qa.json).
Run     : .venv/bin/python examples/multidimensional/03_isosurface.py
"""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import matplotlib
matplotlib.use("Agg")
import numpy as np
import pyvista as pv
import vtk

from gsvi.data import volume_field
from gsvi.palettes import subset_palette
from gsvi.render import save_pyvista

OUT = ROOT / "examples/multidimensional/output"

LEVELS = (0.35, 0.65)
OPACITIES = (0.55, 0.85)
TITLE_FONT = 28
LABEL_FONT = 26   # 26 px @ 300 dpi = 6.24 pt, above the 6 pt QA floor

# ------------------------------------------------------------------ data + grid
_, _, _, values, meta = volume_field(shape=(72, 72, 72), seed=23)
nz, ny, nx = values.shape  # values are (nz, ny, nx) in C order

grid = pv.ImageData(dimensions=(nx, ny, nz))
grid.origin = (-1.0, -1.0, 0.0)
grid.spacing = (1.0, 1.0, 1.0)  # isotropic: vertical exaggeration 1x
grid["field"] = values.ravel(order="C")  # x varies fastest, as VTK expects

# ------------------------------------------------------------------ palette
pal = subset_palette("journal-earth", [0, 3], name="journal-earth-iso")
colours = list(pal.colors)          # #4F7580 slate, #EB965E orange

# Rendered surface tones (median of surface pixels in the 2400x1600 render,
# i.e. after opacity blending over white and scene lighting), so the key
# swatches match the objects a reader sees rather than the base colours.
RENDERED = ("#657C82", "#776A5B")
vmin, vmax = float(values.min()), float(values.max())

# ------------------------------------------------------------------ surfaces
low_raw = grid.contour([LEVELS[0]], scalars="field", method="marching_cubes")
high_raw = grid.contour([LEVELS[1]], scalars="field", method="marching_cubes")


def drop_specks(mesh, min_cells: int = 100):
    """Drop tiny disconnected fragments produced by noise near the threshold."""
    conn = mesh.connectivity(extraction_mode="all")
    ids, counts = np.unique(conn["RegionId"], return_counts=True)
    keep = ids[counts >= min_cells]
    mask = np.isin(conn["RegionId"], keep)
    return conn.extract_cells(np.flatnonzero(mask)).extract_surface(
        algorithm="dataset_surface")


def mesh_stats(mesh):
    """Area, connectivity and open-edge census for the geometry audit."""
    conn = mesh.connectivity(extraction_mode="all").compute_cell_sizes(
        length=False, area=True, volume=False)
    ids = np.asarray(conn["RegionId"])
    areas = np.asarray(conn["Area"])
    comps = sorted((float(areas[ids == uid].sum()) for uid in np.unique(ids)),
                   reverse=True)
    return {
        "area": round(float(areas.sum()), 1),
        "components": len(comps),
        "component_areas": [round(a, 1) for a in comps[:6]],
        "open_edges": int(mesh.n_open_edges),
    }


# Display-only cleanup: remove noise specks, then a light Laplacian + Taubin
# pass. No decimation and no strong Taubin chain: those shrank the 0.65
# surfaces to a needle and detached fragments (area -96%).
low_base = drop_specks(low_raw)
high_base = drop_specks(high_raw)
base_stats = {f"{LEVELS[0]:.2f}": mesh_stats(low_base),
              f"{LEVELS[1]:.2f}": mesh_stats(high_base)}

low = low_base.smooth(n_iter=20, relaxation_factor=0.02,
                      boundary_smoothing=False).smooth_taubin(
                          n_iter=10, pass_band=0.1)
high = high_base.smooth(n_iter=20, relaxation_factor=0.02,
                        boundary_smoothing=False).smooth_taubin(
                            n_iter=10, pass_band=0.1)
low = low.clean().compute_normals(consistent_normals=True,
                                  auto_orient_normals=True)
high = high.clean().compute_normals(consistent_normals=True,
                                    auto_orient_normals=True)
final_stats = {f"{LEVELS[0]:.2f}": mesh_stats(low),
               f"{LEVELS[1]:.2f}": mesh_stats(high)}

pv.OFF_SCREEN = True
plotter = pv.Plotter(off_screen=True, window_size=(2400, 1600))
plotter.set_background("white")
try:
    plotter.enable_depth_peeling(number_of_peels=4)
except Exception:
    pass  # offscreen driver without depth peeling; opacity ordering still renders

plotter.add_mesh(low, color=colours[0], opacity=OPACITIES[0],
                 smooth_shading=True, ambient=0.3, diffuse=0.8, specular=0.15,
                 show_scalar_bar=False, label=f"isosurface {LEVELS[0]:.2f}")
plotter.add_mesh(high, color=colours[1], opacity=OPACITIES[1],
                 smooth_shading=True, ambient=0.3, diffuse=0.8, specular=0.15,
                 show_scalar_bar=False, label=f"isosurface {LEVELS[1]:.2f}")
plotter.add_mesh(grid.outline(), color="#6f6f6f", line_width=1.5)

# Explicit box axes: titles carry the a.u. ranges; z gets 0/36/71 labels and a
# stated x1 exaggeration. x/y numeric endpoint labels are drawn manually
# (below) so they do not collide at the shared front corner.
_b = grid.bounds
plotter.show_bounds(
    bounds=_b,
    location="outer",
    grid=False,
    show_xlabels=False,
    show_ylabels=False,
    show_zlabels=True,
    xtitle=f"x (a.u.)  {_b[0]:.0f} to {_b[1]:.0f}",
    ytitle=f"y (a.u.)  {_b[2]:.0f} to {_b[3]:.0f}",
    ztitle=f"z (a.u., VE x1)  {_b[4]:.0f} to {_b[5]:.0f}",
    n_zlabels=3,
    fmt="%.1f",
    font_size=LABEL_FONT,
    color="#333333",
    padding=0.0,
)

# ------------------------------------------------------------------ reading aids
# Two-entry level key: a bar spanning 0.35-0.65 would falsely imply that the
# field is confined to that range, and 0.50 is not a surface level. The key
# therefore uses rendered swatches and the field range is stated separately.


def add_chip(x0, y0, width, height, colour):
    """Solid colour swatch in normalised viewport coordinates."""
    pts = np.array([[x0, y0, 0.0], [x0 + width, y0, 0.0],
                    [x0 + width, y0 + height, 0.0], [x0, y0 + height, 0.0]])
    quad = pv.PolyData(pts, [4, 0, 1, 2, 3])
    mapper = vtk.vtkPolyDataMapper2D()
    mapper.SetInputData(quad)
    coord = vtk.vtkCoordinate()
    coord.SetCoordinateSystemToNormalizedViewport()
    mapper.SetTransformCoordinate(coord)
    actor = vtk.vtkActor2D()
    actor.SetMapper(mapper)
    actor.GetProperty().SetColor(*pv.Color(colour).float_rgb)
    plotter.add_actor(actor)


add_chip(0.7335, 0.0345, 0.248, 0.173, "#c9c9c9")  # visible key border
add_chip(0.735, 0.036, 0.245, 0.170, "white")      # opaque backing over the outline
plotter.add_text("Isosurface level (a.u.)", position=(0.748, 0.176),
                 viewport=True, font_size=LABEL_FONT, color="black")
add_chip(0.748, 0.138, 0.022, 0.028, RENDERED[0])
add_chip(0.748, 0.098, 0.022, 0.028, RENDERED[1])
plotter.add_text(f"{LEVELS[0]:.2f}", position=(0.777, 0.138), viewport=True,
                 font_size=LABEL_FONT, color="black")
plotter.add_text(f"{LEVELS[1]:.2f}", position=(0.777, 0.098), viewport=True,
                 font_size=LABEL_FONT, color="black")
plotter.add_text(f"field {vmin:.2f} to {vmax:.2f} a.u.",
                 position=(0.748, 0.060), viewport=True,
                 font_size=LABEL_FONT, color="#4d4d4d")
title = plotter.add_text("Synthetic scalar field - isosurfaces",
                         position=(0.345, 0.820), viewport=True,
                         font_size=TITLE_FONT, color="black")
title.prop.background_color = "white"   # keep the outline line off the glyphs
title.prop.background_opacity = 1.0
note = plotter.add_text("isosurfaces 0.35 / 0.65\naxes x/y/z (a.u.)\n"
                        "vertical exaggeration 1x",
                        position=(0.012, 0.075), viewport=True,
                        font_size=LABEL_FONT, color="#4d4d4d")
note.prop.background_color = "white"    # opaque plate keeps the wireframe out
note.prop.background_opacity = 1.0

# ------------------------------------------------------------------ camera
pts = np.vstack([low.points, high.points])
centre = pts.mean(axis=0)
span = float(np.linalg.norm(np.ptp(pts, axis=0)))
direction = np.array([-0.55, 1.0, 0.62])
direction /= np.linalg.norm(direction)
distance = 2.35 * span
cam_pos = centre + direction * distance
plotter.camera_position = [tuple(cam_pos), tuple(centre), (0.0, 0.0, 1.0)]
plotter.camera.zoom(0.74)                       # keep >=2% clear around the box
plotter.camera.window_center = (0.0, -0.080)    # lift the box off the bottom edge

# x/y numeric ticks on the front box edges: midpoint labels only. The
# endpoints sit on the shared corners, where they would meet the z labels and
# the box lines; the axis titles already state the full ranges.
_off = 0.02
_xm = 0.5 * (_b[0] + _b[1])
_ym = 0.5 * (_b[2] + _b[3])
plotter.add_point_labels(
    [[_xm, _b[3] + _off, _b[4]], [_b[0] - _off, _ym, _b[5]]],
    [f"{_xm:.1f}", f"{_ym:.1f}"],
    font_size=LABEL_FONT,
    text_color="#333333",
    shape="rect",
    shape_color="white",
    fill_shape=True,
    margin=1,
    show_points=False,
    justification_horizontal="center",
    justification_vertical="center",
    always_visible=True,
)

# ------------------------------------------------------------------ save + QA
result = save_pyvista(
    plotter, OUT / "03_isosurface.png", width=2400, height=1600, dpi=300,
    text_sizes_px={
        "title": TITLE_FONT,
        "axis titles and z tick labels": LABEL_FONT,
        "x/y midpoint labels": LABEL_FONT,
        "legend title": LABEL_FONT,
        "legend level labels": [LABEL_FONT, LABEL_FONT],
        "legend field range": LABEL_FONT,
        "footnote": LABEL_FONT,
    },
    meta={
        "title": "Synthetic scalar field - isosurfaces",
        "script": str(Path(__file__).resolve()),
        "subject": "PyVista isosurfaces, unit-spacing index grid, VE 1x",
        "keywords": "isosurface; scalar field; PyVista; synthetic; 3D",
        "data": {"synthetic": True, "generator": meta["generator"],
                 "seed": meta["seed"], "shape": [nz, ny, nx]},
        "units": "a.u. (arbitrary units)",
        "vertical_exaggeration": 1.0,
        "grid": {"origin": [-1.0, -1.0, 0.0], "spacing": [1.0, 1.0, 1.0]},
        "isosurfaces": [{"level": LEVELS[0], "opacity": OPACITIES[0],
                        "colour": colours[0], "rendered_colour": RENDERED[0]},
                       {"level": LEVELS[1], "opacity": OPACITIES[1],
                        "colour": colours[1], "rendered_colour": RENDERED[1]}],
        "field_range": [round(vmin, 2), round(vmax, 2)],
        "level_key": "two-entry key with rendered swatches; field range stated separately",
        "surface_smoothing": {
            "method": "laplacian+taubin",
            "n_iter": [20, 10],
            "relaxation_factor": 0.02,
            "pass_band": 0.1,
            "decimate": None,
            "min_component_cells": 100,
            "geometry_audit": {"before": base_stats, "after": final_stats},
            "note": "display-only light smoothing; no decimation; "
                    "0.65 keeps both closed cores, area retention >85%",
        },
        "palette": pal.id,
        "camera": {"position": [round(float(v), 2) for v in cam_pos],
                   "focal_point": [round(float(v), 2) for v in centre],
                   "view_up": [0.0, 0.0, 1.0], "projection": "perspective",
                   "zoom": 0.74, "window_center": [0.0, -0.08]},
    },
)
plotter.close()

verdict = result["qa"]["verdict"] if result.get("qa") else "NOT_RUN"
print(f"wrote {result['file']}")
print(f"QA verdict: {verdict}")
