---
name: visual-director
description: Plans, classifies and routes scientific figures before rendering starts. Applies when a request begins with a research question or dataset rather than a named chart; when choosing between the domain-neutral statistical-charts line and the spatial scientific-cartography or terrain-relief line; when deciding 2D, 2.5D, 3D, 4D or animation; when composing map+statistics multi-panel figures; when fixing a variable-to-palette registry, font theme and scale convention; or when a figure plan and handoff JSON must be written. Trigger terms include figure planning, chart or map, visual consistency, multi-panel, publication figure, 科研绘图, 期刊配图, 制图方案, 可视化选型, 统计图还是地图. Not for executing one known chart or one known map edit, which belong to the specific skill.
---

# Visual Director

Owns the twelve-step figure workflow. Decides which visualization line a request
belongs to, keeps one visual system across panels, and hands a machine-readable
plan to the rendering skill. All worked examples use deterministic synthetic data
from `gsvi.data`; there is no network access and no real-data download.

**Design enforcement is part of routing.** The handoff names one shipped preset
and one of the three enforcement levels: `strict` (default; no exceptions),
`standard` (written `DesignException` with approver), or `custom` (user-supplied
tokens that still pass internal consistency). The renderer must use
`DesignSession`, not a bare `save_figure` call. The seven mandatory steps are:
read `DESIGN_CONSTITUTION.md` → load `DesignTokens` → initialize the adapter →
generate with the approved system → run the design auditor → correct and
re-render → deliver only the verified artifact set. Replacing the fixed faces,
inventing a palette, ignoring a required gradient or skipping the auditor is a
handoff defect, not a style choice.

## When to use

Use when:
- the request starts from a question, decision or dataset, not a chart name;
- it is unclear whether the result is a statistical chart or a map;
- a figure combines a map with charts, an inset or a 3D panel;
- 2D/2.5D/3D/4D, animation or multi-panel structure must be decided;
- palette, font and scale conventions must stay consistent across panels;
- a figure plan and handoff are needed before another skill renders.

Do not use when:
- one named chart on a known table is requested → `statistical-charts`;
- CRS, projection or map furniture is the whole job → `scientific-cartography`;
- terrain, hillshade or slope is the whole job → `terrain-relief`;
- an already rendered figure must be diagnosed → `rendering-qa`;
- only a palette or font question remains → `color-intelligence` or `typography`.

## Workflow

The twelve steps are fixed; a step is complete only when its handoff field is filled.
Synthetic data is the default for every plan; never download real data for a demo.

| # | Step | Action | Exit criterion |
|---|---|---|---|
| 1 | State question and decision | One sentence each; name who does what differently if the figure succeeds. | `question`, `decision` non-empty |
| 2 | Inventory data | Generator or path, kind, variables, units, n, missingness, uncertainty, CRS if spatial. Prefer `gsvi.data` fixtures. | `data` complete |
| 3 | Classify the figure | Apply the classification table; keep 1–3 labels. | `classification` filled |
| 4 | Choose expression | Apply the 2D/2.5D/3D/4D table; write the justification sentence. | `expression` filled |
| 5 | Choose the engine | Apply the engine shortlist; probe the live environment with `.venv/bin/python -m gsvi engines --json`. | `engine.primary` present in the registry |
| 6 | Choose colour roles | Start from the preset's token roles (`palette.categorical/sequential/...`); a substitution is a documented STANDARD exception or CUSTOM tokens, not an agent preference. | `registry.variables` complete |
| 7 | Choose typography and size | Fixed primary faces: Comic Sans MS + Xiaolai. One preset, venue width, token sizes at final print size with a 6 pt floor. | `registry.font_theme`, `output` |
| 8 | Design hierarchy | Layer order, panel order, labels, annotations, shared limits. | `registry.scale_convention` |
| 9 | Fix output | Preset id, dpi, formats, file stem, sidecars. | `output` complete |
| 10 | Render | Use `with DesignSession(preset, level="strict") as session:` and `session.save(...)` with provenance in `meta`. The session loads tokens, applies the adapter, audits live and artifact output, and refuses a failed STRICT delivery. | files plus `.meta.json`, `.qa.json`, `.design-qa.json` |
| 11 | Run QA | Open the PNG/PDF at final size; run `gsvi qa` and `gsvi design audit`; read failing check ids. | scientific, visual and design verdicts recorded |
| 12 | Iterate | At most three iterations; stop and report residual defects. | `qa.iterations` ≤ 3, `residual` written |

### Handoff contract

The handoff is the only object the rendering skill needs; `references/output-spec.md` validates every field. `gsvi.plan.plan_figure()` can generate the machine-readable starting point, and `gsvi.plan.write_plan()` writes it to JSON:

```bash
.venv/bin/python -m gsvi plan "Compare seasonal warming across East China" \
  --rows 240 --time --json
```

The plan records assumptions and open questions separately. When a critical
scientific parameter is unknown (units, baseline period, aggregation level,
sample size, CRS or uncertainty definition), ask the user instead of filling a
default. The QA block in the handoff must keep scientific and visual verdicts
separate; `NOT_RUN` is not a pass.

```json
{
  "schema": "gsvi-figure-handoff/1",
  "figure_id": "fig2-treatment-response",
  "question": "Does Treatment B differ from Control after adjusting for the covariate?",
  "decision": "Choose the treatment for the follow-up trial.",
  "data": {
    "mode": "synthetic",
    "sources": [{"ref": "gsvi.data.experiment_groups", "kind": "tabular", "n": 180}],
    "units": {"response": "score points", "covariate": "years"},
    "crs": null,
    "missingness": "none",
    "uncertainty": "95% CI on group means"
  },
  "classification": ["comparison", "distribution"],
  "expression": {
    "space": "2d", "medium": "static",
    "justification": "Two groups compared on one response; no third measured dimension."
  },
  "route": {
    "lead": "statistical-charts",
    "support": ["color-intelligence", "typography", "scientific-layout", "rendering-qa"],
    "combination": null
  },
  "registry": {
    "variables": [
      {"name": "group", "role": "qualitative", "palette": "okabe-ito", "scale": "categorical"},
      {"name": "response", "role": "axis", "palette": null, "scale": "linear, score points"},
      {"name": "batch", "role": "facet", "palette": null, "scale": "three panels"}
    ],
    "font_theme": "C",
    "preset": "nature",
    "panel_labels": "lowercase",
    "scale_convention": "linear y; zero shown for effect size; shared y across panels"
  },
  "engine": {"primary": "matplotlib", "version": null, "fallback": ["seaborn"], "switch_reason": null},
  "output": {
    "width_mm": 89, "height_mm": 60, "dpi": 300,
    "formats": ["png", "pdf"], "file_stem": "fig2-treatment-response"
  },
  "qa": {"verdict": "NOT_RUN", "iterations": 0, "history": [], "report": null, "residual": []},
  "caption_note": "Synthetic experiment; no real participants.",
  "notes": ""
}
```

### Two worked routes

**Route A — generic multi-discipline experiment (statistical line).**
Question and decision are the handoff above; data from
`gsvi.data.experiment_groups(n_per=60, seed=101)` (three groups, n = 180, covariate in
years, response in score points, no CRS, 95% CI); single-column journal, PNG + PDF at
89 mm, 300 dpi. Classification `comparison + distribution`; expression 2D (no measured
third dimension). Route: `statistical-charts` leads; `color-intelligence` fixes group
colour as `okabe-ito`; `typography` uses theme C Modern Scientific; `scientific-layout`
arranges a raincloud plus a covariate panel; `rendering-qa` runs the gate. Group is the
only colour encoding, batch is a facet, response is the y-axis; preset `nature`;
lowercase panel labels. QA history: iteration 1 found the batch legend covering the
strip, fixed by faceting instead of colour; iteration 2 returned PASS.

**Route B — synthetic-island map plus time-series composite (both lines).**
Question: how simulated annual precipitation over a fictional island relates to a
simulated station series; decision: whether the wet/dry dipole justifies a monitoring
network. Data: `gsvi.data.synthetic_geography(seed=31)` for land, provinces, rivers,
lakes and stations, `gsvi.data.synth_precip_field(seed=11)` in mm yr⁻¹ and
`gsvi.data.sensor_series(n=180, n_sensors=1, seed=103)` for the series. CRS: geographic,
PlateCarree, 0–10°E, 40–50°N; the island is fictional, so the caption says so and no real
data is fetched. Classification `spatial-pattern + trend`; expression 2D, no 3D because
elevation is not the message. Route: `scientific-cartography` leads the map panel;
`statistical-charts` leads the time-series panel with no CRS assumptions;
`scientific-layout` composes; `color-intelligence` and `rendering-qa` support. Registry:
precipitation → `gsvi-monsoon`; station category → `okabe-ito` with direct labels;
series anomaly → `gsvi-temperature` at zero; font theme A Academic Classic; preset
`cartography`; 183 mm double column, 300 dpi, PNG + PDF. QA: iteration 1 fixed station
labels colliding with the scale bar by labelling five stations with halos; iteration 2
fixed a unit-less colorbar to "mm yr⁻¹"; iteration 3 returned PASS. Repository
analogues: `examples/cartography/` and `examples/statistical/`.

## Decision rules

### Intake checklist

No render happens until every row is answered or explicitly marked as an assumption.

| Required input | Ask | Missing-value rule |
|---|---|---|
| Question | What scientific question does the figure answer? | Stop; do not guess from the data. |
| Decision | What decision or claim does the figure support? | Stop; a figure without a decision is decoration. |
| Data dictionary | Name, type and role of every variable; row meaning. | Stop; do not infer roles from column order. |
| Units | Unit for every quantitative variable, including transforms. | Stop for any quantitative axis. |
| CRS if spatial | EPSG code or geographic/datum; `null` when non-spatial. | Stop if spatial without CRS; non-spatial must set `null`. |
| n | Analytic n per group and panel; exclusions stated. | Missing → `INSUFFICIENT_EVIDENCE`; no inferential statistics. |
| Uncertainty | SD, SE, CI level, ensemble range, or `none`. | Missing → stop for inference; descriptive plot must be marked "no uncertainty". |
| Venue | Journal, thesis, slide, report or web; column width and current guidelines. | Assume 89 mm single column at 300 dpi and record the assumption. |
| Output format | PNG, PDF, SVG, EPS, TIFF; dpi; colour policy. | Assume PNG + PDF at 300 dpi and record the assumption. |

### Question and data classification

| Class | Question shape | Minimum data | Default 2D form |
|---|---|---|---|
| Distribution | How do values vary and spread? | One continuous variable plus grouping; n per group; unit | Histogram, ECDF, box, violin, raincloud |
| Relationship | Do variables co-vary? | Two or more continuous variables with pairing | Scatter, hexbin, smoothing line |
| Comparison | Do groups differ? | Categorical factor plus response; effect size and CI | Dot plot, raincloud, bar with CI |
| Trend | How does a value change over time or order? | Ordered axis plus value; sampling interval | Line, area, step |
| Composition | How do parts form a whole? | Parts summing to a constant; closure rule | Stacked bar or area; avoid pie above three parts |
| Anomaly | Where or when does a value deviate? | Signed value plus a stated reference | Diverging map or diverging line |
| Spatial pattern | Where is a field and how is it arranged? | Geometry plus CRS plus attribute or raster | Thematic map |
| Process | How does a mechanism work? | Nodes/edges or stage sequence | Schematic or flow, not a quantitative chart |
| 3D structure | What is the three-dimensional shape? | x, y, z or a scalar volume | 3D surface, isosurface, volume |
| Time evolution | How does a field change through time? | Space–time array with a real time axis | Small multiples, Hovmöller, animation |

A spatial class requires an actual CRS or geometry; Cartesian x/y in a scatter or PCA biplot is not a map.

### 2D/2.5D/3D/4D decision

| Expression | Use when | Required justification | Refuse when |
|---|---|---|---|
| 2D | Default for quantitative comparison, print and multi-panel figures. | "Default; no extra dimension is needed." | Never; 2D is the fallback. |
| 2.5D | Terrain or a surface needs depth cues and the third variable is contextual. | Name the elevation or context variable; state vertical exaggeration if any. | The third dimension is a categorical comparison, or perspective would distort a quantitative comparison. |
| 3D | x, y and z are all measured dimensions; occlusion is manageable; one view or interactive exploration suffices. | Name the z variable, what the reader gains and what perspective costs. | z is decorative, categorical or used only to look modern. |
| 4D | A 3D field plus time, or a 2D field where the temporal sequence is the message. | Name the time axis and why small multiples or animation are needed; provide a static fallback. | Time can be faceted in 2D without loss. |

Write `expression.justification` as: (a) the real variable encoded by the extra
dimension, (b) what the reader gains, (c) what is lost. If any part cannot be named,
downgrade to 2D. 3D is not a quality upgrade.

### Routing between the two lines

| Request signature | Line | Lead skill | Support | Boundary rule |
|---|---|---|---|---|
| Distribution, relationship, comparison, trend, composition, uncertainty, model evaluation, Taylor diagram, Hovmöller, generic x/y | Domain-neutral statistical | `statistical-charts` | `color-intelligence`, `typography`, `scientific-layout`, `rendering-qa` | No CRS, no projection, no map furniture, no geographic vocabulary. Works for any discipline. |
| Coordinates, CRS, administrative boundaries, projection, scale bar, north arrow, locator inset, graticule | Spatial cartographic | `scientific-cartography` | `color-intelligence`, `typography`, `rendering-qa` | The map owns projection, layers and furniture. |
| DEM, hillshade, slope, aspect, relief profile, vertical exaggeration | Terrain | `terrain-relief` | `scientific-cartography`, `typography` | Relief rules own the raster; state vertical exaggeration. |
| Volume, isosurface, point cloud, 2.5D/3D/4D structure | Multidimensional | `multidimensional-visualization` | `scientific-layout`, `rendering-qa` | The third dimension must pass the 3D justification test. |
| Map plus chart, map plus inset chart, multi-map plus time series | Composite | `scientific-cartography` or `terrain-relief` for map panels; `statistical-charts` for chart panels | `scientific-layout` composes; one shared registry | Combine panels, never blend grammars. |

Map+statistics combination rules:
1. Fix map extent, CRS and layer order first; the statistical panel never inherits them.
2. Build chart panels on Cartesian axes with their own units; no graticule, north arrow or scale bar on a chart.
3. Compose with `scientific-layout`: one preset, one font theme, one panel-letter convention.
4. Share one registry. The same variable keeps the same palette id in every panel; different variables may share a perceptual role but not a colorbar unless units and range match.
5. Use a shared colorbar only for the same variable, units and range; otherwise label each bar separately.
6. Caption the map as synthetic geography when the island fixture is used, and caption the chart with its uncertainty definition.

### Visual-consistency registry

| Registry key | Variable role | Palette id (default; alternatives) | Scale and encoding convention |
|---|---|---|---|
| Category or group | Qualitative | `okabe-ito`; `tab10` for screen drafts | At most eight categories; Okabe-Ito carries a greyscale warning, so add direct labels or texture and record `CONDITIONAL_PASS`. `gsvi-earth`, `Set2` and `gsvi-pastel` fail at least one analyser test and are not publication defaults. |
| Ordered magnitude | Sequential | `batlow`; `viridis`, `cividis`, `gsvi-glacier`, `gsvi-monsoon`, `thermal` | One direction, monotonic lightness, labelled colorbar with units. |
| Signed anomaly | Diverging | `vik`; `gsvi-anomaly`, `gsvi-temperature`, `RdBu`, `BrBG` | Symmetric about 0 or a stated reference; never centred on the sample mean by default. |
| Direction or phase | Cyclic | `gsvi-windrose`; `phase`, `twilight` | Angular units; seam closed; no ordering implied. Twilight warns on lightness range, so record the reason. |
| Elevation or bathymetry | Terrain | `gsvi-hypsometric`; `gsvi-bathymetry`, `terrain`, `gist_earth` | Metres; state vertical exaggeration and datum. |
| Point or field density | Density | `inferno`; `gsvi-density` (dark background), `gsvi-density-ink` (light), `magma`, `dense` | Counts per unit area; match the background the palette was designed for. |

Figure-level conventions: one font theme per figure — A Academic Classic,
B Comic Creative, C Modern Scientific, D Chinese Academic, E Editorial. Every
theme now requests Comic Sans MS + Xiaolai (小赖字体) first; the letter selects
the fallback/venue profile (A/D serif, C/E sans, B DejaVu). Default C for
multi-panel journal figures, A for cartography, D for Chinese academic output;
B is the informal profile, no longer reserved for teaching. A venue that
forbids informal faces requires an explicit user request for another primary
face, recorded as a STANDARD exception or CUSTOM tokens; selecting a preset
alone does not change the fixed primary face. Scale is
linear by default; log only across two or more orders of magnitude with the base
stated; bars include zero; comparable panels share limits.
Units use a thin space except `°` and `%`; coordinates use `100°E–110°E`, `35°N`.

Worked registry for Route B:

```text
precipitation_mm  -> sequential / gsvi-monsoon    (linear; colorbar "mm yr-1")
station_category  -> qualitative / okabe-ito     (categorical; direct labels)
series_anomaly    -> diverging / gsvi-temperature (symmetric at 0; unit degC)
font_theme        -> A Academic Classic
scale_convention  -> graticule 2 deg; time axis linear; one colorbar per variable
```

### Common failure modes

| Symptom | Cause | Fix |
|---|---|---|
| Missing units, n or decision | Rendering before intake completes | Return to the checklist; do not patch the figure. |
| Scatter plot has a projection or graticule | Spatial grammar leaked into the statistical line | Remove map furniture; label generic x and y with units. |
| Map panel has chart spines and a legend box | Statistical frame applied to a map | Use cartography layers and map furniture; no chart frame. |
| 3D hides group differences | 3D chosen as decoration | Downgrade to 2D; keep 3D only with a written justification. |
| Rainbow/jet continuous field | Habit instead of a palette id | Use `batlow`, `vik`, `viridis`, `cividis` or `thermal`. |
| Diverging map centred on the mean | Unstated reference | Centre on 0 or a stated threshold; symmetric norm. |
| Categorical colours interpolated | Gradient applied to unordered classes | Use the listed colormap from `to_cmap`; no invented intermediate colours. |
| Inference shown without uncertainty | CI/SD omitted | Show the interval or remove the inferential claim. |
| Text below 6 pt or outside the canvas | Shrinking instead of re-laying out | Re-layout, shorten labels, reduce panel count. |
| QA `NOT_RUN` reported as pass | No evidence collected | Re-run QA or report `INSUFFICIENT_EVIDENCE`; `NOT_RUN` is not a pass. |
| Demo filled by downloading real data | Convenience | Use a `gsvi.data` synthetic fixture; no network in this workflow. |

## Engine and tooling

### Engine shortlist

| Engine | Use when | Avoid when |
|---|---|---|
| Matplotlib | Final static 2D figures; precise layout; PNG/PDF/SVG/EPS/TIFF. | You need interactive exploration. |
| Seaborn | A statistical layer (distribution, regression, faceting) saves code. | Final typographic control matters; drop to Matplotlib. |
| Plotly | Interactive web output or a time slider is the deliverable. | Final print, unless static export, fonts and vector fidelity are verified. |
| Altair / Vega-Lite | Reproducible web charts with a declarative grammar. | Print typography and fine layout control. |
| Cartopy + Matplotlib | Regional maps with a real CRS, reprojection and map furniture. | Non-spatial charts. |
| PyGMT / GMT | Map typography and graticules matter most; GMT binary is available. | GMT is missing; use Cartopy on this machine. |
| PyVista | 3D surfaces, volumes, isosurfaces and point clouds. | Flat statistical charts; perspective would distort comparisons. |
| Datashader | Millions of points where overplotting hides density, and the registry reports it available. | Sparse data, precise category comparison, or a missing install. |
| R ggplot2 / tmap, QGIS | The project is R-first or a production atlas plate is required. | The environment is Python-only; these are not installed here. |

On this machine the live registry reports Matplotlib, Seaborn, Plotly, GeoPandas,
Cartopy, Rasterio, rioxarray, xarray and PyVista available; R, GMT, QGIS, GRASS, SAGA,
ParaView, Blender and Datashader are currently missing. Confirm with `gsvi engines --json`;
never claim a missing engine. One engine draws one panel; a switch between engines
inside a figure requires `engine.switch_reason` in the handoff.

### Commands

```bash
.venv/bin/python -m gsvi engines --json
.venv/bin/python -m gsvi preset --name nature --format rc
.venv/bin/python -m gsvi palette-analyze --id vik --json
.venv/bin/python -m gsvi font-check --preset chinese-academic --preview out/fonts.png
.venv/bin/python -m gsvi design verify-presets
.venv/bin/python -m gsvi design audit out/fig.png out/fig.pdf out/fig.svg --preset nature
.venv/bin/python -m gsvi qa examples/statistical/output/01_gradient_bar.png --json-out out/01_gradient_bar.qa.json
```

## Quality gates

### QA loop, capped at three iterations

1. Render first, then open the PNG or PDF at final print size; code inspection is not evidence.
2. Run `.venv/bin/python -m gsvi qa figure.png --json-out out/qa.json` and read the verdict plus failing check ids.
3. One iteration means one named hypothesis, one change, one re-render and one re-QA. Record it in `qa.history`.
4. PASS ships. CONDITIONAL_PASS ships only with the warning written into `notes`. FAIL after three iterations is reported with `residual`; it is never called publication-ready. `NOT_RUN` is not PASS.
5. Forbidden fixes: moving thresholds, dropping below 6 pt, deleting uncertainty or outliers, re-rolling palettes until the analyser passes, cropping text out of the canvas.

### Pre-flight and done criteria

Before step 10: intake complete, palette ids analysed, preset validated, font resolved.
A figure is done only with all of these: question and decision recorded; synthetic data
provenance in `.meta.json`; one font theme and one registry across panels; units on every
quantitative axis and colorbar; uncertainty shown or omission justified; QA verdict,
iteration count and residuals in the handoff; map captions stating synthetic geography.

## References

- [Routing rules](references/routing.md) — request classification, line separation, composite patterns and ambiguity resolution.
- [Output specification](references/output-spec.md) — full handoff schema, validation rules, output matrix, sidecars and QA verdict policy.
- Repository examples: [statistical](../../examples/statistical/), [cartography](../../examples/cartography/), [terrain](../../examples/terrain/), [multidimensional](../../examples/multidimensional/). Do not create an `examples/` directory inside this skill.
- Related skills and their file paths are listed in [SKILL_INDEX.md](../../SKILL_INDEX.md).
