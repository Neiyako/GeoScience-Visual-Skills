# Terrain metrics: slope, aspect, contours, TRI/TPI, curvature and profiles

Every metric below is scale-dependent. A number without its kernel, window and
DEM resolution is not reproducible. State the definition and the window in the
caption or sidecar, not only in the code.

## 1. Slope

Slope is the magnitude of the surface gradient:

```text
slope = arctan( sqrt( (∂z/∂x)² + (∂z/∂y)² ) )
```

It is reported in degrees (0–90°) or percent (`100·tan(slope°)`). Percent
slope is not a linear scale: 45° is 100%, 60° is 173%.

### Horn 3×3 kernel

GIS software defaults to Horn's finite difference over a 3×3 window. With rows
increasing southward (north-up raster) and columns increasing eastward:

```python
import numpy as np
from scipy import ndimage

_KX = np.array([[-1, 0, 1],
                [-2, 0, 2],
                [-1, 0, 1]], dtype=float) / 8.0
_KY = np.array([[1, 2, 1],
                [0, 0, 0],
                [-1, -2, -1]], dtype=float) / 8.0

def slope_aspect(z, dx_m, dy_m):
    """Horn 3x3; rows increase southward, columns eastward."""
    dz_dx = ndimage.correlate(z, _KX, mode="nearest") / dx_m
    dz_dy = ndimage.correlate(z, _KY, mode="nearest") / dy_m
    slope = np.degrees(np.arctan(np.hypot(dz_dx, dz_dy)))
    aspect = np.degrees(np.arctan2(-dz_dx, -dz_dy)) % 360.0
    aspect[np.isclose(dz_dx, 0.0) & np.isclose(dz_dy, 0.0)] = np.nan
    return slope, aspect
```

The kernel is applied to elevations in metres; `dx_m` and `dy_m` must be in
metres. For a geographic grid, use the per-axis spacing from
`hillshade.md`; never pass degrees as if they were metres.

### Slope classes

These are illustrative, not universal. A geomorphology study, an erosion model
and an engineering slope map use different breaks; state the chosen breaks.

| Class | Degrees | Percent | Typical setting |
|---|---|---|---|
| Flat | 0–2 | 0–3.5 | valley floors, plateaus |
| Gentle | 2–5 | 3.5–8.7 | low hills, terraces |
| Moderate | 5–15 | 8.7–26.8 | rolling terrain |
| Steep | 15–30 | 26.8–57.7 | strong hillslopes |
| Very steep | 30–45 | 57.7–100 | cliffs and scarps |
| Cliff | > 45 | > 100 | rock walls |

Use a sequential palette (`batlow`, `cividis`) and a colorbar labelled
`Slope (°)` or `Slope (%)`. Do not use a diverging palette: slope has no
meaningful midpoint at zero in a diverging sense.

### Smoothing and resolution

- A 3×3 kernel on a noisy 1 m DEM measures noise as much as terrain. Smooth
  with a Gaussian σ = 0.5–1.5 pixels for display, and report the smoothing.
- Slope from a 90 m DEM is systematically gentler than slope from a 30 m DEM of
  the same terrain. Never compare slope distributions across resolutions without
  resampling to a common grid.
- In a geographic CRS, slope must use metric spacing. A degree grid with
  `dx = dy = 1` produces meaningless values.

## 2. Aspect

Aspect is the downslope direction, measured clockwise from north:

- 0° = north-facing, 90° = east-facing, 180° = south-facing, 270° = west-facing.
- Flat cells have no aspect; assign `NaN`, not 0. A value of 0 would be read as
  north-facing and bias every summary.

### Circular statistics

Aspect is circular. Never compute an arithmetic mean of 350° and 10° (it gives
180°, the opposite direction). Use vector averaging:

```python
rad = np.deg2rad(aspect[valid])
sin_mean = np.sin(rad).mean()
cos_mean = np.cos(rad).mean()
mean_direction = np.rad2deg(np.arctan2(sin_mean, cos_mean)) % 360.0
resultant_length = np.hypot(sin_mean, cos_mean)   # R in [0, 1]
circular_variance = 1.0 - resultant_length
```

`R` measures concentration: `R ≥ 0.7` is a strong preferred direction,
`0.3–0.7` is moderate, `< 0.3` is weak or dispersed. Report both the mean
direction and `R`; the mean alone can be misleading for a bimodal distribution.

### Eight-sector classes

For a categorical aspect map, use 45° sectors centred on the compass points:

| Sector | Range (clockwise from N) |
|---|---|
| N | 337.5–22.5° |
| NE | 22.5–67.5° |
| E | 67.5–112.5° |
| SE | 112.5–157.5° |
| S | 157.5–202.5° |
| SW | 202.5–247.5° |
| W | 247.5–292.5° |
| NW | 292.5–337.5° |

The sector index is `floor(((aspect + 22.5) % 360) / 45)`. Use
`gsvi-windrose` (eight cyclic hues, analyser PASS) for sectors, or `twilight`
for a continuous aspect raster. `twilight` is reported as `CONDITIONAL_PASS`
with a `cyclic-lightness` warning: the lightness range may imply an ordering
that does not exist. That is acceptable for direction if the cyclic legend and
caption make the encoding clear; it is not acceptable to switch to a sequential
ramp.

Never use a sequential or diverging palette for aspect. A cyclic legend should
be a compass ring or a circular colour wheel, not a horizontal ramp with
arbitrary ends.

### Aspect QA

- Confirm flat cells are masked.
- Confirm the seam at 0°/360° is invisible in the rendered image.
- Confirm the compass legend orientation matches the map's north.
- Report `R` and the number of valid cells.

## 3. Curvature and ridge/valley emphasis

Curvature highlights convex ridges and concave valleys. A practical proxy is
the negated Laplacian of a smoothed DEM:

```python
from scipy import ndimage

smooth = ndimage.gaussian_filter(z, sigma=1.5)
curv = -ndimage.laplace(smooth) / (dx_m * dy_m)
# positive = convex (ridge), negative = concave (valley), ~0 = planar
```

Sign conventions differ between software packages. State yours. The division by
pixel area gives an approximate 1/m curvature; because `ndimage.laplace` works in
pixel units, the exact scaling depends on grid spacing, especially on an
anisotropic geographic grid. For quantitative curvature, compute second
derivatives with `np.gradient` in metric coordinates.

- Smooth first (σ = 1–2 pixels); raw curvature is dominated by noise.
- Display with `vik` or `gsvi-anomaly` using a symmetric norm centred at 0
  (`TwoSlopeNorm(vcenter=0, vmin=-a, vmax=a)`, with `a` at the 98th percentile
  of `|curv|`). Never use a sequential palette.
- Use a low alpha (0.25–0.4) over a tint, or thin linework. Curvature is a
  supplementary signal; it must not compete with elevation or hillshade.
- Curvature is scale-dependent. A ridge at 30 m may vanish at 250 m. Report the
  smoothing scale and window.
- The Laplacian is a general curvature proxy, not profile or plan curvature.
  For process interpretation (flow acceleration versus convergence), compute
  the specific curvature the question requires.

## 4. Terrain Ruggedness Index (TRI)

TRI summarises local elevation difference. Two definitions are common; they
are not interchangeable:

- **Riley et al. (1999):** mean absolute difference between the centre cell and
  its eight neighbours.
- **Wilson et al. (2007):** root mean square difference (or standard deviation)
  over the same neighbourhood.

```python
def tri_riley(z):
    """Riley TRI, 3x3, metres. Edge cells replicate the border."""
    zp = np.pad(z, 1, mode="edge")
    acc = np.zeros_like(z, dtype=float)
    for dy in (0, 1, 2):
        for dx in (0, 1, 2):
            if dx == 1 and dy == 1:
                continue
            acc += np.abs(z - zp[dy:dy + z.shape[0], dx:dx + z.shape[1]])
    return acc / 8.0
```

- Units are metres (same as elevation).
- Window size is part of the definition: 3×3 is the default; 5×5 is used for
  coarser or smoother products. Report it.
- TRI increases with both steepness and roughness. It is not an erosion rate
  and not a slope substitute.
- Do not use universal class breaks across regions or resolutions. Use
  quantiles of the study area, or report the raw values with a continuous
  colorbar (`batlow`).
- If comparing two DEMs, resample to a common grid and report both resolutions.

## 5. Topographic Position Index (TPI)

TPI compares a cell to the mean of a surrounding annulus:

```text
TPI = z_centre − mean(z_annulus)
```

- Positive TPI: the cell sits above its surroundings (ridge, hilltop, upper
  slope).
- Negative TPI: the cell sits below its surroundings (valley, depression,
  lower slope).
- Near zero: planar or mid-slope.

```python
def tpi(z, inner=3, outer=15):
    """Square annulus TPI; inner/outer are odd window widths in cells."""
    from scipy import ndimage
    mean_outer = ndimage.uniform_filter(z, size=outer, mode="nearest")
    mean_inner = ndimage.uniform_filter(z, size=inner, mode="nearest")
    annulus = (mean_outer * outer**2 - mean_inner * inner**2) / (outer**2 - inner**2)
    return z - annulus
```

- The window defines the landform scale. Multi-scale TPI uses several windows:
  3–5 cells for fine ridges, 15–25 for hillslopes, 35–51 for broad valleys.
  Report every window used.
- Use `vik` or `gsvi-anomaly` with a symmetric norm centred at 0. Colour-bar
  label: `TPI (m)`.
- A common starting threshold is ±1σ of the TPI distribution; it is a display
  aid, not a universal classification. State it.
- TPI is sensitive to the annulus shape and to nodata edges. Mask or ignore
  edges, and do not let a filled void create a false ridge.

## 6. Contours

Contours are a vector overlay, not a replacement for a tinted raster. Use them
when exact elevations matter or when the figure must be readable without a
colorbar.

### Interval selection

Choose a minor interval that gives roughly 5–10 lines across the steepest part
of the map, and an index interval every fourth or fifth minor line. A starting
table:

| Elevation range | Minor interval | Index interval |
|---|---|---|
| < 200 m | 10 m | 50 m |
| 200–1,000 m | 50 m | 250 m |
| 1,000–3,000 m | 100 m | 500 m |
| > 3,000 m | 200–500 m | 1,000 m |

These are starting points; map scale and relief decide. Too many contours
produce a dark mat that hides the hillshade.

```python
levels = np.arange(np.floor(z.min() / interval) * interval,
                   z.max() + interval, interval)
cs = ax.contour(lon2d, lat2d, z, levels=levels,
                colors="#4d4d4d", linewidths=0.35, zorder=4)
ax.clabel(cs, fmt="%d", fontsize=7, inline=True)
```

- Index contours: redraw every fifth level with linewidth 0.6–0.8 pt.
- Labels: 7–8 pt, inline, repeated along long contours; add a white halo only
  if the line crosses dark relief.
- Bathy contours: dashed below sea level; the zero contour heavier and labelled.
- Contours over hillshade: keep them thin and muted, or omit them. A 0.5 pt
  line at 60% opacity is usually enough.
- Do not label every contour; label index contours and leave the rest to the
  colorbar.

## 7. Profiles

A profile is a sampled transect. Its vertical exaggeration must be stated, and
the transect line must appear on the map as A–A′ (or the panel's chosen
convention).

```python
from scipy.ndimage import map_coordinates

rows = np.linspace(r0, r1, 400)
cols = np.linspace(c0, c1, 400)
profile = map_coordinates(z, [rows, cols], order=1, mode="nearest")
```

- Sample in the raster's row/column space, then convert distance to kilometres
  in the projected CRS. For a geographic transect, use a geodesic distance
  (`pyproj.Geod`) rather than degrees.
- Plot distance (km) on x and elevation (m) on y. Label both axes with units.
- Show A and A′ at the profile ends and draw the same line on the map panel.
- State the vertical exaggeration (VE) in the panel or caption.

### Vertical exaggeration

```text
VE = horizontal scale (m per cm on page) / vertical scale (m per cm on page)
```

Example: 100 km across 10 cm is 10 km/cm; 5 km of relief across 5 cm is
1 km/cm; VE = 10×. A profile with VE = 1 is truthful; 2–5 is common for print;
10–20 is strongly exaggerated and must be labelled; > 20 is schematic.

| VE | Use | Warning |
|---|---|---|
| 1 | measurement, teaching true shape | may look flat for low relief |
| 2–5 | most publication profiles | state the value |
| 10–20 | emphasising small relief | slopes are visually steepened |
| > 20 | schematic only | do not measure gradients from the drawing |

VE affects apparent slope and any length or area measured on the surface;
horizontal plan distances are unchanged. A slope angle read from a VE = 10
profile is not the terrain slope. If the question is quantitative, provide the
true-scale profile or the DEM-derived slope map alongside.

## 8. Reporting table

| Metric | Units | Kernel / window | Palette | Must report |
|---|---|---|---|---|
| slope | ° or % | Horn 3×3, metric spacing | `batlow`, `cividis` | kernel, smoothing, resolution |
| aspect | ° clockwise from N | Horn 3×3, metric spacing | `twilight`, `gsvi-windrose` | flat mask, circular mean, R |
| curvature | m⁻¹ (approx.) | 3×3 Laplacian after σ smoothing | `vik`, `gsvi-anomaly` | sign convention, σ, scaling |
| TRI | m | 3×3 or 5×5 | `batlow` | Riley vs Wilson, window, resolution |
| TPI | m | square annulus (inner/outer) | `vik`, `gsvi-anomaly` | window, threshold, sign convention |
| contours | m | interval and index interval | ink | interval, index every n, datum |
| profile | m vs km | transect sampling | ink | endpoints, distance method, VE |

## 9. QA checks

1. Test `slope_aspect` on a synthetic plane with a known gradient: a 45°
   plane descending to the east must return slope 45° and aspect 90° in its
   interior; a plane descending to the north must return aspect 0°.
2. Confirm flat cells are `NaN`, not 0.
3. Confirm no NaN or inf values enter the colorbar or the statistics.
4. Confirm every metric's window, kernel and smoothing are recorded.
5. Confirm slope/aspect were computed in metres, not degrees.
6. Confirm aspect uses a cyclic palette and a compass legend.
7. Confirm TPI/curvature are centred at 0 with a symmetric norm.
8. Check the rendered PNG at final size: contour labels legible, no moiré from
   dense contours, no clipped colorbars.
9. Check greyscale: slope and TRI must remain readable without hue; aspect may
   require labels or sectors.
10. If a GIS result is available, compare a sample of cells and report the
    difference; do not claim agreement without a check.
