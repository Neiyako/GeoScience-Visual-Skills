# Skill Index

## Two visualization lines, one mandatory design system

Every render passes through `DESIGN_CONSTITUTION.md` and `DesignSession`, which
load the DesignTokens, initialize the adapter, audit the live figure and the
PNG/PDF/SVG artifacts, auto-correct safe deviations and enforce the
STRICT/STANDARD/CUSTOM delivery gate. The chart/map split below is about
grammar; design compliance is cross-cutting.

```
                     ┌──────────────────────┐
                     │    visual-director   │
                     │  diagnose + route    │
                     └──────────┬───────────┘
              ┌─────────────────┴──────────────────┐
              │                                    │
   ┌──────────▼───────────┐            ┌───────────▼────────────┐
   │ statistical-charts   │            │ scientific-cartography │
   │ generic, any field   │            │ CRS, maps, boundaries  │
   └──────────┬───────────┘            └───────────┬────────────┘
              │                                    │
              │                        ┌───────────▼────────────┐
              │                        │     terrain-relief     │
              │                        └───────────┬────────────┘
              │                                    │
              │                        ┌───────────▼────────────┐
              │                        │ multidimensional-viz   │
              │                        │ 2.5D / 3D / 4D         │
              │                        └───────────┬────────────┘
              └─────────────────┬──────────────────┘
                     ┌──────────▼───────────┐
                     │  scientific-layout   │
                     └──────────┬───────────┘
                     ┌──────────▼───────────┐
                     │    rendering-qa      │
                     └──────────────────────┘

Cross-cutting: color-intelligence · typography
```

## Routing table

| Request | Skill | Why |
|---|---|---|
| "Which chart should I use for this distribution / relationship / time series?" | `statistical-charts` | domain-neutral chart grammar |
| "Make a gradient bar / violin / correlation matrix" | `statistical-charts` + `color-intelligence` | chart form first, gradient second |
| "Show uncertainty / confidence interval / significance" | `statistical-charts` | uncertainty vocabulary |
| "Compare models with a Taylor diagram" | `statistical-charts` | model-evaluation chart |
| "Make a Hovmöller diagram" | `statistical-charts` | space–time chart; geography optional |
| "Map this province / river / raster / station field" | `scientific-cartography` | CRS, projections, layers, furniture |
| "Add a scale bar / north arrow / inset locator" | `scientific-cartography` | map furniture |
| "Show terrain / hillshade / slope / DEM" | `terrain-relief` | relief-specific rules |
| "Make a 3D surface / volume / isosurface / point cloud" | `multidimensional-visualization` | 2.5D/3D/4D decisions |
| "Animate a time series of fields" | `multidimensional-visualization` + `scientific-layout` | animation + static fallback |
| "Compose a 2×2 or 2×3 journal figure" | `scientific-layout` | panels, shared scales, labels |
| "Choose a palette for anomalies / land cover / wind" | `color-intelligence` | semantic colour roles |
| "Which font / size / CJK mix / PDF embedding?" | `typography` | type system + export |
| "Check this figure / why does it look wrong?" | `rendering-qa` | evidence-based QA |
| "Is the data, CRS, statistics or uncertainty defensible?" | `rendering-qa` + Scientific QA | data/statistics/space checks before visual checks |
| "Is the font/contrast/panel spacing/journal width acceptable?" | `rendering-qa` + Visual QA | separate visual verdict |
| "Does the figure follow the Constitution, tokens, fonts, palette and gradients?" | `rendering-qa` + Design QA | separate design verdict; `gsvi design audit` |
| "Which data source / boundary / licence should I use?" | `scientific-cartography` + `DATA_SOURCES.md` | provenance before plotting |
| "Plan a whole figure from a research question" | `visual-director` | intake, routing, consistency, `gsvi.plan.FigurePlan` |

## Three QA lines since 0.2.0

`rendering-qa` no longer treats structural QA as one undifferentiated verdict:

- **Scientific QA** (`gsvi.qa.scientific`): data shape/types/missing/units/time,
  CRS/geometry/boundary provenance, raster registration/alignment, sample size,
  CI, causal wording, multiple comparisons, interpolation, log scale and colour
  range. Writes `.scientific-qa.json` only when checks are supplied.
- **Visual QA** (`gsvi.qa.visual`): font hierarchy, legend occlusion, panel
  spacing, whitespace, greyscale/CVD separation, text contrast, ink balance and
  journal width/DPI/format. Writes `.visual-qa.json` on every render.
- **Design QA** (`gsvi.design`): actual resolved font files, token palette
  membership, cmap/gradient identity, typography hierarchy, background, layout,
  cross-figure fingerprint. Writes `.design-qa.json` and enforces
  STRICT/STANDARD/CUSTOM; a failed STRICT delivery is quarantined.
- The historical combined `.qa.json` remains for compatibility; its verdict is
  the worst of the input checks, not a substitute for the three independent
  verdicts.

A figure can be `PASS` visually and `NOT_RUN` scientifically or in design.
Report each line separately; `NOT_RUN` is never `PASS`.

## Skill files

| Skill | Main file | Key references |
|---|---|---|
| Visual Director | `skills/visual-director/SKILL.md` | `references/routing.md`, `references/output-spec.md` |
| Color Intelligence | `skills/color-intelligence/SKILL.md` | `references/palette-catalog.md`, `references/gradient-recipes.md`, `references/accessibility.md` |
| Typography | `skills/typography/SKILL.md` | `references/font-themes.md`, `references/mixed-script.md`, `references/export.md` |
| Statistical Charts | `skills/statistical-charts/SKILL.md` | `references/chart-selection.md`, `references/advanced-charts.md`, `references/gradient-by-chart.md`, `references/uncertainty.md` |
| Scientific Cartography | `skills/scientific-cartography/SKILL.md` | `references/projections.md`, `references/layers-and-hierarchy.md`, `references/map-furniture.md` |
| Terrain & Relief | `skills/terrain-relief/SKILL.md` | `references/hillshade.md`, `references/terrain-metrics.md` |
| Multidimensional | `skills/multidimensional-visualization/SKILL.md` | `references/2d-25d-3d-4d.md`, `references/volume-rendering.md` |
| Scientific Layout | `skills/scientific-layout/SKILL.md` | `references/layout-patterns.md`, `references/captions.md` |
| Rendering QA | `skills/rendering-qa/SKILL.md` | `references/qa-checks.md`, `references/verdict-policy.md` |

## Twelve-step figure workflow (visual-director)

1. State the scientific question and the decision the figure must support.
2. Inventory data: type, dimensions, units, CRS, n, missingness, uncertainty.
3. Classify the figure: distribution, relationship, comparison, trend,
   composition, spatial pattern, anomaly, process, 3D structure, time evolution.
4. Choose 2D, 2.5D, 3D or animated expression.
5. Choose the engine from `ENGINE_SELECTION.md`.
6. Choose colour roles and palette ids.
7. Choose typography and physical size.
8. Design layers, hierarchy and annotations.
9. Fix output format, dpi and naming.
10. Render inside a `DesignSession`; deliver only a verified artifact set.
11. Run rendering QA and `gsvi design audit`, and inspect the PNG/PDF yourself.
12. Iterate; stop after three rounds and report what remains.

## Commands

```bash
.venv/bin/python -m gsvi env
.venv/bin/python -m gsvi preset --name nature --format rc
.venv/bin/python -m gsvi palette-analyze --json
.venv/bin/python -m gsvi palette-preview --out palettes/preview
.venv/bin/python -m gsvi font-check --preset chinese-academic --preview out/fonts.png
.venv/bin/python -m gsvi design verify-presets
.venv/bin/python -m gsvi design audit out/fig.png out/fig.pdf out/fig.svg --preset nature
.venv/bin/python -m gsvi engines --capability 3d
.venv/bin/python -m gsvi qa examples/statistical/output/01_gradient_bar.png --json-out out/01_gradient_bar.qa.json
.venv/bin/python -m gsvi regression capture --source examples/statistical/output --baseline out/baseline
.venv/bin/python -m gsvi regression check --baseline out/baseline --current examples/statistical/output
```

## Data note

All examples use `gsvi.data` synthetic fixtures. The island in the cartography
examples is fictional. Real-data loaders live in `gsvi.realdata` and are not
used by the gallery.
