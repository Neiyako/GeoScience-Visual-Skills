# Output Specification

Defines the handoff contract, output sizes, file naming, sidecars, format rules
and QA verdict policy for every figure routed by `visual-director`. The handoff
is the unit of record: if it does not validate, the figure is not done.

## 1. Handoff schema

Schema id: `gsvi-figure-handoff/1`. Field names are literal; unknown top-level
fields are allowed only when prefixed `x_`.

### 1.1 Identity and question

| Field | Type | Required | Allowed values and validation |
|---|---|---|---|
| `schema` | string | yes | Exactly `gsvi-figure-handoff/1`. |
| `figure_id` | string | yes | Kebab-case, `^[a-z0-9]+(-[a-z0-9]+)*$`, ≤ 64 characters; equals `file_stem`. |
| `question` | string | yes | One sentence ending in `?`; no placeholder text. |
| `decision` | string | yes | Names the action or claim the figure supports. |
| `caption_note` | string | no | Synthetic-data or provenance statement used in the caption. |
| `notes` | string | no | Assumptions and deviations, including any missing intake item. |

### 1.2 Data

| Field | Type | Required | Allowed values and validation |
|---|---|---|---|
| `data.mode` | enum | yes | `synthetic` or `real`. All shipped examples and demos use `synthetic`. |
| `data.sources` | array | yes | At least one object with `ref`, `kind`, `n`. |
| `data.sources[].ref` | string | yes | `gsvi.data.<function>` for synthetic, or `data/real/<path>` for user-supplied real data. No URLs, no network sources. |
| `data.sources[].kind` | enum | yes | `tabular`, `raster`, `vector`, `volume`, `network`, `space-time`. |
| `data.sources[].n` | integer or null | yes | Analytic n; `null` only for raster/vector/volume without sampling. |
| `data.units` | object | yes | Variable name → unit string; no empty strings. Categorical units may be `class`. |
| `data.crs` | string or null | yes | EPSG code or geographic/datum string; `null` for every non-spatial figure. |
| `data.missingness` | string | yes | `none` or the handling rule, e.g. `listwise deletion, 3 of 180 rows`. |
| `data.uncertainty` | string | yes | `none` or a level-bearing description: `95% CI`, `SD`, `SE`, `ensemble range`. |

### 1.3 Classification, expression and route

| Field | Type | Required | Allowed values and validation |
|---|---|---|---|
| `classification` | array | yes | 1–3 of: `distribution`, `relationship`, `comparison`, `trend`, `composition`, `anomaly`, `spatial-pattern`, `process`, `3d-structure`, `time-evolution`. |
| `expression.space` | enum | yes | `2d`, `2.5d`, `3d`, `4d`. |
| `expression.medium` | enum | yes | `static`, `animated`, `interactive`. |
| `expression.justification` | string | yes | One sentence; for any space other than `2d`, it must name the real variable encoded by the extra dimension and what is lost. |
| `route.lead` | enum | yes | `statistical-charts`, `scientific-cartography`, `terrain-relief`, `multidimensional-visualization`, `color-intelligence`, `typography`, `scientific-layout`, `rendering-qa`. Planning figures normally lead with one of the first four. |
| `route.support` | array | no | Skill names; must not repeat the lead. |
| `route.combination` | enum or null | conditional | `null`, `map+statistics`, `map+3d-inset`, `multi-map+statistics`; required when the lead is cartographic and chart panels exist. |

### 1.4 Registry, engine and output

| Field | Type | Required | Allowed values and validation |
|---|---|---|---|
| `registry.variables` | array | yes | At least one object with `name`, `role`, `palette`, `scale`. |
| `registry.variables[].role` | enum | yes | `qualitative`, `sequential`, `diverging`, `cyclic`, `terrain`, `density`, `axis`, `facet`, `size`. |
| `registry.variables[].palette` | string or null | yes | Catalog id for encoded variables; `null` for `axis`, `facet`, `size`. |
| `registry.variables[].scale` | string | yes | Encoding convention with units where relevant. |
| `registry.font_theme` | enum | yes | `A`, `B`, `C`, `D`, `E` (defined in `DESIGN_SYSTEM.md`). |
| `registry.preset` | string | yes | An id present in `design-presets/`. |
| `registry.panel_labels` | enum | yes | `lowercase` or `uppercase`; one convention per figure. |
| `registry.scale_convention` | string | yes | Shared limits, zero/0 reference rules, log bases, graticule interval. |
| `engine.primary` | string | yes | Engine id present in `tools/gsvi/engine_registry.yaml`. |
| `engine.version` | string or null | no | Version string from the live environment; `null` until probed. |
| `engine.fallback` | array | no | Engine ids; empty when one engine draws every data layer. |
| `engine.switch_reason` | string or null | conditional | Required when more than one engine draws data layers in the figure. |
| `output.width_mm` | number | yes | Positive; use the venue width from section 3. |
| `output.height_mm` | number | yes | Positive. |
| `output.dpi` | integer | yes | ≥ 300 for print; ≥ 150 for screen-only; never below the venue minimum. |
| `output.formats` | array | yes | Non-empty subset of `png`, `pdf`, `svg`, `eps`, `tif`, `gif`, `html`. |
| `output.file_stem` | string | yes | Same regex as `figure_id`. |

### 1.5 QA

| Field | Type | Required | Allowed values and validation |
|---|---|---|---|
| `qa.verdict` | enum | yes | `PASS`, `CONDITIONAL_PASS`, `FAIL`, `INSUFFICIENT_EVIDENCE`, `NOT_RUN`. |
| `qa.iterations` | integer | yes | 0–3. Zero only with `NOT_RUN`. |
| `qa.history` | array | yes | One object per iteration with `iteration` 1–3, `hypothesis`, `change`, `verdict`, `evidence`. |
| `qa.report` | string or null | yes | Path to the `.qa.json` sidecar, or `null` before QA runs. |
| `qa.residual` | array | yes | Unresolved defects; must be empty for `PASS` and for `CONDITIONAL_PASS` unless the warning is restated. |

### 1.6 Validation rules

1. `figure_id == output.file_stem`; both match the kebab-case regex.
2. Every `registry.variables[].palette` exists in `palettes/catalog.yaml`; validate with `.venv/bin/python -m gsvi palette-analyze --id <id> --json`. A palette whose analyser verdict is `FAIL` may not be used as an encoded variable; `CONDITIONAL_PASS` must have its warning restated in `notes`.
3. Every `registry.preset` exists in `design-presets/`; validate with `.venv/bin/python -m gsvi preset --name <preset> --format rc`.
4. `data.crs` must be `null` when `route.lead` is `statistical-charts`; it must be non-null when `route.lead` is `scientific-cartography` or `terrain-relief`.
5. A non-2D `expression.space` without a justification naming the extra variable is invalid; downgrade to 2D or rewrite the justification.
6. When `data.uncertainty` is not `none`, the figure must display it or `notes` must justify the omission.
7. `qa.iterations > 3` is invalid. A `FAIL` at iteration 3 leaves `qa.residual` non-empty and blocks the publication-ready claim.
8. `qa.verdict == PASS` with non-empty `qa.residual` is a contradiction and invalid.
9. `data.mode == synthetic` requires `data.sources[].ref` to start with `gsvi.data.`; no external URL may appear anywhere in the handoff.
10. `route.combination` must be non-null when map panels and chart panels coexist.

## 2. Complete example (map + time-series composite)

```json
{
  "schema": "gsvi-figure-handoff/1",
  "figure_id": "fig3-island-precip-composite",
  "question": "Does the simulated wet-dry precipitation dipole correspond to the station-series anomaly?",
  "decision": "Decide whether the wet-dry contrast justifies a two-station monitoring network.",
  "data": {
    "mode": "synthetic",
    "sources": [
      {"ref": "gsvi.data.synthetic_geography", "kind": "vector", "n": null},
      {"ref": "gsvi.data.synth_precip_field", "kind": "raster", "n": null},
      {"ref": "gsvi.data.sensor_series", "kind": "tabular", "n": 180}
    ],
    "units": {"precipitation": "mm yr-1", "anomaly": "degC", "station_category": "class"},
    "crs": "EPSG:4326 (WGS84), plotted in PlateCarree",
    "missingness": "none",
    "uncertainty": "95% CI on the station series"
  },
  "classification": ["spatial-pattern", "trend"],
  "expression": {
    "space": "2d",
    "medium": "static",
    "justification": "The map carries the spatial pattern and the chart carries the temporal trend; no third measured dimension."
  },
  "route": {
    "lead": "scientific-cartography",
    "support": ["statistical-charts", "color-intelligence", "typography", "scientific-layout", "rendering-qa"],
    "combination": "map+statistics"
  },
  "registry": {
    "variables": [
      {"name": "precipitation", "role": "sequential", "palette": "gsvi-monsoon", "scale": "linear, mm yr-1"},
      {"name": "station_category", "role": "qualitative", "palette": "okabe-ito", "scale": "categorical, direct labels"},
      {"name": "anomaly", "role": "diverging", "palette": "gsvi-temperature", "scale": "symmetric at 0, degC"}
    ],
    "font_theme": "A",
    "preset": "cartography",
    "panel_labels": "lowercase",
    "scale_convention": "graticule 2 deg; scale bar in km; time axis linear; one colorbar per variable"
  },
  "engine": {
    "primary": "matplotlib",
    "version": null,
    "fallback": [],
    "switch_reason": "Cartopy GeoAxes draws the map panel; Matplotlib draws the chart panel and the composition."
  },
  "output": {
    "width_mm": 183,
    "height_mm": 120,
    "dpi": 300,
    "formats": ["png", "pdf"],
    "file_stem": "fig3-island-precip-composite"
  },
  "qa": {
    "verdict": "PASS",
    "iterations": 3,
    "history": [
      {"iteration": 1, "hypothesis": "station labels collide with the scale bar", "change": "label five stations with halos", "verdict": "CONDITIONAL_PASS", "evidence": "fig3.qa.json; visual.text_overlap"},
      {"iteration": 2, "hypothesis": "precipitation colorbar has no unit", "change": "label the colorbar mm yr-1", "verdict": "CONDITIONAL_PASS", "evidence": "fig3.qa.json; scientific.colorbar_label"},
      {"iteration": 3, "hypothesis": "no remaining structural defects", "change": "re-render without other edits", "verdict": "PASS", "evidence": "fig3.qa.json"}
    ],
    "report": "out/fig3-island-precip-composite.qa.json",
    "residual": []
  },
  "caption_note": "Synthetic geography; the island is fictional. Fields are simulated, not observations.",
  "notes": "No real data downloaded; all inputs from gsvi.data. Okabe-Ito greyscale warning mitigated with direct labels."
}
```

## 3. Output matrix

| Venue | Width | dpi | Formats | Font theme | Preset |
|---|---|---|---|---|---|
| Journal, single column | 89 mm | 300–600 | PDF + PNG; TIFF/EPS if required | A or C | `nature`, `science` |
| Journal, double column | 183 mm (`nature`) or 190 mm (`agu`) | 300–600 | PDF + PNG; TIFF/EPS if required | A or C | `nature`, `agu` |
| Chinese thesis or journal | 140 mm | 300–600 | PDF + PNG | D | `chinese-academic` |
| Slides and reports | 120–170 mm | 150–300 | PNG + SVG | C or E | `minimal`, `editorial` |
| Teaching and outreach | 140 mm (`gradient`) or 160 mm (`comic`) | 300 | PNG + PDF | B or C | `comic`, `gradient` |
| Map plate | 183 mm | 300–600 | PDF + PNG | A | `cartography`, `terrain` |
| 3D figure | 160 mm | 300 | PNG + PDF | C | `3d` |
| Interactive web | CSS viewport | 2× device pixel ratio | HTML + PNG fallback | C or E | Plotly template via `to_plotly_template` |

Rules: minimum 6 pt at final print size; panel letters 10–12 pt bold; axis titles
and colorbar labels 8–9 pt; ticks and legends 7–8 pt. Journal presets are visual
references, not official submission rules; verify the current author guidelines.
Vector formats carry text; do not convert labels to outlines. Font-theme letters
select fallback/venue profiles, not preferred faces: every preset requests Comic
Sans MS + Xiaolai (小赖字体) first (user decision, 2026-12-08), and B is the
informal profile rather than a face reserved for teaching work. A venue that explicitly forbids informal faces requires an explicit user
request for another primary face, recorded as a STANDARD exception or CUSTOM
tokens; a preset switch alone does not change the fixed faces.

## 4. File naming and sidecars

- File stem equals `figure_id`; example: `fig3-island-precip-composite`.
- Rendered files: `<stem>.png`, `<stem>.pdf`, and any other requested format.
- `gsvi.render.save_figure` writes `<stem>.meta.json` and `<stem>.qa.json` next to the figure; do not hand-write them.
- `.meta.json` records title, preset, preset file, palette roles, figure size in mm, dpi, output files, QA pointer, provenance `meta` and a UTC timestamp.
- Recommended `meta` keys: `title`, `author`, `keywords`, `script`, `data`. For real data, `data` records source, version, licence and CRS; for synthetic data, the generator name and seed.
- `.qa.json` records verdict, check counts, context and one row per check in the project QA vocabulary.
- Caption: map figures built from the island fixture must state "synthetic geography; fictional island". Charts must state n and the uncertainty definition.

Saving snippet with the real API:

```python
from gsvi.render import save_figure

result = save_figure(
    fig,
    "out/fig3-island-precip-composite.png",
    preset="cartography",
    formats=("png", "pdf"),
    meta={
        "title": "Simulated precipitation and station anomaly",
        "script": __file__,
        "data": {
            "generator": "gsvi.data.synthetic_geography",
            "seed": 31,
            "note": "Synthetic geography; fictional island.",
        },
        "keywords": "synthetic, precipitation, composite",
    },
)
print(result["files"])
print(result["qa"]["verdict"])
```

## 5. Format and embedding rules

- PDF: text as text, fonts embedded; the presets set `pdf.fonttype = 42` and `ps.fonttype = 42`.
- SVG: `svg.fonttype = "none"` keeps text editable; verify the receiving journal accepts SVG.
- PNG: 300–600 dpi for print; no JPEG for line art, labels or thin rules.
- EPS/TIFF: only when the venue requires them; check colour mode and compression.
- CJK: resolve Xiaolai first (the preferred CJK face), then the preset's Source Han/Noto/Songti fallbacks; run `gsvi font-check`; never fake bold (Xiaolai is Regular-only) or rely on an unverified fallback.
- Colour: every encoded variable uses a catalog palette id; run the analyser instead of trusting a tag. `gsvi-density` is dark-background only; use `gsvi-density-ink` on light backgrounds.
- Accessibility: check greyscale and deuteranopia; a palette that passes CVD but fails greyscale is `CONDITIONAL_PASS`, not a silent pass.
- Geometry: do not rasterise a vector map for a PDF figure; do not vector-trace a raster field.

## 6. QA verdict policy and iteration ledger

| Verdict | Meaning | Action |
|---|---|---|
| `PASS` | Every check passed. | Ship. |
| `CONDITIONAL_PASS` | Warnings only; no failures. | Ship only with the warning written into `notes` and accepted by the author. |
| `FAIL` | At least one check failed. | Fix and re-render; if still failing at iteration 3, report `residual`. |
| `INSUFFICIENT_EVIDENCE` | A required check did not run, or no checks exist. | Run the missing check; never treat as success. |
| `NOT_RUN` | QA was not executed. | Run it; `NOT_RUN` is not `PASS`. |

Iteration ledger record: `{iteration, hypothesis, change, verdict, evidence}`.
Rules: one hypothesis and one change per iteration; maximum three iterations;
evidence names the sidecar and failing check id; re-rolling palettes or thresholds
until a verdict improves is prohibited. At the cap, stop and report what remains
instead of hiding it. A figure is never called publication-ready from code
inspection alone: open the PNG/PDF, check greyscale and CVD, then decide.

## 7. Acceptance checklist

- [ ] Handoff validates against section 1; no unknown required field is empty.
- [ ] Every palette id exists in the catalog and has an analyser verdict.
- [ ] Preset id exists; font theme and sizes resolve at 6 pt or above.
- [ ] One font theme, one registry and one panel-label convention across panels.
- [ ] Units, n and uncertainty are present; omissions are justified in `notes`.
- [ ] `data.crs` is non-null exactly for spatial figures; schematic maps make no geographic claim.
- [ ] Output width, dpi and formats match the venue row in section 3.
- [ ] PNG/PDF inspected at final size, in greyscale and under deuteranopia.
- [ ] QA verdict, iteration history and residuals recorded; `NOT_RUN` not reported as pass.
- [ ] Caption states synthetic geography for the fictional island; no network source appears anywhere.

## 8. Commands

```bash
.venv/bin/python -m gsvi env
.venv/bin/python -m gsvi engines --json
.venv/bin/python -m gsvi preset --name cartography --format rc
.venv/bin/python -m gsvi palette-analyze --id batlow --id vik --json
.venv/bin/python -m gsvi font-check --preset chinese-academic --preview out/fonts.png
.venv/bin/python -m gsvi qa examples/statistical/output/01_gradient_bar.png --json-out out/01_gradient_bar.qa.json
.venv/bin/python -m gsvi regression capture --source examples/statistical/output --baseline out/baseline
.venv/bin/python -m gsvi regression check --baseline out/baseline --current examples/statistical/output
```
