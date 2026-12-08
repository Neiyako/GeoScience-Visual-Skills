---
name: color-intelligence
description: "Selects, validates and documents scientific colour encodings for charts and maps: sequential, diverging, qualitative, cyclic, terrain and density palettes; zero-centred anomaly rules; gradient taxonomy; colour-vision-deficiency (CVD) and greyscale checks; cross-figure palette consistency. Use when choosing a palette or colormap, assigning colours to anomalies, land cover, wind direction, terrain or density, building a gradient bar/line/violin, adding a colorbar, auditing a figure for accessibility, or keeping colours consistent across panels. Trigger terms: palette, colormap, colour map, colorbar, gradient, anomaly colours, colour-blind safe, CVD, greyscale, land-cover colours, 配色、色标、渐变色、色盲友好、冷暖色、异常值、地形配色."
---

# Color Intelligence

Colour is an encoding, not decoration. This cross-cutting skill owns the
semantic choice, the catalog id, the normalization and the accessibility
evidence for every colour used by the statistical and geographic lines. It does
not own projections, map furniture, typography, layout or chart form; route
those to the dedicated skills.

**The preset's palette roles are mandatory.** `DesignTokens` maps
`categorical`, `sequential`, `diverging`, `cyclic`, `terrain` and `density` to
catalog ids; a renderer consumes those roles rather than defining its own
default hex list. `jet`, `rainbow`, `gist_rainbow`, `hsv` and `turbo` are
prohibited. A qualitative palette may not be interpolated into a continuous
gradient. A palette substitution outside the preset requires STANDARD with a
written `override_reason` or CUSTOM with user-supplied tokens; STRICT refuses
it. The auditor compares the artist and artifact colours against the token set,
not against a source-code declaration.

## When to use

Use this skill when the request involves any of the following:

- Choosing or auditing a palette for a distribution, relationship, time series,
  comparison, composition, anomaly, terrain field, density field or uncertainty.
- Signed values that need a meaningful midpoint: temperature anomaly,
  precipitation anomaly, model residual, change relative to a baseline.
- Nominal classes: land cover, soil type, station category, experimental group.
- Direction or phase: wind direction, aspect, diurnal or seasonal angle.
- Elevation, bathymetry, hillshade and other relief products.
- Gradients: bars, histograms, violins, lines, scatter, polygons, confidence
  bands, headers — deciding whether a gradient is data-driven, within-mark or
  decorative.
- Colorbars, legends, class breaks and the decision to share or split them.
- Colour accessibility: colour-vision deficiency, greyscale printing, text and
  line contrast, more than eight categories.
- Cross-figure consistency: the same variable must keep the same palette,
  normalization and class breaks across panels, figures and supplements.
- Chinese-language requests about 配色、色标、渐变色、色盲友好、冷暖色调、
  异常值配色、地形配色、土地利用配色.

Do not use this skill for: projection or CRS choices, boundaries, scale bars or
insets (`scientific-cartography`); hillshade geometry and vertical exaggeration
(`terrain-relief`); chart-type selection (`statistical-charts`); fonts and PDF
embedding (`typography`); panel layout (`scientific-layout`); non-colour
rendering defects (`rendering-qa`); brand or decorative identity work that
encodes no variable.

## Workflow

1. **Name the variable and its semantics.** Record unit, range, sign, zero or
   reference value, number of classes, missingness and uncertainty. The
   semantic type — magnitude, signed deviation, nominal class, phase, elevation,
   density — decides the palette kind before any aesthetic preference.
2. **Assign the colour role.** Use the decision table below. If a request asks
   for two roles at once (for example a map with a categorical overlay), assign
   one role per layer and keep them visually separable.
3. **Choose the preset role, then a catalog id.** Use the preset's palette role
   for the figure's branch. Use only ids present in `palettes/catalog.yaml`;
   never invent a palette or a hex value. A substitution from the preset's role
   is a documented STANDARD exception or a CUSTOM token set, not an agent
   preference.
4. **Fix the norm and the class breaks.** For signed fields set the midpoint to
   zero or to a stated reference and make the limits symmetric. For nominal
   classes use a listed colormap with explicit boundaries and a defined order.
   Define missing-data colour and colorbar `extend` behaviour explicitly.
5. **Choose the background.** Match light/dark palettes to the actual facecolor
   and verify text, ticks and thin lines against it. A dark density palette on a
   white page is a defect, not a style.
6. **Render inside a DesignSession.** Obtain the colormap through
   `session.tokens` / `gsvi.palettes` and draw within
   `DesignSession(preset, level="strict")`; it applies the token cycle and
   `image.cmap`, then audits the live artists. Use `gsvi.gradients` helpers only
   when the gradient is classified correctly (see
   `references/gradient-recipes.md`).
7. **Collect accessibility and design evidence.** Run the analyser for the
   palette id, inspect the rendered PNG in greyscale, and check CVD and
   contrast. Run `gsvi design audit` on the delivered artifacts to verify the
   actual colours and gradients. Record the verdict; do not report PASS without
   a run.
8. **Record and reconcile.** Store palette ids, normalization and class breaks
   in the sidecar or caption. Compare all panels in the figure set before
   calling the colour system consistent.

## Decision rules

### Role selection

| Variable semantics | Colour role | Default ids (journal line) | Default ids (map line) | Non-negotiable rule |
|---|---|---|---|---|
| Ordered magnitude, non-negative | Sequential | `batlow`, `viridis` | `gsvi-monsoon`, `gsvi-glacier` | Zero means absence, not a category; no rainbow |
| Signed deviation with a real centre | Diverging | `vik`, `gsvi-temperature` | `gsvi-temperature`, `gsvi-anomaly` | Centre on 0 or a stated reference, never the sample mean |
| Nominal categories (≤ 8) | Qualitative | `okabe-ito` | `gsvi-earth` | Listed colormap; never interpolate |
| Direction, phase, angle | Cyclic | `twilight` | `gsvi-windrose` | Seam must close; never use for magnitude |
| Elevation, bathymetry, relief | Terrain | `gsvi-hypsometric` | `gsvi-hypsometric` + `gsvi-bathymetry` | Exempt from monotonic lightness; state vertical exaggeration |
| Density, probability, point intensity | Density | `inferno` (dark) | `gsvi-density-ink` (light) | Match background; dark maps are not print defaults |
| Uncertainty magnitude | Sequential or density | `gsvi-density-ink` | `gsvi-density-ink` | Encode magnitude, not category; add texture or labels |

Absolute temperature and absolute precipitation are sequential quantities.
Only their anomalies are diverging. A diverging palette on a skewed
non-negative field invents a midpoint and is prohibited.

### Hard limits

- **Maximum eight qualitative categories.** The analyser only warns above ten;
  the design system's limit is stricter. Beyond eight, group or facet; if a
  9–10 class split is unavoidable, direct-label every mark instead of relying on
  hue.
- **Zero-centred diverging.** Set `vmin=-L`, `vmax=+L` with
  `L = max(|min|, |max|)`, or use a stated reference with `TwoSlopeNorm`. State
  the reference period in the label or caption. If the distribution is strongly
  skewed and no reference exists, use sequential and say so.
- **One palette per role per figure set.** The same variable keeps the same
  palette id, norm and class breaks across all panels. Different variables never
  share a diverging scale silently.
- **No gradient on nominal categories.** A gradient across category order
  invents continuity that the data do not have.
- **Red–green alone is not a categorical encoding.** Pair Okabe–Ito with direct
  labels, marker shapes or line styles, and run the CVD analyser.

### Anti-patterns

| Anti-pattern | Failure mechanism | Required fix |
|---|---|---|
| `jet` / rainbow on a continuous field | Non-monotonic lightness creates false boundaries; CVD and greyscale unreliable | Perceptually uniform id: `batlow`, `viridis`, `cividis`, `thermal`, `vik` |
| Diverging palette on skewed non-centred data | Implies a meaningful midpoint that does not exist; one arm is compressed | Sequential if no reference; otherwise fixed reference + symmetric norm |
| Gradient across nominal categories | Implies order and intermediate values; legend becomes unreadable | `ListedColormap` from a qualitative id, explicit boundaries, labels |
| Red–green-only coding | Deuteranopia/protanopia collapse the classes | Okabe–Ito or other CVD-checked set + shape/linestyle/texture; re-run analyser |
| Dark density palette on a light page | High-end values (the bright end) disappear; text contrast fails | `gsvi-density-ink` or `dense` on light; keep `gsvi-density`/`inferno` for dark |
| Nine-plus categories by hue alone | Pairwise ΔE falls below discrimination; greyscale fails | Group, facet, direct-label, or reduce to ≤ 8 |
| Decorative gradient on data marks | Suggests a second variable that does not exist | Flat fill; reserve gradients for data-driven or within-mark shading |

## Engine and tooling

`gsvi.palettes` is the single palette gateway; presets, gradients and QA all
resolve ids through it.

```python
from matplotlib.colors import Normalize
from gsvi import data
from gsvi.design import DesignSession

lon, lat, anomaly, meta = data.synth_temperature_anomaly()
lim = float(abs(anomaly).max())
with DesignSession("cartography", level="strict") as session:
    fig, ax = session.subplots()
    mesh = ax.pcolormesh(
        lon, lat, anomaly,
        cmap=session.tokens.role_cmap("diverging"),
        norm=Normalize(vmin=-lim, vmax=lim), shading="auto")
    session.colorbar(fig, mesh, ax, label="Temperature anomaly (°C)")
```

`to_cmap` behaviour to rely on:

- qualitative id → `ListedColormap`; never interpolated;
- cyclic id → the first colour is appended when the ends differ, closing the
  seam;
- provider id → the maintained package colormap is copied; if `cmcrameri` or
  `cmocean` is unavailable the catalogue records `load_error` and analysis
  returns `INSUFFICIENT_EVIDENCE`.

Presets bind roles to ids (`palette.categorical`, `palette.sequential`, ...) and
`matplotlib_rc()` sets `image.cmap` to `gsvi_<sequential>`. Other engines use
the same ids through `to_plotly_template()`, `to_ggplot_theme()`, `to_css()` and
`to_tokens()`. The engine follows the task (`ENGINE_SELECTION.md`); the palette
id is engine-neutral.

Gradient primitives live in `gsvi.gradients`: `gradient_bar`, `gradient_barh`,
`gradient_fill_between`, `gradient_line`, `gradient_histogram`,
`gradient_violin`, `gradient_polygon`, `gradient_scatter`. Their recipes and
classification are in `references/gradient-recipes.md`.

Executable commands:

```bash
.venv/bin/python -m gsvi palette-analyze --id vik --json
.venv/bin/python -m gsvi palette-analyze --json
.venv/bin/python -m gsvi palette-preview --kind sequential --out palettes/preview
.venv/bin/python -m gsvi preset --name nature --format rc
.venv/bin/python -m gsvi design audit out/fig.png out/fig.pdf out/fig.svg --preset nature
.venv/bin/python -m gsvi env
```

## Quality gates

| Gate | Check | Evidence command | Pass rule |
|---|---|---|---|
| Catalog integrity | Every id exists in `palettes/catalog.yaml`; no pasted hex list | Read the catalogue; `palette-analyze --id <id> --json` | Id resolves; `verdict` is not `FAIL` |
| CVD | Deuteranopia (gated) and protanopia (reported) separation | `palette-analyze --id <id> --json` | No deuteranopia fail issue; warn has a written reason |
| Greyscale | Pairwise ΔL or sequential lightness order | Same analyser + greyscale PNG inspection | Meets `references/accessibility.md`; lower values get labels/texture |
| Contrast | Text/lines against the actual background | Analyser contrast fields + visual check | ≥ 4.5:1 body text; ≥ 3:1 large text/lines |
| Category count | Qualitative classes | Count from the data | ≤ 8; 9–10 only with direct labels |
| Gradient semantics | Data-driven, within-mark or decorative | Recipe table + rendered PNG | Decorative gradients never on data marks or nominal categories |
| Sidecar | Palette ids, norm, class breaks, reference period | `.meta.json` written by `save_figure` | Present and consistent across the figure set |
| Visual review | Final print size, white/black/greyscale | `qa <figure> --json-out <path>` plus opening the PNG | No colour-only reading; print-size labels legible |

Verdict policy: `FAIL` blocks publication; `CONDITIONAL_PASS` requires a written
reason and a remediation (labels, texture, marker shape); `INSUFFICIENT_EVIDENCE`
means the evidence could not be produced, not that the palette is safe;
`NOT_RUN` is never reported as `PASS`. Do not tune thresholds to make a palette
pass.

```python
from gsvi.render import save_figure

# fig from the rendering block above.
result = save_figure(
    fig, "out/anomaly_map.png", preset="cartography",
    formats=("png", "pdf"),
    meta={"title": "Synthetic temperature anomaly",
          "data": {"source": "gsvi.data.synth_temperature_anomaly", "synthetic": True},
          "subject": "palette=gsvi-temperature; norm=symmetric; vcenter=0"},
)
# result["qa"]["verdict"] must be PASS or a justified CONDITIONAL_PASS.
```

## References

| File | Read it for |
|---|---|
| `references/palette-catalog.md` | All catalog ids by kind, semantics, preset defaults, zero-centred anomalies, category limits, backgrounds, cross-figure consistency |
| `references/gradient-recipes.md` | The eight gradient helpers, the three gradient classes, runnable recipes and gradient QA |
| `references/accessibility.md` | Exact thresholds, analyser metrics, verdict interpretation, remediation by issue code, publication checklist |
| `references/geoscience-conventions.md` | Precipitation, temperature anomaly, wind/phase, terrain, land cover and uncertainty conventions, plus anti-patterns |

Repository examples to compare against (synthetic data only, fictional island):
`examples/statistical/` for chart colour and gradients,
`examples/cartography/` for thematic map colour and legends,
`examples/terrain/` for hypsometric and bathymetric ramps,
`examples/excellent/` for accepted combinations and
`examples/bad-practices/` for rejected ones. Do not copy hex values from an
example; resolve the palette id.
