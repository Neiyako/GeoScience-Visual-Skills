# Hillshade: defaults, z-factor and multi-directional light

Hillshade is an illumination layer, not a data layer. It encodes surface form by
computing the reflectance of each cell's normal under a directional light. It
must never be colour-barred as elevation, and it must never be presented as a
physical simulation of sunlight and cast shadows.

## 1. What the layer means

- **It is local.** Each pixel's brightness depends on its own slope and aspect
  relative to the light; a ridge does not cast a shadow onto the valley behind
  it.
- **Self-shadowing is physical.** Where the surface faces away from the light,
  the cosine term goes negative and is clamped to zero. That is local
  self-shadowing, not a cast shadow.
- **It is directional.** A single light hides linear features parallel to its
  azimuth. This is why analytical relief often uses multi-directional light.
- **It is unitless.** Hillshade values run from 0 (unlit) to 1 (fully lit).
  Elevation units belong to the tint and its colorbar.

## 2. Reflectance formula

Let:

- `β` be slope (0° flat, 90° vertical),
- `Ω` be aspect, the downslope azimuth clockwise from north,
- `A` be the sun azimuth clockwise from north,
- `h` be the sun altitude above the horizon,
- `Z = 90° − h` be the solar zenith angle.

The standard Lambertian hillshade is

```text
H = max(0, cos Z · cos β + sin Z · sin β · cos(A − Ω))
```

`H` is in [0, 1]. The first term is the illumination of a horizontal surface;
the second adds the effect of slope facing toward or away from the light. The
maximum occurs when the surface aspect equals the sun azimuth.

Matplotlib implements the same geometry in `LightSource.hillshade()`, which
returns a float array in [0, 1]:

```python
from matplotlib.colors import LightSource

ls = LightSource(azdeg=315, altdeg=45)
hs = ls.hillshade(elev_north_up, vert_exag=z, dx=dx_m, dy=dy_m)
```

`LightSource` assumes row 0 is the northern edge of the raster and internally
negates `dy` to match image coordinates. A DEM read by `rasterio` is normally
north-up. If the array is south-up (row 0 = southern edge), flip it with
`elev_north_up = elev_south_up[::-1, :]` before computing; do not try to fix
orientation only in `imshow`. Getting this wrong mirrors the north–south light
component, so a northwest sun behaves like a southwest sun — a subtle but
persistent error.

## 3. Defaults

| Parameter | Default | Range | Effect | When to change |
|---|---|---|---|---|
| azimuth | 315° (NW) | 270–360° | direction of the light; NW matches the reading direction and the cartographic convention | almost never for a single-light map; record any other value |
| altitude | 45° | 30–65° | low sun lengthens shadows and accents subtle relief; high sun flattens | 30–35° for low-relief plains; 55–65° for very rugged terrain or to calm harsh contrast |
| z-factor | 1.0 (physical) | 1.5–3.0 visual | multiplies elevation before the gradient; a visual exaggeration | low-relief DEMs, coarse grids, or a deliberate pictorial effect |
| fraction | 1.0 | 0.8–1.2 | contrast stretch around mid-grey; >1 clips at 0 and 1 | small contrast lift only; never as a substitute for z |
| nodata | masked | — | unlit voids corrupt every downstream gradient | always |

Record azimuth, altitude, z-factor, `dx`, `dy` and the array orientation in the
sidecar (`meta`). A reader must be able to reproduce the illumination.

## 4. z-factor: latitude and resolution

The z-factor (Matplotlib's `vert_exag`) is the multiplier applied to elevation
before the horizontal gradient is taken. It has two jobs: correcting unit
mismatches and providing a deliberate visual exaggeration. The two must not be
confused.

### 4.1 Projected grid in metres

If x, y and elevation are all in metres, `vert_exag = VE`, where `VE = 1` is
physically correct and `VE = 1.5–3` is a stated visual exaggeration. A projected
CRS with a metre grid needs no latitude correction.

### 4.2 Geographic grid in degrees

A degree of longitude shrinks with latitude. A grid in degrees is also
anisotropic: one row step is about 110.54 km, while one column step is
`111.32·cos(lat)` km. Convert both axes before computing:

```python
dx_m = 111320.0 * np.cos(np.deg2rad(lat_mid)) * (lon1 - lon0) / nx
dy_m = 110540.0 * (lat1 - lat0) / ny
hs = ls.hillshade(elev, vert_exag=VE, dx=dx_m, dy=dy_m)
```

If the API is given degrees instead, the equivalent correction for elevation in
metres is `vert_exag = VE / (111320·cos(lat))`. The base factor is tiny:

| Latitude | Metres per ° longitude | Base z per metre of elevation | Base z with visual VE = 2 |
|---|---|---|---|
| 0° | 111,320 | 8.98×10⁻⁶ | 1.80×10⁻⁵ |
| 15° | 107,530 | 9.30×10⁻⁶ | 1.86×10⁻⁵ |
| 30° | 96,410 | 1.04×10⁻⁵ | 2.07×10⁻⁵ |
| 45° | 78,710 | 1.27×10⁻⁵ | 2.54×10⁻⁵ |
| 60° | 55,660 | 1.80×10⁻⁵ | 3.59×10⁻⁵ |
| 75° | 28,800 | 3.47×10⁻⁵ | 6.94×10⁻⁵ |

Using `vert_exag = 1` on a degree grid produces a saturated, almost binary
hillshade because the gradient is metres per degree, not metres per metre.

For maps spanning more than about 5–10° of latitude, a single `dx_m` at the
central latitude is an approximation. Reproject to a metric CRS, or compute
`dx_m` per row and combine the gradient with the per-row spacing.

### 4.3 Resolution

Coarser DEMs have gentler gradients because the same relief is spread over
larger cells. To hold apparent relief, the visual z-factor generally grows with
pixel size. Starting values at 45° altitude:

| DEM pixel size | Starting visual VE | Notes |
|---|---|---|
| ≤ 10 m | 1.0–1.5 | fine detail; avoid amplifying noise |
| 30 m | 1.5–2.5 | common medium-resolution DEM |
| 90 m | 2.0–3.0 | smoother slopes; increase z |
| 250 m | 2.5–4.0 | regional/continental |
| 500 m–1 km | 3.0–5.0 | global; treat as schematic |
| > 1 km | 3.0–5.0, verify | do not claim landform detail the grid cannot support |

When resampling from resolution `r1` to `r2`, a first approximation is
`z2 ≈ z1 · r2 / r1`, followed by a visual check. These are starting points, not
standards: terrain roughness and final print scale decide.

### 4.4 Vertical units and datum

- If elevation is in feet and x/y in metres, use `vert_exag = 0.3048 · VE`
  (and convert the colorbar to metres).
- Do not mix ellipsoidal and geoid heights in one figure. State the vertical
  datum in the sidecar when it is known.
- Bathymetry stored positive-down must be negated before blending with land
  elevation, and the zero contour must be drawn explicitly.

## 5. Multi-directional hillshade

A single NW light makes northwest–southeast features vivid and
northeast–southwest features nearly invisible. Multi-directional hillshade
(Mark 1992) averages several single-direction layers:

```text
H_multi = Σ w_i · H(A_i, h) / Σ w_i
```

A practical default uses four azimuths at 45° altitude:

```python
from matplotlib.colors import LightSource

def hillshade_multi(elev, dx_m, dy_m, vert_exag=2.0, altitude=45.0,
                    azimuths=(225, 270, 315, 360),
                    weights=(0.2, 0.2, 0.3, 0.3)):
    total = np.zeros(elev.shape, dtype=float)
    for az, w in zip(azimuths, weights):
        total += w * LightSource(azdeg=az, altdeg=altitude).hillshade(
            elev, vert_exag=vert_exag, dx=dx_m, dy=dy_m)
    return total / float(sum(weights))
```

- **Use it** for analytical relief, low-relief surfaces, landform mapping and
  any overlay where a hidden linear feature would change the interpretation.
- **Do not use it** when the figure claims a physically consistent single sun,
  or when comparing lighting with a 3D render that uses one light.
- Multi-directional light is a cartographic device, not a physical sky model.
  Say so in the caption if the distinction matters.
- It tends to reduce contrast; compensate with a modest `fraction` (1.05–1.15)
  rather than a large z-factor, and check for clipping.

An eight-azimuth version (every 45°) with equal weights is a reasonable
alternative for isotropic analysis; it is smoother and even flatter.

## 6. Contrast, blending and display

- `fraction` moves values toward 0 or 1 around mid-grey and clips outside
  [0, 1]. It is not vertical exaggeration and must not be used to fake relief.
- `hillshade()` returns 0–1. For a monochrome analytical layer, display with a
  grey colormap and `vmin=0, vmax=1`; do not autoscale to the data range.
- `LightSource.shade_rgb(rgb, elevation, blend_mode=...)` accepts `"hsv"`,
  `"overlay"`, `"soft"` or a callable. The default is `"hsv"`; set it
  explicitly so the choice is visible in code.
- For tinted relief, the multiply blend with alpha 0.3–0.6 is the safest
  default. Formulas and alpha tables are in `blending.md`.
- Do not gamma-correct, blur or unsharp-mask a hillshade unless the operation is
  recorded; it changes the apparent slope.

## 7. Failure modes

| Symptom | Likely cause | Fix |
|---|---|---|
| Uniform mid-grey | z too low, altitude too high, or a flat DEM | raise z, lower altitude, verify the elevation range |
| Large pure-black or pure-white areas | z too high, or z = 1 on a degree grid | correct units and latitude scaling; reduce z |
| East–west versus north–south bias | anisotropic degree pixels or wrong dx/dy | use per-axis metric spacing; reproject |
| Ridges parallel to the light disappear | single azimuth | multi-directional hillshade, or rotate the light and compare |
| Holes or dark patches at the coast | nodata not masked; smoothing across voids | mask before gradients; fill only with a flag |
| Light appears to come from the southwest | array is south-up; `LightSource` assumes north-up | flip the array before computing |
| Speckled, noisy relief | fine DEM with high z | Gaussian smooth σ = 0.5–1.5 px or aggregate; then recompute |
| Washed-out, glassy relief | `fraction` too high or overlay blend | lower fraction; use multiply/soft light |
| Panels disagree | different azimuth, altitude or z | unify parameters and record them once |
| A colorbar labelled “elevation” shows hillshade | wrong layer bar | colour-bar the tint; hillshade has no units |
| Drop shadows or dark halos around ridges | fake cast shadows added | remove; hillshade has only local self-shadowing |

## 8. QA checks

1. Confirm the raster is north-up (`src.transform.e < 0` in rasterio); flip a
   south-up array with `np.flipud` before hillshading. Record `azimuth`,
   `altitude`, `vert_exag`, `dx`, `dy`, array orientation and source in the
   sidecar.
2. Check `hs.min()`, `hs.max()` and the fraction of cells exactly at 0 or 1. A
   large saturated fraction can be real cliffs or an over-exaggerated z; inspect
   before accepting.
3. Check for NaNs and for hillshade values over nodata cells; they must be
   masked, not filled.
4. On a synthetic plane with a known dip, the maximum brightness must occur at
   the aspect equal to the sun azimuth. This catches sign and orientation
   errors.
5. Look at the PNG at final print size: ridges and valleys must read without
   ambiguity, and no banding or terracing should appear.
6. Compare with a multi-directional version. If features vanish under a single
   light, use multi-directional or state the limitation.
7. Confirm no fake cast shadows, drop shadows or haze overlays were added.
8. Confirm the caption's lighting statement matches the code and sidecar.
