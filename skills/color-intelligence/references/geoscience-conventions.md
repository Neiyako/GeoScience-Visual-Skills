# Geoscience Colour Conventions

This reference translates colour semantics into field-specific rules for
precipitation, temperature, wind, terrain, land cover and uncertainty. It owns
the colour decision only; projections, boundaries, scale bars and insets belong
to `scientific-cartography`, and relief geometry belongs to `terrain-relief`.
All code uses synthetic fixtures from `gsvi.data`; no download or network call
is involved. The synthetic island is fictional and any map must say so.

## 1. Quick reference

| Field | Semantics | Palette ids | Norm / classes | Never |
|---|---|---|---|---|
| Precipitation amount | Non-negative magnitude | `gsvi-monsoon`, `gsvi-glacier`, `batlow` | Zero-based linear, quantile or stated log classes; `extend` for extremes | Diverging; rainbow; zero as a category |
| Precipitation anomaly | Signed deviation | `gsvi-anomaly`, `vik`, `BrBG` | Symmetric around zero vs a stated baseline | Mean-centring; sequential-only for a signed field |
| Absolute temperature | Magnitude | `thermal`, `batlow` | Linear or classed, unit-bearing | Diverging (no meaningful zero) |
| Temperature anomaly | Signed deviation | `gsvi-temperature`, `vik`, `RdBu` | Symmetric around zero vs a stated baseline | Recentring on the sample mean; one-sided saturation |
| Wind direction / phase | Cyclic angle | `gsvi-windrose`, `twilight`, `phase` | 0–360°, closed seam; sector classes if binned | Categorical hues without closure; magnitude use |
| Wind speed | Non-negative magnitude | `batlow`, `gsvi-glacier` | Zero-based; shared scale if compared | Using direction colours for speed |
| Terrain / bathymetry | Elevation, depth | `gsvi-hypsometric`, `gsvi-bathymetry` | Hypsometric classes or continuous depth; state vertical exaggeration | Rainbow/jet; thematic colours fighting relief |
| Land cover | Nominal classes | `gsvi-earth`, `journal-earth` subset, `okabe-ito` | Listed classes, fixed order, `BoundaryNorm` | Interpolation; more than 8 classes by hue |
| Uncertainty / probability | Magnitude | `gsvi-density-ink` (light), `inferno` (dark), `dense` | 0–1 probability or uncertainty magnitude | Rainbow; a second categorical set |

## 2. Precipitation

Precipitation is non-negative and usually right-skewed. Zero is a real value
(dry), not "missing"; missing must be a separate neutral grey or hatch.

- Amount: sequential. Use `gsvi-monsoon` for wetness/accumulation and
  `gsvi-glacier` for ice/water/discharge. Start the scale at zero.
- Class breaks: linear when the distribution is even; quantile classes when a
  few wet grid cells would otherwise flatten the map. If a log scale is used,
  say so in the colorbar label.
- Extremes: use `extend="both"` on the colorbar or a classed map with an
  explicit "≥" top class; never clip silently.
- Anomaly: switch to a diverging id (`gsvi-anomaly`, `vik`, `BrBG`) centred on
  zero relative to a stated baseline period. Do not reuse the amount ramp for
  an anomaly.
- Maps: the basemap stays behind the data; do not let a bright wet end compete
  with coastlines or labels.

```python
import matplotlib.pyplot as plt
from gsvi import data
from gsvi.palettes import to_cmap
from gsvi.presets import matplotlib_rc
from gsvi.style import add_colorbar

lon, lat, precip, meta = data.synth_precip_field()
with plt.rc_context(matplotlib_rc("cartography")):
    fig, ax = plt.subplots()
    mesh = ax.pcolormesh(
        lon, lat, precip, cmap=to_cmap("gsvi-monsoon"), shading="auto"
    )
    add_colorbar(fig, mesh, ax, preset="cartography",
                 label="Annual precipitation (mm yr⁻¹)")
```

The fixture is synthetic. A real map must state the dataset, period and the
fictional/synthetic status in the caption.

## 3. Temperature and temperature anomaly

Separate absolute temperature from anomaly; they are different colour problems.

- Absolute temperature: sequential (`thermal`, `batlow`). There is no
  meaningful zero, so a diverging map is wrong even when the range looks
  symmetric. Label the unit and, if classed, the class boundaries.
- Anomaly: diverging (`gsvi-temperature`, `vik`, `RdBu`). Centre on 0 °C or a
  stated reference. Use symmetric limits:
  `L = max(|min|, |max|)`, `Normalize(-L, +L)`.
- State the baseline period in the colorbar label or caption. Two anomaly maps
  with different baselines must not share a colorbar.
- Do not recentre a skewed anomaly distribution on its mean. Fix the reference,
  show saturation with `extend`, or split the field into two panels.
- Significance or trend should be a separate overlay (hatching, stippling,
  contour), not a second colour ramp on the same field.

```python
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.colors import Normalize
from gsvi import data
from gsvi.palettes import to_cmap
from gsvi.presets import matplotlib_rc
from gsvi.style import add_colorbar

lon, lat, anomaly, meta = data.synth_temperature_anomaly()
lim = float(np.nanmax(np.abs(anomaly)))
with plt.rc_context(matplotlib_rc("cartography")):
    fig, ax = plt.subplots()
    mesh = ax.pcolormesh(
        lon, lat, anomaly, cmap=to_cmap("gsvi-temperature"),
        norm=Normalize(vmin=-lim, vmax=lim), shading="auto",
    )
    add_colorbar(fig, mesh, ax, preset="cartography",
                 label="Temperature anomaly (°C)")
```

The symmetric norm is the load-bearing part: it forces zero to the neutral
centre and gives both signs the same physical scale.

## 4. Wind and phase

Wind has two variables with different semantics: direction (cyclic) and speed
(magnitude).

- Direction: `gsvi-windrose` (eight sectors) or `twilight`/`phase` (continuous
  angle). Use `vmin=0, vmax=360` and a cyclic map whose seam closes. A visible
  seam at north is a defect.
- Speed: sequential (`batlow`, `gsvi-glacier`), zero-based. If several panels
  are compared, share the speed scale.
- Vector glyphs: colour arrows by speed, not direction; encode direction by the
  arrow orientation. Do not give each compass sector a categorical hue unless
  the palette is cyclic and the legend shows the wrap.
- Phase fields (diurnal, seasonal, tidal): cyclic only. Never use a cyclic map
  for linear magnitude; the colour would wrap and imply that the maximum equals
  the minimum.
- Wind roses: sector colours from `gsvi-windrose`; order sectors clockwise from
  north and keep the same order across panels.

```python
lon, lat, u, v, meta = data.wind_field()
# Meteorological direction: the direction the wind comes FROM, clockwise from north.
direction = (np.degrees(np.arctan2(-u, -v)) + 360.0) % 360.0

with plt.rc_context(matplotlib_rc("cartography")):
    fig, ax = plt.subplots()
    mesh = ax.pcolormesh(
        lon, lat, direction, cmap=to_cmap("gsvi-windrose"),
        vmin=0, vmax=360, shading="auto",
    )
    ax.quiver(lon, lat, u, v, color="0.2", scale=120)
    add_colorbar(fig, mesh, ax, preset="cartography",
                 label="Wind direction (degrees from north)")
```

Check the sign convention of the source vectors. `arctan2(u, v)` gives the
bearing the wind blows toward (clockwise from north); `arctan2(-u, -v)` gives
the meteorological direction it comes from. State which one the caption uses.

## 5. Terrain and bathymetry

- Land elevation: `gsvi-hypsometric` (green lowlands → brown highlands → snow).
  Water depth: `gsvi-bathymetry` (shallow → deep). Keep land and water ramps
  distinct; do not run one ramp through sea level unless using `terrain` or
  `gist_earth`, which include a sea-level blue.
- Terrain palettes are exempt from the sequential monotonicity rule. Do not
  "fix" hypsometric tints into a monotonic ramp; the convention is a set of
  elevation bands, not a data ramp.
- Hillshade is a separate grey layer at alpha 0.3–0.6. State the vertical
  exaggeration and light direction; do not fake cast shadows.
- Do not use rainbow/jet for elevation. Do not put a saturated thematic overlay
  on top of relief without subduing the relief first.
- Contours and labels carry the quantitative reading; the tint carries the
  gestalt. Both should agree at the same class boundaries.

```python
from matplotlib.colors import LightSource

elevation, extent, meta = data.synth_dem()
with plt.rc_context(matplotlib_rc("terrain")):
    fig, ax = plt.subplots()
    im = ax.imshow(elevation, extent=extent, origin="lower",
                   cmap=to_cmap("gsvi-hypsometric"))
    ls = LightSource(azdeg=315, altdeg=45)
    ax.imshow(ls.hillshade(elevation), extent=extent, origin="lower",
              cmap="gray", alpha=0.45)
    add_colorbar(fig, im, ax, preset="terrain", label="Elevation (m)")
```

The DEM is synthetic. A real terrain map must state the source, resolution,
vertical exaggeration and that the hillshade is derived.

## 6. Land cover

- Land cover is nominal. Use a qualitative id (`gsvi-earth`; `journal-earth`
  subset; `okabe-ito` for non-land-cover groups) as a `ListedColormap`.
- Never interpolate classes. `to_cmap("gsvi-earth")` already returns a
  `ListedColormap`; keep it that way.
- Keep the class order and colour assignment fixed across maps and time steps.
  A class that changes colour between panels is a different class to the reader.
- Conventional semantics (water blue, forest green, urban grey) help readers,
  but verify the source classification before borrowing a convention. Do not
  assume every green class is forest.
- Red–green-only coding is prohibited. `gsvi-earth` and the `journal-*` sets
  have measured grayscale failures; add direct labels, hatching or boundary
  lines, and reduce to ≤ 8 classes (the journal sets are best at 4–6).
- Missing/unknown is a neutral grey or hatch, not a colour from the class set.

```python
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.colors import BoundaryNorm
from matplotlib.patches import Patch

rng = np.random.default_rng(23)
classes = rng.integers(0, 5, size=(60, 80))  # synthetic classes, not real land cover
names = ["Class A", "Class B", "Class C", "Class D", "Class E"]
cmap = to_cmap("gsvi-earth")
norm = BoundaryNorm(np.arange(-0.5, 5.5, 1.0), 5)

with plt.rc_context(matplotlib_rc("cartography")):
    fig, ax = plt.subplots()
    ax.pcolormesh(classes, cmap=cmap, norm=norm, shading="auto")
    handles = [Patch(facecolor=cmap.colors[i], label=names[i]) for i in range(5)]
    ax.legend(handles=handles, loc="lower right", frameon=False)
```

Real land-cover maps must cite the classification product, version, year and
class definitions. Do not present the synthetic grid as land cover.

## 7. Uncertainty and probability

- Uncertainty magnitude is sequential or density. On a light page use
  `gsvi-density-ink`; on a dark page use `inferno` or `magma`; for a
  positive-definite ocean field use `dense`.
- Probability of occurrence/exceedance: 0–1 scale, perceptually ordered. Add a
  colorbar with the probability wording and, where relevant, the threshold.
- Confidence bands: a flat fill at alpha 0.15–0.30 plus an outline, or hatching.
  Do not use a decorative gradient inside a band if it could be read as a
  density; use `gradient_fill_between` only when the gradient is explicitly
  decorative and the caption says so.
- Encode sample size or coverage separately (text, a second small panel, or
  hatching). A smooth uncertainty map over sparse observations is misleading.
- Never map uncertainty with a rainbow or a second qualitative set. If
  uncertainty is signed (bias), use a diverging scale centred at zero; if it is
  a magnitude (spread), use sequential.
- Keep the uncertainty layer subordinate: alpha, thin contours or a small
  inset, so it does not hide the primary field.

```python
rng = np.random.default_rng(29)
probability = np.clip(0.5 + 0.18 * rng.standard_normal((80, 100)), 0.0, 1.0)

with plt.rc_context(matplotlib_rc("cartography")):
    fig, ax = plt.subplots()
    mesh = ax.pcolormesh(
        probability, cmap=to_cmap("gsvi-density-ink"),
        vmin=0.0, vmax=1.0, shading="auto",
    )
    add_colorbar(fig, mesh, ax, preset="cartography",
                 label="Probability of exceedance")
```

The probability field is synthetic. A real product must state the ensemble,
period, threshold and verification.

## 8. Anti-patterns

| Anti-pattern | Geoscience example | Why it fails | Fix |
|---|---|---|---|
| `jet` / rainbow | Precipitation or temperature maps coloured blue→green→yellow→red | Non-monotonic lightness creates false boundaries; greyscale and CVD fail | `batlow`, `viridis`, `cividis`, `thermal`, `gsvi-monsoon`, `vik` |
| Diverging on skewed non-centred data | Anomaly map centred on the sample mean; wetness map with a diverging ramp | Implies a meaningful centre that does not exist; one arm is compressed | Sequential if no reference; otherwise fixed reference + symmetric norm |
| Gradient on nominal categories | Land-cover classes coloured through a continuous ramp | Invents order and intermediate classes | `ListedColormap` + `BoundaryNorm` + legend/labels |
| Red–green-only coding | Vegetation vs drought, warm vs cold classes | Deuteranopia/protanopia collapse the pair | Okabe–Ito or another CVD-checked set + shape/hatch/labels; run the analyser |
| Absolute temperature as diverging | Mean temperature map with a red–blue centre | There is no meaningful zero; the centre is arbitrary | Sequential `thermal`/`batlow` |
| Wind direction as categorical | Compass sectors coloured with an unordered set | The wrap is lost; north and south look unrelated | Cyclic `gsvi-windrose`/`twilight`; close the seam |
| Dark density on a light page | `gsvi-density`/`inferno` on a white journal figure | The bright high end disappears; print contrast collapses | `gsvi-density-ink`/`dense` on light |
| Relief competing with the theme | Saturated hillshade under a thematic overlay | Thematic values become unreadable | Subdue relief (alpha 0.3–0.6, grey), then overlay |
| More than eight classes by hue | Land-cover legend with 12 colours | Pairwise ΔE and greyscale separation fail | Group, facet, direct-label, or reduce classes |

## 9. Cross-field consistency

- The same field keeps the same palette id, norm and class breaks across all
  maps in a figure set; a change of baseline or units requires a new colorbar.
- Use one categorical assignment for all overlays (stations, regions, classes);
  do not recolour a category between panels.
- A composite map+chart figure uses the same ids for the same variables; see
  `references/palette-catalog.md` §9.
- Record the palette id, norm, centre, class breaks, baseline and units in the
  sidecar or caption. The reader must be able to reconstruct the encoding.

## 10. Related files and examples

- `references/palette-catalog.md` — ids, semantics, preset defaults.
- `references/accessibility.md` — thresholds, verdicts, remediation.
- `references/gradient-recipes.md` — gradient helpers and their classes.
- `examples/cartography/` — synthetic thematic maps, palettes and legends.
- `examples/terrain/` — hypsometric and bathymetric conventions.
- `examples/bad-practices/` — rejected maps (rainbow, mean-centred anomalies,
  gradient on classes).
