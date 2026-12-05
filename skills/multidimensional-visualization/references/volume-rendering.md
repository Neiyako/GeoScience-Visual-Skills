# Volume Rendering, Isosurfaces and Vector Fields

Companion to `SKILL.md`. This file covers the representation choice inside a
3D field, transfer functions, isosurface thresholds, scalar and vector
encodings, point-cloud subsampling and the reproducibility record. All data
are synthetic fixtures from `gsvi.data`; no step downloads anything.

## 1. Representation choice

| Representation | Best for | Strengths | Weaknesses | Prerequisite |
|---|---|---|---|---|
| Volume rendering | Internal structure, weak or continuous signal | Shows everything above the opacity floor; no threshold cliff | Transfer-function dependent; depth ambiguity | A scalar grid with a meaningful low-signal floor |
| Isosurface | A boundary or threshold surface | Exact geometry; easy to measure area and volume | Threshold choice creates or erases structure | A defensible level from histogram or domain rule |
| Slice stack | Quantitative reading at known positions | Values readable; no occlusion | Sparse sampling; misses structure between slices | Known slice positions tied to the science |
| Point cloud | Samples, not a continuous field | Honest about sampling; no interpolation | Overplotting; no surface | Points with coordinates and optional attributes |
| Glyphs | Vector direction and magnitude at samples | Direction and speed in one mark | Clutter; arrow length depends on scale factor | Vector field plus a density strategy |
| Streamlines | Flow paths and connectivity | Shows integration and topology | Seed-dependent; hides slow regions | Vector field plus a seed geometry |

Decision rule: use **volume rendering** when the claim is "there is structure
inside"; use **isosurfaces** when the claim is "this threshold surface exists
and has this shape"; use **slices** when the claim is "the value at this
position is X"; use **points** when the claim is about sampling; use
**glyphs or streamlines** when direction is the claim.

## 2. Grid preparation

`gsvi.data.volume_field(shape=(nz, ny, nx))` returns `x`, `y`, `z` vectors and
`values` with shape `(nz, ny, nx)`. VTK point order is x fastest, then y, then
z; C-order `ravel()` of that array matches VTK. Set origin and spacing from the
coordinate vectors, including anisotropic spacing.

```python
import numpy as np
import pyvista as pv
from gsvi.data import volume_field

x, y, z, values, meta = volume_field(shape=(64, 64, 64))
nz, ny, nx = values.shape

grid = pv.ImageData(dimensions=(nx, ny, nz))
grid.origin = (x[0], y[0], z[0])
grid.spacing = (x[1] - x[0], y[1] - y[0], z[1] - z[0])
grid["density"] = values.ravel()          # x fastest, as VTK expects
```

Rules:

- Record the grid shape, origin, spacing and units in the sidecar. A volume
  without spacing is a picture, not a measurement.
- Mask nodata before the transfer function. NaN or a sentinel value rendered
  as a real low value invents structure.
- For a derived field, record the derivation (gradient, maximum intensity
  projection, smoothing kernel and its width).
- Keep the raw values and units for the scalar bar. Normalise only the
  opacity mapping, not the label.

## 3. Transfer functions

A transfer function maps scalar value to colour and opacity. It is a scientific
choice and must be recorded as control points, not hidden in a default.

| Scalar range | Starting opacity | Purpose |
|---|---|---|
| Below noise floor | 0.00 | Remove background and interpolation noise |
| 5–25% | 0.02–0.08 | Faint context, if it is real |
| 25–60% | 0.15–0.45 | Main body |
| 60–90% | 0.55–0.80 | High concentrations or peaks |
| 90–100% | 0.85–1.00 | Maxima, only when they are real |

These are starting points, not house values. Adjust against the histogram and
record the final `(value, opacity)` pairs. Keep the maximum opacity below 1.0
when an interior maximum must remain visible through the outer shell.

Colour limits:

- Set `clim` from robust percentiles, for example 1st–99.5th, not from the
  absolute maximum. A single outlier must not compress the ramp.
- State the clipping in the caption: "colour limits 1st–99.5th percentile;
  values above 0.93 clipped".
- Use sequential or density palettes: `inferno`, `magma`, `batlow`, `thermal`,
  `dense`, `gsvi-density`. Never a qualitative set, never rainbow/jet.

```python
import numpy as np
import pyvista as pv
from gsvi.data import volume_field
from gsvi.palettes import to_cmap
from gsvi.render import save_pyvista

x, y, z, values, meta = volume_field(shape=(64, 64, 64))
nz, ny, nx = values.shape
grid = pv.ImageData(dimensions=(nx, ny, nz))
grid.origin = (x[0], y[0], z[0])
grid.spacing = (x[1] - x[0], y[1] - y[0], z[1] - z[0])
grid["density"] = values.ravel()

lo, hi = (float(v) for v in np.percentile(values, [1.0, 99.5]))
pv.OFF_SCREEN = True
plotter = pv.Plotter(off_screen=True, window_size=(1600, 1100))
plotter.add_volume(
    grid, scalars="density", cmap=to_cmap("inferno"), clim=(lo, hi),
    opacity=[0.00, 0.00, 0.05, 0.20, 0.55, 0.90],
    blending="composite",
    scalar_bar_args={"title": "Density (a.u.)"},
)
plotter.camera_position = "iso"
save_pyvista(plotter, "out/volume_render.png", width=1600, height=1100, dpi=300,
             meta={"title": "Synthetic volume rendering",
                   "data": {"synthetic": True, "generator": meta["generator"],
                            "seed": meta["seed"], "clim": [lo, hi]}})
plotter.close()
```

Blending modes:

| Mode | Behaviour | Use | Avoid |
|---|---|---|---|
| `composite` | Front-to-back accumulation with opacity | General structure | Very dense volumes without opacity tuning |
| `maximum` | Brightest value along each ray | Hot spots, sparse high signal | Thick bodies where depth matters |
| `additive` | Sums contributions | Sparse glowing signal | Dense volumes; saturates quickly |
| `minimum` | Darkest value along each ray | Hollow or low-value structure | Most publication fields |

Check the transfer function at three probe values: the 1st percentile, the
median and the 99.5th percentile. If the median is invisible, the figure shows
only the tails; if the maximum is invisible, the caption overclaims.

## 4. Isosurface level selection

An isosurface is only as honest as its threshold. Select it from the histogram
or from a stated domain rule; never from a round number chosen for appearance.

| Method | Rule | Caveat |
|---|---|---|
| Histogram valley | First local minimum above the background mode | Needs 64–128 bins; noisy for small grids |
| Percentile | 90th–95th percentile of the field | Assumes the tail is signal; fails for bimodal fields |
| Domain threshold | A published detection limit or regulatory value | Record the source and unit |
| Otsu | Maximise between-class variance | Assumes two classes; may split noise |
| Enclosed fraction | Accept 2–30% of the domain | A sanity check, not a selector |

```python
import numpy as np
from gsvi.data import volume_field

x, y, z, values, meta = volume_field(shape=(64, 64, 64))
hist, edges = np.histogram(values, bins=64)
centres = 0.5 * (edges[:-1] + edges[1:])
background_mode = float(centres[int(np.argmax(hist))])
span = float(centres[-1] - centres[0])

level = None
above = np.where(centres > background_mode + 0.05 * span)[0]
for i in above[1:-1]:
    if hist[i] < hist[i - 1] and hist[i] <= hist[i + 1]:
        level = float(centres[i])
        break
if level is None:
    level = float(np.percentile(values, 90.0))

fraction = float((values >= level).mean())
print(f"level={level:.3f}, enclosed fraction={fraction:.1%}")
```

Rules:

- Prefer a level with enclosed fraction 2–30%. Below 1% the surface is likely
  noise; above 40% it is a blob that hides the interior.
- Use at most three levels. Nest opacity 0.85, 0.45 and 0.25 from inner to
  outer, or outer to inner according to what is being compared.
- If the histogram is unimodal with no valley, do not invent an isosurface.
  Use volume rendering or a slice stack and say why.
- Record the method, the level, the enclosed fraction and the histogram bin
  count in the sidecar.
- For a time series, keep the level fixed across time unless the level itself
  is the analysed quantity; state either choice.

Using `grid` from section 2 and `plotter` from section 3:

```python
iso = grid.contour([level], method="marching_cubes")
plotter.add_mesh(iso, cmap=to_cmap("batlow"), opacity=0.9,
                 smooth_shading=True,
                 scalar_bar_args={"title": "Density (a.u.)"})
```

## 5. Scalar fields and quantitative reading

- A scalar bar is mandatory for every scalar variable. Label the quantity and
  unit; use a fixed range across panels and frames.
- Volume rendering is for structure, not exact values. If the caption states
  a number, add a 2D slice, an inset profile or a table.
- Orthogonal slices at stated coordinates are the cheapest quantitative
  supplement: draw them as thin opaque planes with the same colour scale.
- Do not place a colourbar for a categorical label volume; use a labelled
  legend with the category names.
- If the scalar is signed, use a diverging palette centred on 0 or a stated
  reference, and set `clim` symmetrically.

## 6. Vector fields: glyphs and streamlines

Glyphs encode direction and magnitude at sampled points. They are not a
continuous surface; density and scale factor are choices that change the
message.

| Parameter | Starting value | Effect |
|---|---|---|
| Glyph subsample | Every 2nd–4th grid point per axis | Controls clutter and render time |
| Scale factor | 0.3–0.8 of a grid cell | Arrow length; record it |
| Colour | Magnitude, sequential palette | Adds speed; needs a scalar bar |
| Geometry | `pv.Arrow()` or a cone | Arrow shape; keep one shape per figure |
| Scale mode | `scale="magnitude"` | Length encodes speed; state it |

```python
import numpy as np
import pyvista as pv
from gsvi.data import volume_field

x, y, z, values, meta = volume_field(shape=(48, 48, 48))
stride = 3
sub = values[::stride, ::stride, ::stride]
zz, yy, xx = np.meshgrid(z[::stride], y[::stride], x[::stride], indexing="ij")
gz, gy, gx = np.gradient(sub, z[::stride], y[::stride], x[::stride])

cloud = pv.PolyData(np.column_stack([xx.ravel(), yy.ravel(), zz.ravel()]))
cloud["vectors"] = np.column_stack([gx.ravel(), gy.ravel(), gz.ravel()])
cloud["magnitude"] = np.linalg.norm(cloud["vectors"], axis=1)
glyphs = cloud.glyph(orient="vectors", scale="magnitude", factor=0.4)
```

Passing the coordinate vectors makes the gradient physical; without them the
result is per-index. The gradient of a scalar field points uphill; state that
direction or negate it if the physical vector is downhill. Never present a
gradient glyph field as a measured flow field.

Streamlines integrate a vector field from seed points. Seed placement is the
main source of bias: a rake on one plane shows one slice of the flow, not the
whole field.

| Parameter | Starting value | Rule |
|---|---|---|
| Seed geometry | `pv.Line` rake or a small `pv.Plane` | State the seed location and spacing |
| Integration direction | `"both"` for internal sources, `"forward"` for sources | Direction changes the visible topology |
| `max_steps` | 300–1000 | Too low truncates; too high wanders into noise |
| Tube radius | 0.5–2 px equivalent | Thin enough not to occlude |
| Colour | Speed magnitude or a single ink colour | Colour by speed only with a scalar bar |

Using an `ImageData` grid built as in section 2, with `vectors` and
`magnitude` attached:

```python
seed = pv.Line((x[0], 0.0, z[1]), (x[-1], 0.0, z[1]), resolution=25)
streams = grid.streamlines_from_source(seed, vectors="vectors",
                                       max_steps=400,
                                       integration_direction="both")
plotter.add_mesh(streams, color="#1a1a1a", line_width=2,
                 render_lines_as_tubes=True)
```

Pitfalls:

- Arrows scaled by magnitude can overlap into a solid mat; subsample first.
- A glyph figure without a scale reference is qualitative only. State the
  scale factor or add a reference arrow.
- Streamlines seeded only in fast regions hide recirculation and stagnation.
- A single seed plane is a slice, not a volume; say "streamlines seeded on the
  z = 0.9 plane", not "the flow field".

## 7. Point clouds

| Point count | Strategy | Mark | Note |
|---|---|---|---|
| ≤ 100,000 | Draw all points | 2–4 px, opaque | Colour by one attribute only |
| 100,000–1,000,000 | Random or voxel subsample to 100,000–300,000 | 2–3 px, alpha 0.5–0.8 | Record the seed and kept count |
| 1,000,000–10,000,000 | Voxel downsample or density raster | Density colour | PyVista may be slow; ParaView or deck.gl |
| > 10,000,000 | Out-of-core or rasterised density | 2D density image | Do not render raw points in a print figure |

```python
import numpy as np
import pyvista as pv
from gsvi.data import volume_field

x, y, z, values, meta = volume_field(shape=(48, 48, 48))
rng = np.random.default_rng(23)
zz, yy, xx = np.meshgrid(z, y, x, indexing="ij")
points = np.column_stack([xx.ravel(), yy.ravel(), zz.ravel()])
keep = rng.choice(points.shape[0], size=40_000, replace=False)
cloud = pv.PolyData(points[keep])
cloud["density"] = values.ravel()[keep]
```

Rules:

- Subsample randomly with a recorded seed, or voxel-downsample with a recorded
  voxel size. Do not drop points by a data-dependent rule that biases the
  cloud.
- Point size and alpha are not data. State them in the caption if the figure
  is used for density comparison.
- Never fit a surface to a point cloud and present the surface as measured.
  If a surface is fitted, show the points and label the fit.

## 8. Engine specifics

| Engine | Volume | Isosurface | Vectors | Point cloud | Status |
|---|---|---|---|---|---|
| PyVista / VTK | `add_volume` | `contour` | `glyph`, `streamlines_from_source` | `PolyData` | available; primary |
| ParaView | Full transfer-function editor | Yes | Yes | Yes | missing; batch + state file |
| Blender | Cycles volume shader | Marching cubes via geometry nodes | Limited | Yes | missing; final-lighting only |
| Plotly | `go.Volume` | `go.Isosurface` | `go.Scatter3d` lines | `go.Scatter3d` | available; static PNG needs Kaleido (missing) |
| Three.js | Custom shader / 3D texture | Marching cubes add-on | Custom | `Points` | runtime only; web |
| Cesium | 3D Tiles / custom | Custom | Custom | `PointPrimitive` | runtime only; geospatial web |

Plotly `go.Volume` and `go.Isosurface` are real and interactive, but this
machine has no Kaleido, so a static PNG cannot be exported from Plotly here.
Use PyVista for print and Plotly only for an interactive HTML deliverable with
its own static fallback.

## 9. QA checklist

- [ ] Grid shape, origin, spacing and units are recorded.
- [ ] Nodata and noise floor are masked and the mask is described.
- [ ] Transfer-function control points and `clim` are recorded.
- [ ] Isosurface method, level, enclosed fraction and bin count are recorded.
- [ ] At most three isosurfaces; opacity ordering is stated.
- [ ] Vector glyph subsample, scale factor and direction convention are recorded.
- [ ] Streamline seed geometry, direction and `max_steps` are recorded.
- [ ] Point-cloud subsample count and seed are recorded.
- [ ] Scalar bar has a quantity, unit and fixed range.
- [ ] Camera, projection and lighting are recorded.
- [ ] The rendered PNG was opened; no internal maximum is hidden by opacity.
- [ ] `gsvi qa` returns PASS, or CONDITIONAL_PASS with a written reason.

```bash
.venv/bin/python -m gsvi qa out/volume_render.png --json
.venv/bin/python -m gsvi palette-analyze --id inferno --json
```
