# Palette Catalog and Colour Semantics

This reference is the id-level companion to `palettes/catalog.yaml`. The YAML
owns every hex value; this file owns the selection logic. Never paste a new hex
list into a skill, preset or caption — resolve an id instead, so provenance and
the analyser stay authoritative.

## 1. Resolving palettes

```python
from gsvi.palettes import get_palette, list_palettes, to_cmap, register_colormaps

pal = get_palette("gsvi-monsoon")     # Palette: id, kind, colors, tags, background, source
seq = list_palettes(kind="sequential")  # all sequential ids
cmap = to_cmap("gsvi-anomaly")         # Matplotlib colormap by id
register_colormaps()                   # every catalog id as gsvi_<id>
```

`to_cmap` rules that matter for design:

- qualitative id → `ListedColormap`, never interpolated;
- cyclic id → first colour appended when the ends differ, so the seam closes;
- provider id → maintained package colormap copied; a missing optional package
  becomes `load_error` and analysis returns `INSUFFICIENT_EVIDENCE`;
- any other kind → continuous `LinearSegmentedColormap` built from the catalog
  stops.

`n` below is the number of catalog stops. Provider palettes are sampled at 33
stops for analysis but the maintained map is continuous.

If no catalog id fits the variable, add a palette through `CONTRIBUTING.md` §5:
catalog entry, `palette-analyze`, preview regeneration, then reference the new
id. A palette that exists only in a figure script is invisible to QA and is
prohibited.

## 2. What the six kinds mean

| Kind | Encodes | Perceptual contract | Valid use | Invalid use |
|---|---|---|---|---|
| Sequential | Ordered magnitude, density, concentration | Monotonic lightness; low = pale or dark consistently; interpolation between stops is meaningful | Precipitation amount, discharge, concentration, probability | Signed anomalies, nominal classes |
| Diverging | Signed deviation from a meaningful centre | Two monotonic arms around a lighter/neutral midpoint; ends are balanced | Temperature/precipitation anomaly, residual, change vs baseline | Skewed data with no real centre; absolute quantities |
| Qualitative | Nominal categories | Hues are unordered; no intermediate meaning | Land cover, groups, station categories | Continuous values, ordered classes |
| Cyclic | Angle, phase, direction | Seam between last and first colour is invisible; no implied start | Wind direction, aspect, diurnal/seasonal phase | Linear magnitude, rank |
| Terrain | Elevation and bathymetry | Hypsometric sequence is not monotonic by design; land and water read separately | DEM, bathymetry, physiographic tints | Thematic values that compete with relief |
| Density | Point/field density, probability | Low values recede, high values advance; background-specific | Kernel density, occurrence probability, uncertainty magnitude | Sparse nominal data |

`gsvi-hypsometric` is deliberately exempt from sequential lightness rules: green
lowlands → brown highlands → snow is a conventional terrain grammar, not an
ordered ramp. Do not apply the sequential monotonicity gate to it.

## 3. Catalogue by kind

Evidence column = analyser verdict on 2026-12-07 with the current catalogue.
Re-run `palette-analyze --json` before relying on it; the catalogue can
change.

### 3.1 Sequential (18)

| id | n | background | Choose for | Evidence / guardrail | Licence |
|---|---|---|---|---|---|
| `gsvi-monsoon` | 6 | light | Precipitation, wetness, accumulation | PASS; zero = dry, keep zero-based | CC0-1.0 |
| `gsvi-glacier` | 7 | light | Ice, water, discharge, depth | PASS; cold semantics | CC0-1.0 |
| `gsvi-arid` | 6 | light | Aridity, dust, sediment, drought | PASS; sand-to-umber | CC0-1.0 |
| `gsvi-sunrise` | 6 | light | Warm high-contrast emphasis | PASS; vivid at small sizes | CC0-1.0 |
| `gsvi-amber` | 6 | light | Precipitation, irradiance, energy | PASS; saturated warm ramp | CC0-1.0 |
| `gsvi-terracotta` | 6 | light | Soil, sediment, land surface | PASS; lower-chroma warm | CC0-1.0 |
| `gsvi-ember` | 6 | light | Heat, fire risk, anomaly magnitude | PASS; dark top holds contrast | CC0-1.0 |
| `journal-nature` | 6 | light | High-attention warm emphasis | PASS; base #E64B35, tints re-derived in L\* | Rights unknown — verify |
| `journal-science` | 6 | light | Deep-purple single-series magnitude | PASS; base #332288 | Rights unknown — verify |
| `journal-lancet` | 6 | light | Clinical and survey magnitude | PASS; base #00468B | Rights unknown — verify |
| `journal-nejm` | 6 | light | One-signed medical emphasis | PASS; not for signed anomalies | Rights unknown — verify |
| `journal-cell` | 6 | light | General clean blue ramp | PASS; base #1F77B4 | Rights unknown — verify |
| `journal-wong` | 6 | light | Amber magnitude with direct labels | **CONDITIONAL_PASS — compressed lightness, CVD/grayscale warns** | Rights unknown — verify |
| `journal-medical` | 6 | light | Low-interference neutral ramp | **CONDITIONAL_PASS — CVD steps**; add contours or labels | Rights unknown — verify |
| `viridis` | 33 | light | General default, strong greyscale | PASS; perceptually uniform | Matplotlib BSD-compatible |
| `cividis` | 33 | light | Print, deuteranopia-oriented | PASS; dark low end suits light basemaps | Matplotlib BSD-compatible |
| `batlow` | 33 | light | Journal default, general magnitude | PASS; cite Crameri et al. (2020) | CC-BY-4.0 |
| `thermal` | 33 | light | Temperature, heat content, ocean fields | PASS; valid for absolute temperature | MIT (cmocean) |

### 3.2 Diverging (7)

| id | n | background | Choose for | Evidence / guardrail | Licence |
|---|---|---|---|---|---|
| `gsvi-anomaly` | 9 | light | Signed anomaly, teal–cream–coral | PASS; warm neutral midpoint, centre at zero | CC0-1.0 |
| `gsvi-temperature` | 11 | light | Temperature anomaly, cool–warm | PASS; 11 stops give an exact midpoint | CC0-1.0 |
| `vik` | 33 | light | Strong anomaly default, CVD-safe | PASS; blue–neutral–red | CC-BY-4.0 |
| `RdBu` | 11 | light | Conventional signed maps | PASS; use symmetric norm at zero | Apache-2.0 (ColorBrewer) |
| `BrBG` | 11 | light | Wet–dry contrast, land–water | PASS; centre at the stated reference | Apache-2.0 (ColorBrewer) |
| `journal-immunology` | 6 | light | Balanced green/purple two-sided comparison | **CONDITIONAL_PASS — arm asymmetry**; label both poles | Rights unknown — verify |
| `journal-diverging` | 6 | light | Brighter journal-look red/white/blue | **CONDITIONAL_PASS — arm asymmetry**; RdBu is stricter | Rights unknown — verify |

### 3.3 Qualitative (14)

| id | n | background | Choose for | Evidence / guardrail | Licence |
|---|---|---|---|---|---|
| `gsvi-earth` | 8 | light | Land-cover-style maps, earthy groups | **FAIL — grayscale pair with identical L\***; add labels/texture or choose a subset | CC0-1.0 |
| `gsvi-pastel` | 8 | light | Teaching, outreach, playful explainers | **FAIL — grayscale pair**; never for journal figures | CC0-1.0 |
| `okabe-ito` | 8 | light | Scientific categorical default | **CONDITIONAL_PASS — grayscale ΔL 0.8**; label categories | Free, attribution requested |
| `tab10` | 10 | light | Quick screen categories | **CONDITIONAL_PASS — grayscale ΔL 1.1**; design limit still 8 | Matplotlib BSD-compatible |
| `Set2` | 8 | light | Soft grouped categories | **FAIL — grayscale identical pair + CVD warn** | Apache-2.0 (ColorBrewer) |
| `journal-soft` | 10 | light | Soft journal-style fills | **FAIL — grayscale**; use subset indices 0,1,3,8; light members are fills | Rights unknown — verify |
| `journal-muted` | 10 | light | Muted fills and grouped bars | **FAIL — CVD + grayscale**; subset 3,4,5,6,7 | Rights unknown — verify |
| `journal-earth` | 12 | light | Earthy multi-group comparisons | **FAIL — grayscale + CVD/too-many warns**; subset 0,2,3,6,8 | Rights unknown — verify |
| `journal-pastel` | 12 | light | Pastel plus dark anchor | **CONDITIONAL_PASS — CVD/grayscale/too-many warns**; subset 0,1,2,3,5,11; dark grey is ink, not a fill | Rights unknown — verify |
| `journal-biomed-pastel` | 6 | light | Biomedical grouped bars | **FAIL — grayscale identical pair**; subset 1,0,3,2 | Rights unknown — verify |
| `gradient-2026-dusk` | 5 | light | Categorical pastels, decorative fills | PASS; blue-rose set | Rights unknown — verify |
| `gradient-2026-spring` | 5 | light | Categorical pastels, decorative fills | **CONDITIONAL_PASS — close teal pair/CVD**; subset 0,2,3,4 | Rights unknown — verify |
| `gradient-2026-magenta` | 5 | light | Categorical pastels, decorative fills | **CONDITIONAL_PASS — greyscale pinks**; subset 0,2,3,4 | Rights unknown — verify |
| `gradient-2026-pastel` | 5 | light | Categorical pastels, decorative fills | **CONDITIONAL_PASS — CVD/grayscale blues**; subset 0,1,2,3 | Rights unknown — verify |

The `journal-*` and `gradient-2026-*` sets are transcriptions of user-supplied
references, not original published figures. Their rights status is unresolved:
do not redistribute them outside this repository until the licence is verified.
The recommended subsets are 0-based indices into the catalog order. The four
`gradient-2026-*` sets are categorical aesthetics, not perceptually uniform
ramps: interpolate them only for decorative fills (`to_cmap(..., listed=False)`),
never for quantitative encoding.

### 3.4 Cyclic (3)

| id | n | background | Choose for | Evidence / guardrail | Licence |
|---|---|---|---|---|---|
| `gsvi-windrose` | 8 | light | Wind direction, aspect, eight sectors | PASS; closes back to the first hue | CC0-1.0 |
| `twilight` | 33 | light | Phase, angle, diurnal cycle | **CONDITIONAL_PASS — cyclic lightness range warn**; large L* swing can imply order | Matplotlib BSD-compatible |
| `phase` | 33 | light | Oceanographic phase | PASS; seamless cyclic map | MIT (cmocean) |

### 3.5 Terrain (4)

| id | n | background | Choose for | Evidence / guardrail | Licence |
|---|---|---|---|---|---|
| `gsvi-hypsometric` | 11 | light | Land elevation, hypsometric tints | PASS; sequential rule exempt; snow cap is white | CC0-1.0 |
| `gsvi-bathymetry` | 7 | light | Water depth | PASS; reverse when depth is encoded positive-down | CC0-1.0 |
| `terrain` | 33 | light | Coastal DEM including sea level | PASS; not perceptually uniform | Matplotlib BSD-compatible |
| `gist_earth` | 33 | light | Classic atlas land/sea | PASS; deep ocean is dark and low-contrast | Matplotlib BSD-compatible |

### 3.6 Density (5)

| id | n | background | Choose for | Evidence / guardrail | Licence |
|---|---|---|---|---|---|
| `gsvi-density` | 7 | **dark** | Glow density on dark | PASS; dark background only | CC0-1.0 |
| `gsvi-density-ink` | 6 | light | Density/probability in print | PASS; reversed for light backgrounds | CC0-1.0 |
| `inferno` | 33 | **dark** | Density on dark, perceptually uniform | PASS; pale-yellow high end | Matplotlib BSD-compatible |
| `magma` | 33 | **dark** | Density on dark, cooler low end | PASS; same family as inferno | Matplotlib BSD-compatible |
| `dense` | 33 | light | Positive-definite ocean/field density | PASS; cmocean dense | MIT (cmocean) |

## 4. Preset defaults

Resolved from the YAML presets; `extends` is already applied. Use these as the
first choice, not as a prohibition on another catalog id with a written reason.

| Preset | categorical | sequential | diverging | cyclic | terrain | density |
|---|---|---|---|---|---|---|
| `nature` | okabe-ito | batlow | vik | twilight | gsvi-hypsometric | inferno |
| `science` | okabe-ito | batlow | vik | twilight | gsvi-hypsometric | inferno |
| `agu` | okabe-ito | batlow | vik | twilight | gsvi-hypsometric | inferno |
| `minimal` | okabe-ito | batlow | vik | twilight | gsvi-hypsometric | inferno |
| `chinese-academic` | okabe-ito | batlow | vik | twilight | gsvi-hypsometric | inferno |
| `3d` | okabe-ito | batlow | vik | twilight | gsvi-hypsometric | inferno |
| `cartography` | gsvi-earth | gsvi-monsoon | gsvi-temperature | gsvi-windrose | gsvi-hypsometric | inferno |
| `terrain` | gsvi-earth | gsvi-bathymetry | gsvi-temperature | gsvi-windrose | gsvi-hypsometric | inferno |
| `gradient` | gsvi-earth | thermal | gsvi-temperature | gsvi-windrose | gsvi-hypsometric | gsvi-density-ink |
| `editorial` | gsvi-earth | gsvi-glacier | gsvi-anomaly | twilight | terrain | gsvi-density-ink |
| journal-reference | journal-soft (subset 0,1,3,8) | batlow | vik | twilight | gsvi-hypsometric | inferno |
| `comic` | gsvi-pastel | gsvi-arid | gsvi-anomaly | gsvi-windrose | terrain | magma |

When a figure set must stay consistent across branches, pin the palette ids
explicitly instead of inheriting different preset defaults. One preset needs a
background check: `comic` resolves density to `magma` on a cream facecolor; for a
light teaching figure, prefer `gsvi-density-ink` and record the override. The
journal-reference preset declares `categorical_subset: [0, 1, 3, 8]`; when
consuming it in code, index `get_palette("journal-soft").colors` with that
subset instead of assuming the preset trims the list for you.

Two defaults inherit known warnings: `okabe-ito` (greyscale ΔL 0.8) is the
categorical default for most presets, and `gsvi-earth` (greyscale fail) is the
cartography/terrain default. Labels or texture are part of using those presets,
not optional polish. Most presets also bind density to `inferno`, which the
catalogue marks dark-background; on their white facecolor the bright high end
loses contrast. For a light density map override to `gsvi-density-ink` or
`dense` and record the reason.

## 5. Zero-centred anomaly rules

1. The midpoint is **zero or a stated reference** (climatology normal, policy
   threshold, pre-industrial baseline), never the sample mean by default.
2. Limits are symmetric: `L = max(|min|, |max|)`, then `Normalize(-L, +L)`.
   Both arms share the same physical scale; a compressed arm understates one
   sign of change.
3. State the reference period in the axis label, colorbar label or caption.
   Anomalies computed against different baselines must not share a colourbar.
4. Use a diverging palette only when both signs exist and the centre is
   meaningful. Absolute temperature, precipitation amount and concentration are
   sequential quantities.
5. If the distribution is strongly skewed with no defensible centre, use a
   sequential palette and say that the map shows magnitude, not anomaly.
6. When extremes exceed the chosen range, use `extend="both"` on the colorbar;
   do not clip silently.
7. Check arm monotonicity and midpoint neutrality. The analyser warns when
   `arm_monotonic_fraction < 0.8`, when the midpoint is not lighter than both
   ends, or when midpoint chroma exceeds 25.
8. For a non-zero reference, preserve the asymmetry explicitly:

```python
import numpy as np
from matplotlib.colors import Normalize, TwoSlopeNorm

field = np.asarray(field)  # signed 2D field
lim = float(np.nanmax(np.abs(field)))
norm = Normalize(vmin=-lim, vmax=lim)  # symmetric around zero

# Stated non-zero reference (for example a 1.5 °C policy threshold),
# used only when the data straddle that reference:
norm = TwoSlopeNorm(vmin=float(np.nanmin(field)), vcenter=1.5,
                    vmax=float(np.nanmax(field)))
```

Never recentre a diverging map because the data are asymmetric. Fix the
reference, report saturation, or split the variable into two figures.

## 6. Maximum qualitative categories

The design limit is **eight categories**. The analyser only warns above ten, so
a `PASS` does not prove the category count is acceptable. Pairwise ΔE falls and
greyscale separation collapses as hues accumulate.

| Palette | Stops | Practical categorical limit |
|---|---|---|
| `okabe-ito` | 8 | 8 (CVD-safe; add labels for greyscale) |
| `gsvi-earth` | 8 | 6–8 with labels; grayscale pair failure without them |
| `Set2` | 8 | ≤ 6; grayscale and CVD weaknesses |
| `tab10` | 10 | ≤ 8 by design rule; screen-first |
| `journal-soft` | 10 | 4–6 subset (catalog recommends 0,1,3,8) |
| `journal-muted` | 10 | 5 subset (3,4,5,6,7) |
| `journal-earth` | 12 | 5 subset (0,2,3,6,8) |
| `journal-pastel` | 12 | 6 subset (0,1,2,3,5,11) |
| `journal-biomed-pastel` | 6 | 4 subset (1,0,3,2) |
| `gradient-2026-dusk` | 5 | 5 |
| `gradient-2026-spring` | 5 | 4 subset (0,2,3,4) |
| `gradient-2026-magenta` | 5 | 4 subset (0,2,3,4) |
| `gradient-2026-pastel` | 5 | 4 subset (0,1,2,3) |

Beyond eight, in order of preference: merge rare classes into a neutral
"Other" category; facet into small multiples; place direct labels on the marks;
add shape, line style, hatching or texture as a second channel. Do not invent
more hues by interpolating a qualitative palette.

## 7. Background choice

- `palettes/catalog.yaml` declares `background: light|dark`. Respect it.
  `gsvi-density`, `inferno` and `magma` are dark-background maps; on white paper
  their bright high end disappears. Use `gsvi-density-ink` or `dense` for light
  output.
- Light figures are the default for journals, reports and print. Dark
  backgrounds are for screens, slides, covers and glow-density displays; they
  waste ink and often fail greyscale reproduction.
- Check contrast against the actual facecolor, not against white by assumption:
  body text ≥ 4.5:1, large text and thin lines ≥ 3:1.
  `gsvi.colorspace.best_text_color()` returns white or near-black for a given
  fill.
- Test each palette on white, black and in greyscale before publication. A
  palette that reads on white may fail on cream (`comic`) or on a dark plate.
- The map line's basemap colors are owned by `scientific-cartography`; the
  palette must not fight the land/water/boundary hierarchy.

## 8. CVD and greyscale checks

The analyser simulates deuteranopia and protanopia with the Machado et al.
(2009) model and reports CIE76 ΔE, not a decorative score. It does **not**
simulate tritanopia; absence of a tritanopia warning is not evidence of
tritanopia safety.

Quick rules; exact thresholds and remediation are in
`references/accessibility.md`:

- Qualitative: pairwise ΔE76 ≥ 10 target, < 5 fail; CVD pairwise ≥ 6 target,
  < 3 fail; greyscale ΔL ≥ 3 target.
- Sequential: ≥ 85% monotonic lightness and ≥ 25 L* range target; CVD adjacent
  steps must not collapse.
- Diverging: ≥ 80% monotonic per arm; midpoint lighter than both ends.
- `okabe-ito` is the classic example of a palette that passes CVD and still
  warns on greyscale — a `CONDITIONAL_PASS`, not a silent pass. Add direct
  labels or texture.
- Red–green-only coding is prohibited regardless of the analyser result.

Run:

```bash
.venv/bin/python -m gsvi palette-analyze --id okabe-ito --json
.venv/bin/python -m gsvi palette-analyze --json
```

## 9. Cross-figure palette consistency

- **One variable, one encoding.** Across panels, figures and supplements, keep
  the same palette id, the same norm (limits, centre) and the same class breaks.
  Changing a limit between panels is a data transformation, not a style choice.
- **One role, one palette family.** The categorical set stays qualitative; the
  sequential ramp stays sequential. Do not reuse a sequential palette for
  nominal classes or a categorical palette for magnitude.
- **Shared colorbars.** One colorbar per row/column when panels share units and
  range; separate colorbars when units, ranges or variables differ. A shared
  colorbar with different norms is a defect.
- **Map + chart composites.** Use the same categorical assignment for the same
  groups in the map and the statistical panel; use the same sequential/diverging
  scale for the same field. The preset `ink.highlight` is an annotation/accent
  ink, not a data category.
- **Palette switches are explicit.** Moving from `nature` to `cartography`
  changes several role defaults. If a figure set must remain consistent, pin
  ids in code or in the preset rather than relying on inheritance.
- **Sidecar evidence.** `save_figure` writes the resolved palette mapping into
  `.meta.json`; add norm/centre/class breaks and the reference period to
  `meta["subject"]` or `meta["data"]`. A reader must be able to reconstruct the
  colour encoding without the script.
- **Provenance.** CC0 originals can be redistributed; Crameri and cmocean ids
  carry their licences; ColorBrewer is Apache-2.0; Okabe–Ito requests
  attribution; `journal-*` rights are unresolved. Cite the source when a palette
  is a named contribution.

## 10. Related files and examples

- `references/accessibility.md` — thresholds, metrics, issue codes, remediation.
- `references/gradient-recipes.md` — using palettes inside gradient marks.
- `references/geoscience-conventions.md` — field-specific palette choices.
- `examples/statistical/` — accepted chart palettes and gradient use.
- `examples/cartography/` — thematic map palettes and shared legends.
- `examples/bad-practices/` — rejected colour choices with the failure reason.
