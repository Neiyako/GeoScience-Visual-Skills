# Blending, alpha and relief hierarchy

A terrain figure usually combines two layers: a **hypsometric tint** that
encodes elevation through hue, and a **hillshade** that encodes surface form
through luminance. The blend must keep the tint readable as data while letting
the relief read as shape. The default failure is not "too little relief"; it is
relief so strong that the colourbar no longer means what it says.

## 1. Two-layer model

Let `T` be the tint RGB in [0, 1] and `H` the hillshade in [0, 1], replicated to
three channels. The common blends are:

| Mode | Formula | Effect on tint |
|---|---|---|
| multiply + opacity | `out = (1−α)·T + α·(T·H)` | preserves hue; darkens with a proportional scale |
| soft light | W3C soft-light curve (below) | gentle contrast; preserves midtones |
| overlay | `out = 2TH` if `T ≤ 0.5`, else `1 − 2(1−T)(1−H)` | strong contrast; saturation and hue shift |
| HSV | hue/sat from `T`, value from `H` | crisp relief; lightness of the tint is replaced |
| screen | `out = 1 − (1−T)(1−H)` | lightens; useful only on dark backgrounds |

Matplotlib exposes the middle three through
`LightSource.shade_rgb(rgb, elevation, blend_mode="soft"|"overlay"|"hsv")`;
the default is `"hsv"`, so pass the mode explicitly. A custom callable is
accepted as `blend_mode=func(rgb, illum, **kwargs)`.

Soft light, for reference (W3C):

```text
if H <= 0.5:
    out = T − (1 − 2H)·T·(1 − T)
else:
    out = T + (2H − 1)·(G(T) − T)
G(T) = sqrt(T)                         if T <= 0.25
G(T) = ((16T − 12)·T + 4)·T            otherwise
```

**Colorbar fidelity rule.** If the figure carries an elevation colorbar, use
multiply or soft light. Overlay and HSV can shift the colours enough that the
colorbar no longer predicts the map. If you use them, verify the colorbar
against the rendered tint, or switch to a pictorial figure without a
quantitative colour claim.

## 2. Alpha ranges

| Role | Alpha | Tint saturation | Hillshade | Notes |
|---|---|---|---|---|
| Dominant landform | 0.50–0.60 | full | single 315°/45° | relief is the result; a colorbar may still be present |
| Shared relief | 0.35–0.55 | 90–100% | single or 4-way | general terrain map with rivers, labels or stations |
| Subdued backdrop | 0.20–0.40 | 40–70% desaturated | 4-way or soft single | weather, precipitation, temperature or thematic raster on top |
| Weather/thematic minimum | 0.20–0.30 | 50–70% desaturated | grey, soft | the field must remain the only strong signal |
| Analytical monochrome | 1.0 | none | single or multi | slope/TRI/landform interpretation; no tint competition |

Rules:

- Alpha above 0.60 is for monochrome analytical shading or a pictorial relief
  without a quantitative colorbar. Above 0.60 the tint is mostly a darkening
  layer and the colorbar becomes unreliable.
- Never apply relief at full opacity under a categorical overlay; the classes
  will not be separable.
- Alpha and saturation move together: as relief becomes subordinate, reduce
  both. A saturated tint at alpha 0.25 still competes.
- Record the alpha and blend mode in the sidecar. "Hillshade at 45%" is a
  reproducible statement; "subtle hillshade" is not.

## 3. Subdued versus dominant

| Question | Subdued | Shared | Dominant |
|---|---|---|---|
| What is the message? | the thematic field | terrain context with overlays | landform, geomorphology, relief |
| How many overlays? | one strong raster or many points | rivers, labels, stations | none or thin linework |
| Does the tint carry a colorbar? | often no; relief is background | yes, secondary | yes, primary |
| Tint saturation | 30–60% of normal | 90–100% | 100% |
| Hillshade alpha | 0.20–0.40 | 0.35–0.55 | 0.50–0.60 |
| Hillshade mode | multi-directional or soft | single 315° | single 315° |
| Light altitude | 45° or higher to calm shadows | 45° | 30–45° if relief is subtle |
| Typical example | precipitation over terrain | terrain with river network | physiographic plate |

If the thematic layer uses a diverging palette, a warm hypsometric tint will
fight it. In that case use a neutral grey hillshade or a strongly desaturated
tint, not the full `gsvi-hypsometric` ramp.

## 4. Desaturation recipe

Blend the tint toward a neutral paper colour before applying the hillshade:

```python
import numpy as np

def desaturate(rgb, amount=0.5, neutral=(0.86, 0.84, 0.80)):
    """amount 0 = unchanged, 1 = neutral grey."""
    neutral = np.asarray(neutral, dtype=float)
    return rgb * (1.0 - amount) + neutral * amount
```

- `amount = 0.4–0.7` is the subdued range.
- Desaturation lowers the colourbar's discriminability. If a colorbar is
  required, keep enough saturation for adjacent elevation bands to remain
  distinguishable, or replace the colorbar with labelled contour bands.
- Do not desaturate only the hillshade; desaturate the tint. A grey hillshade
  over a saturated tint still leaves a saturated map.
- Check greyscale after desaturation: the relief and the field must remain
  separable by lightness, not only by hue.

## 5. Lighting consistency

One figure has one sun unless the figure explicitly compares lighting
regimes.

- Use the same azimuth and altitude in every relief panel, including insets.
- For a 3D view, set the scene light to the same azimuth and altitude as the 2D
  hillshade. Do not let the camera become the light.
- If the DEM array is rotated before the hillshade is computed, rotate the light
  azimuth by the same angle; if a finished image is rotated, the baked-in
  illumination rotates with it. A north-up map with a NW sun is the default.
- Multi-directional hillshade is not a sun. Label it as a cartographic device
  when the distinction matters; never mix it with a single-light panel without
  saying so.
- Record the light parameters in the sidecar even when the figure looks
  obvious.

### No fake cast shadows

Hillshade clamps negative illumination to zero: that is local self-shadowing on
slopes facing away from the light. It is not a cast shadow from one ridge onto
another, and it has no penumbra. Do not add:

- drop shadows behind ridges or labels that sit on terrain;
- offset, blurred dark copies of the DEM;
- ray-traced shadows without a physical horizon computation and a stated sun
  position;
- vignettes or radial darkening that imply a light source.

If true cast shadows are part of the analysis, compute them explicitly (horizon
or ray tracing), label the method and sun geometry, and do not mix them with
Lambertian hillshade in the same panel without a note. Labels may use a white
halo; that is typographic contrast, not a cast shadow.

## 6. Vertical exaggeration

Vertical exaggeration (VE) is the factor by which the vertical axis is
stretched relative to the horizontal axis. For a profile, compute it as
horizontal ground distance per centimetre divided by vertical ground distance
per centimetre: 10 km/cm horizontal and 1 km/cm vertical give VE = 10. It
applies to:

- a 3D mesh, where `Z = elevation · VE`;
- a 2.5D perspective drape, where the surface is warped into an oblique view;
- a profile, where the vertical axis is stretched relative to the horizontal
  axis.

A plain hillshade map is 2D; it has no VE because it has no vertical axis. Do
not call it 2.5D merely because the shading looks three-dimensional.

| VE | Use | Consequence |
|---|---|---|
| 1 | truthful geometry, measurement, teaching true shape | low relief can look flat |
| 1.5–3 | most print relief and 3D terrain | modest steepening; state it |
| 3–5 | low-relief plains, subtle escarpments | slopes and lengths visibly distorted |
| 5–10 | schematic/illustrative | not for measurement |
| > 10 | strongly schematic | avoid unless the distortion is the point |

State VE in the caption and in the sidecar (`meta.vertical_exaggeration`). For
a perspective view, also state the viewpoint azimuth and elevation. VE changes
apparent slope by approximately `arctan(VE · tan β)`; a 10° slope at VE = 5
looks like about 41°. Never measure gradients, areas or distances from an
exaggerated view.

### PyVista 3D terrain

```python
import numpy as np
import pyvista as pv
from gsvi.palettes import to_cmap

# x_m, y_m and elevation must all be metres; reproject first if they are not.
X, Y = np.meshgrid(x_m, y_m)
Z = elevation * ve                       # ve is the stated vertical exaggeration
grid = pv.StructuredGrid(X, Y, Z)
grid["elevation"] = elevation.ravel(order="F")

xc, yc, zc = float(X.mean()), float(Y.mean()), float(Z.mean())
span = float(max(np.ptp(X), np.ptp(Y)))
az, alt = np.deg2rad(315.0), np.deg2rad(45.0)
light_pos = (xc + span * np.sin(az) * np.cos(alt),
             yc + span * np.cos(az) * np.cos(alt),
             zc + span * np.sin(alt))

plotter = pv.Plotter(off_screen=True, window_size=(1600, 1000))
plotter.add_mesh(grid, scalars="elevation", cmap=to_cmap("gsvi-hypsometric"),
                 lighting=True, ambient=0.30, diffuse=0.70, specular=0.0,
                 scalar_bar_args={"title": "Elevation (m)"})
plotter.remove_all_lights()
plotter.add_light(pv.Light(position=light_pos, focal_point=(xc, yc, zc),
                           intensity=0.8))
plotter.camera_position = [(xc - span, yc - span, zc + span), (xc, yc, zc), (0, 0, 1)]
plotter.screenshot("out/terrain3d.png")
plotter.close()
```

The code sets the scene light from the same 315°/45° geometry as the 2D
hillshade. `StructuredGrid` point scalars follow Fortran order; verify one
corner value after assigning `elevation.ravel(order="F")`. A z-axis label or a
scalar bar with metres is mandatory; a 3D view without a vertical scale invites
misreading.

## 7. QA checklist

1. Confirm the blend mode and alpha are recorded in the sidecar and match the
   code.
2. Confirm the elevation colorbar still predicts the rendered tint. Compare a
   few sampled elevations against their colours.
3. Confirm the relief alpha is in the intended role range: dominant 0.50–0.60,
   shared 0.35–0.55, subdued 0.20–0.40.
4. Confirm the tint was desaturated, not only the hillshade, for a subdued map.
5. Check greyscale and deuteranopia: the thematic field and the relief must
   remain separable.
6. Confirm one light azimuth/altitude across all panels and the 3D light.
7. Confirm no drop shadows, offset blurs, vignettes or uncomputed cast shadows.
8. Confirm VE is stated in the caption and sidecar for every 2.5D/3D view.
9. Confirm the 3D mesh has metres on all three axes and a vertical scale.
10. Open the PNG at final print size; if the relief disappears at 100%, the
    alpha is too low for the role or the tint is too dark.
