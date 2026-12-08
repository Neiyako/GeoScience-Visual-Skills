---
name: multidimensional-visualization
description: "Designs and reviews 2.5D, 3D and 4D scientific figures: decides 2D, 2.5D, 3D or 4D with a written justification, selects depth cues, camera, lighting, scalar bars and occlusion handling, and specifies volume transfer functions, isosurfaces chosen from scalar histograms, glyphs and streamlines, point-cloud subsampling, and time animation with fixed colour scales and a static fallback. Use for terrain block diagrams, 3D surfaces, volume rendering, isosurface and point-cloud figures, vector-field glyphs, and animated fields with PyVista/VTK, Matplotlib 3D, Plotly, Three.js, Cesium, ParaView or Blender. 触发词：三维可视化、立体图、表面图、体渲染、等值面、点云、流线、矢量场、四维、动画、深度线索、遮挡。 Not for ordinary 2D statistical charts (statistical-charts), map projection and map furniture (scientific-cartography), hillshade or DEM relief rules (terrain-relief), or multi-panel composition (scientific-layout)."
---

# Multidimensional Visualization

This skill owns the step from a flat figure to a depth-encoded or time-varying one. Its default answer is **2D**: depth and motion cost space, distort measurement and hide data. 2.5D, 3D and 4D are used only when they encode a measured variable that 2D cannot carry. Geographic scenes inherit CRS, projection and furniture rules from `scientific-cartography`; non-spatial scenes use the same camera, lighting and scalar-bar grammar. Every example uses deterministic synthetic data from `gsvi.data`; nothing downloads, and the island fixture is fictional.

**Design gate.** Matplotlib 3D and animation render inside
`DesignSession("3d", ...)`; the scalar-bar cmap and ink come from
`session.tokens`, not a local string. PyVista and Three.js consume
`load_tokens("3d")` / `ThreeJSAdapter.theme()` for background, palette, scalar
bar and annotation colours. The design auditor has no PyVista screenshot
inspector yet, so a PyVista-only figure's design verdict is `NOT_RUN`; do not
report it as `PASS`. For Three.js, run the artifact/theme checks where the
exported theme is consumed by the page, and keep the theme JSON with the
deliverable.

## When to use

Use this skill when:

- the request names a surface, block diagram, volume, isosurface, point cloud, streamlines, glyphs, a camera, lighting or a time dimension for a field;
- a 3D or animated figure exists and must be checked for gratuitous 3D, occlusion, distorted comparison, inconsistent colour scales or a missing scalar bar;
- 2D, 2.5D, 3D or 4D, and animation versus small multiples, must be decided and justified;
- the request uses 三维可视化, 立体图, 表面图, 体渲染, 等值面, 点云, 流线, 矢量场, 四维, 动画, 深度线索 or 遮挡.

Route elsewhere:

| Request | Route | Reason |
|---|---|---|
| Histogram, box, scatter, time series, 2D density | `statistical-charts` | domain-neutral chart grammar; no depth, camera or CRS |
| Map projection, CRS, scale bar, north arrow, locator inset | `scientific-cartography` | spatial reference and map furniture |
| Hillshade, slope, aspect, hypsometric relief, DEM profile | `terrain-relief` | relief-specific encoding and vertical-exaggeration rules |
| Multi-panel plate, panel letters, shared colourbar placement | `scientific-layout` | composition and typography |
| Diagnose an already rendered figure | `rendering-qa` | evidence-based verdict and check ids |

## Workflow

1. **State the claim and name the extra dimension.** Write one sentence: "The third dimension encodes [variable, units]; the reader gains [structure]; perspective costs [occlusion or measurement]." If any bracket cannot be filled with a measured variable, downgrade to 2D.
2. **Inventory the data.** Record x, y, z, time, units, ranges, grid versus scattered, number of points or time steps, uncertainty, whether z is measured or derived, and whether the axes are geographic or Cartesian.
3. **Apply the 2D/2.5D/3D/4D table below.** Write the justification into the caption or sidecar before rendering. Run the gratuitous-3D test; rejection is a result, not a failure.
4. **Choose the representation.** Surface, hillshaded 2.5D, volume, isosurface, slice stack, glyphs, streamlines or point cloud. Use `references/volume-rendering.md` for volume and vector decisions.
5. **Fix the reading aids before drawing.** Camera, projection, lighting, scalar bars, shared ranges and occlusion strategy. A scalar bar added after rendering usually has the wrong range.
6. **Choose palette ids by semantics from the tokens.** Use
   `session.tokens.role_cmap("sequential" | "diverging" | "terrain")` for the
   `3d` preset; never paste `batlow`, `viridis` or a local cmap into the render.
   Volume rendering uses sequential or density palettes, never a qualitative
   set.
7. **Render a synthetic fixture first.** Use `gsvi.data.volume_field`, `synth_dem`, `wind_field` or `synth_temperature_anomaly`; only then substitute project data.
8. **Save with the matching writer.** Matplotlib uses `DesignSession.save`;
   PyVista uses `save_pyvista` with tokens from `load_tokens("3d")`; animation
   uses `save_animation` inside a `DesignSession`. Record engine, engine
   version, camera, palette ids, transfer function and data provenance.
9. **Inspect and gate.** Open the PNG at final size; check occlusion, depth
   cues, scalar bar and quantitative reading. Run `gsvi qa` and, where an
   inspector exists, `gsvi design audit`; iterate at most three rounds and
   report residual defects, including a design `NOT_RUN` for PyVista-only
   screenshots.

A complete synthetic volume-to-isosurface render (PyVista, no network):

```python
import numpy as np
import pyvista as pv
from gsvi.data import volume_field
from gsvi.design import load_tokens
from gsvi.render import save_pyvista

x, y, z, values, meta = volume_field(shape=(48, 48, 48))   # synthetic scalar volume
nz, ny, nx = values.shape
tokens = load_tokens("3d", level="strict")
outline_color = tokens.ink.get("secondary", tokens.axes_edgecolor)

grid = pv.ImageData(dimensions=(nx, ny, nz))
grid.origin = (x[0], y[0], z[0])
grid.spacing = (x[1] - x[0], y[1] - y[0], z[1] - z[0])
grid["density"] = values.ravel()        # C order: x varies fastest, as VTK expects

pv.OFF_SCREEN = True
plotter = pv.Plotter(off_screen=True, window_size=(1600, 1100))
iso = grid.contour([0.45], method="marching_cubes")
plotter.add_mesh(iso, cmap=tokens.role_cmap("sequential"), opacity=0.9,
                 smooth_shading=True,
                 scalar_bar_args={"title": "Density (a.u.)"})
plotter.add_mesh(grid.outline(), color=outline_color, line_width=0.8)
plotter.camera_position = "iso"          # isometric view
save_pyvista(plotter, "out/volume_isosurface.png", width=1600, height=1100, dpi=300,
             meta={"title": "Synthetic scalar volume",
                   "data": {"synthetic": True, "generator": meta["generator"],
                            "seed": meta["seed"]}})
plotter.close()
```

A slice-sequence animation with a fixed colour scale (Matplotlib); replace the
slice index with time for a 4D field:

```python
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation
from gsvi.data import volume_field
from gsvi.design import DesignSession
from gsvi.render import save_animation

x, y, z, values, meta = volume_field(shape=(32, 32, 40))
frames = values[::4]                       # every fourth z-slice, fixed order
vmin, vmax = float(values.min()), float(values.max())  # over ALL frames, never per frame

with DesignSession("nature", level="strict") as session:
    fig, ax = session.subplots()
    image = ax.imshow(frames[0], origin="lower",
                      cmap=session.tokens.role_cmap("sequential"),
                      vmin=vmin, vmax=vmax)
    session.colorbar(fig, image, ax, label="Density (a.u.)")

    def update(k):
        image.set_data(frames[k])
        ax.set_title(f"z = {z[::4][k]:.2f}")
        return image

    anim = FuncAnimation(fig, update, frames=len(frames), interval=125, blit=False)
    save_animation(anim, "out/volume_slices.gif", fps=8, dpi=150, meta=meta)
    plt.close(fig)
```

## Decision rules

### 2D, 2.5D, 3D or 4D

| Expression | Use when | Required justification | Refuse when |
|---|---|---|---|
| 2D | Default for comparison, print and multi-panel figures. | "Default; no extra dimension is needed." | Never; 2D is the fallback. |
| 2.5D | A surface needs depth cues and carries **one** thematic overlay (terrain + precipitation, fitted surface + data points, block diagram). | Name the surface, the overlay and the vertical exaggeration when it is not 1x. | z is a categorical comparison, or perspective would distort a quantitative ranking. |
| 3D | x, y and z are all measured; internal structure is the claim; occlusion is manageable. | Name the z variable and units, what the reader gains, and what perspective costs. | z is decorative, categorical or time; a 2D projection answers the question; fewer than 80% of claim-bearing marks are visible from the chosen camera and no second view recovers them. |
| 4D | A 3D field plus time, or a 2D field whose sequence or process is the message. | Name the time axis, why animation or small multiples beat a 2D facet, and the static fallback. | Time can be faceted in 2D without loss; no static fallback exists. |

Write the justification as three clauses: variable, gain, cost. Example: "The z axis is measured borehole depth (m); the reader gains the vertical continuity of the plume; the front lobe occludes the lower-left lobe, so a second view at azimuth 120° is supplied." If the cost clause is empty, the figure is probably hiding a defect, not avoiding one.

### Gratuitous 3D rejection

Reject 3D when any of these is true:

- the extra dimension encodes rank, category or decoration, not a measured dependent variable;
- a 3D bar, 3D pie or extruded heatmap was requested;
- a 2D projection, small multiple or table answers the question at equal or higher accuracy;
- occlusion hides more than 20% of the claim-bearing marks from every reasonable camera;
- the claim requires comparing lengths or areas at different depths;
- the only stated argument is that 3D "looks more modern".

When rejected, downgrade to 2D or 2.5D, keep the useful depth cue (hillshade, overlap, ordering) and state the downgrade in the caption or sidecar. 3D is not a quality upgrade.

### Depth cues

| Cue | Strength | Use for | Misuse |
|---|---|---|---|
| Occlusion | Very strong | Order and containment; the primary depth cue | Hiding the claim; unexplained cutaways |
| Shading | Strong | Form and curvature of a surface | Encoding value; a specular hotspot that mimics a maximum |
| Cast shadow | Medium | Contact and elevation, with a stated light direction | Fake or inconsistent shadows |
| Perspective | Medium | Spatial impression, natural scenes | Quantitative comparison; wide-angle distortion |
| Depth cueing / fog | Weak | Atmospheric separation of layers | Changing the apparent value of distant data |
| Stereo / motion parallax | Strong in interactive use | Web or VR exploration | Print, screenshots, static supplements |
| Texture gradient | Medium | Density or resolution change | Competing with a scalar colour encoding |
| Contours or graticule on the surface | Strong | Quantitative anchors | Dense contours that obscure the surface |

Every 3D figure needs at least two independent cues that agree. A shading highlight that contradicts the colour scale is a defect, not a style.

### Camera and lighting

| Decision | Default | Rule |
|---|---|---|
| Projection | Orthographic | Perspective only when spatial impression matters; state it, keep field of view 30–45° |
| Elevation | 25–35° | Below 15° flattens depth; above 60° becomes a map with hidden vertical faces |
| Azimuth | 30–60° off the principal axis | Avoid a view where one axis points at the camera |
| Framing | All three axes visible | No camera inside the data; leave 5–10% margin for scalar bars |
| Lights | Ambient 0.25–0.35, one key upper-left, one fill opposite | No coloured lights; specular 0.10–0.20 on scalar surfaces |
| Background | `3d` preset white studio | No gradient background behind a scalar bar |
| Camera record | Position and projection in the sidecar | A 3D figure without a camera record is not reproducible |

### Scalar bars, occlusion and quantitative reading

- One scalar bar per variable, with quantity and units (`Density (a.u.)`, `Temperature (°C)`). No scalar bar for a qualitative category; use a labelled legend.
- The scalar range is fixed across panels and frames. Compute `vmin` and `vmax` over the whole dataset, not per frame or per panel.
- Use at most three isosurfaces; nest them with opacity 0.85, 0.45 and 0.25. More surfaces almost always become a solid blob.
- Prefer a clipping plane, cutaway or two-view split over ever-higher transparency. Transparent surfaces destroy depth order.
- 3D supports structural and ordinal reading, not precise value reading. If a number matters, add a 2D slice, inset or table; never ask the reader to compare lengths at different depths.
- Values outside the colour limits must be clipped explicitly and the clipping threshold stated.

## Engine and tooling

| Job | Engine | Status on this machine | Notes |
|---|---|---|---|
| Scientific 3D, volume, isosurface, point cloud, glyphs, streamlines | PyVista / VTK | available (0.49.3) | primary reproducible Python path; `save_pyvista` |
| Simple surfaces and wireframes | Matplotlib 3D (`mplot3d`) | available (3.11.2) | limited: no true volume rendering, unreliable occlusion, slow above ~50k quads |
| Interactive 3D and time sliders for the web | Plotly | available (7.2.0); Kaleido missing | static PNG export unavailable here; use browser export or PyVista for print |
| Web 3D experience | Three.js | runtime only | WebGL deliverable, not a print path; keep a static fallback |
| Geospatial 3D globe | Cesium | runtime only | only when the deliverable is a web globe with a real CRS |
| Very large volumes and complex transfer functions | ParaView | missing | use a batch pipeline and export PNG/MP4 plus the state file |
| Final lighting, hero render, animation | Blender | missing | keep the scene file and a data-driven glTF/OBJ export for provenance |

`gsvi` modules: `gsvi.data.volume_field`, `synth_dem` and `wind_field` for fixtures; `gsvi.palettes.to_cmap` and `analyze`; `gsvi.presets.matplotlib_rc` / `rc_context("3d")`; `gsvi.render.save_figure`, `save_pyvista` and `save_animation`; `gsvi.qa` for checks.

```bash
.venv/bin/python -m gsvi engines --capability 3d
.venv/bin/python -m gsvi preset --name 3d --format rc
.venv/bin/python -m gsvi palette-analyze --id batlow --json
.venv/bin/python -m gsvi qa out/volume_isosurface.png --json
```

## Quality gates

| Gate | Pass condition | Evidence |
|---|---|---|
| Expression justified | Any dimension above 2 has the variable, gain and cost clauses | caption and `.meta.json` |
| Gratuitous-3D test | No rejection trigger is present | reviewer note |
| Occlusion | At least 80% of claim-bearing marks visible from the chosen camera or a second view; ≤ 3 isosurfaces | rendered image |
| Depth cues | At least two independent cues that agree | rendered image |
| Scalar bar | Present for every scalar variable; units shown; range fixed across panels and frames | image and sidecar |
| Quantitative reading | Values that matter are readable from a 2D slice, inset or table | figure and caption |
| Camera and lighting | Projection, camera position and light direction recorded | `.meta.json` |
| Volume provenance | Transfer-function control points, isosurface levels and enclosed fractions recorded | sidecar |
| Vector and point provenance | Glyph subsampling, streamline seed and point-cloud subsample count with seed recorded | sidecar |
| Animation | Fixed `vmin`/`vmax`, fps and frame count recorded, keyframes and static fallback present, caption written | `.qa.json`, caption |
| Reproducibility | Script, synthetic generator and seed, engine and version recorded | `.meta.json` |
| Synthetic honesty | Fictional geography carries a visible note and a sidecar field | caption |
| Render QA | `gsvi qa` verdict PASS; CONDITIONAL_PASS has a written reason; FAIL and INSUFFICIENT_EVIDENCE block; NOT_RUN is not PASS | `.qa.json` |
| Visual QA | Opened at final size, checked in greyscale and deuteranopia, scalar colours still ordered | reviewer note |

Structural QA cannot prove a 3D figure is scientifically honest. It can prove the absence of structural defects; occlusion, threshold choice and camera fairness remain human checks.

## References

- `references/2d-25d-3d-4d.md` — expanded decision ladder, vertical-exaggeration formula, camera and lighting presets, depth-cue thresholds, quantitative-reading limits, 4D decomposition and failure modes.
- `references/volume-rendering.md` — volume versus isosurface versus slices, transfer-function control points, isosurface level selection from histograms, scalar and vector fields, glyphs, streamlines, point-cloud subsampling and QA.
- `references/animation.md` — fps, frame count, keyframes, fixed colour scales, static fallback construction, caption template, Matplotlib/PyVista/Plotly recipes and animation QA.

Repository examples: `examples/multidimensional/` is the canonical gallery for 3D and 4D fixtures; `examples/statistical/` holds the 2D charts this skill must not absorb; `examples/cartography/` and `examples/terrain/` hold the spatial basemaps. Run commands live in each module docstring; do not create an `examples/` directory inside this skill. Design tokens: `design-presets/3d.yaml`, `palettes/catalog.yaml`, `DESIGN_SYSTEM.md`.
