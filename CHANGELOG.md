# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

- **Mandatory design enforcement**: `DESIGN_CONSTITUTION.md` and its
  machine-readable mirror `design-presets/constitution.yaml`; central
  `DesignTokens`; Matplotlib, Seaborn, Plotly, Altair, SVG and Three.js
  adapters; a Design Compliance Auditor for live figures and PNG/PDF/SVG
  artifacts; STRICT/STANDARD/CUSTOM enforcement with `.gsvi-rejected/`
  quarantine; and `DesignSession`, the seven-step agent workflow. Fixed primary
  faces are Comic Sans MS (Latin) and Xiaolai (CJK) unless the user explicitly
  requests another face. Design QA writes a separate `.design-qa.json`.
- Discovery and citation assets: bilingual repository description and topics,
  full `README.en.md`, `llms.txt` for AI agents, `AGENTS.md` for coding agents,
  `CITATION.cff`, and a FAQ section in both READMEs.
- Static documentation site under `website/`, built by `scripts/build_site.py`
  into `site/` and deployed by `.github/workflows/pages.yml`: landing page,
  nine skill pages generated from `skills/*/SKILL.md`, `sitemap.xml`,
  `robots.txt`, Open Graph tags and JSON-LD (SoftwareApplication, FAQPage,
  TechArticle).
- Five original warm palette ramps now registered in `palettes/catalog.yaml`:
  `gsvi-sunrise` (yellow-coral-crimson), `gsvi-amber` (ivory-gold-umber),
  `gsvi-terracotta` (cream-clay-umber), `gsvi-ember` (gold-vermilion) and
  `gsvi-warm-terrain` (sand-rust hypsometric). Catalog grows from 33 to 38.
- South China real-data example series (`examples/south-china`, 7 figures) using
  ERA5 2025 city climate, Natural Earth boundaries and a Terrarium DEM.
- Seven palettes transcribed from a user-supplied multi-panel reference sheet:
  `journal-spectrum` (nine-colour categorical) and six three-step ramps
  (`journal-sky`, `journal-cobalt`, `journal-orchid`, `journal-blush`,
  `journal-ochre`, `journal-rose`). All measure CONDITIONAL_PASS; the catalog
  grows from 52 to 59.

### Changed

- Documentation site SEO and build pipeline: sitemap `lastmod` now uses source
  commit dates and includes homepage gallery image entries; skill pages add
  `BreadcrumbList`, `inLanguage`, `dateModified`, `mainEntityOfPage`,
  Open Graph/Twitter image metadata and a skip link; the homepage adds
  `WebSite` JSON-LD, hero preload/fetchpriority and intrinsic image dimensions;
  generated `404.html` and `.nojekyll`; `build_site.py` accepts `--out` and is
  covered by `tests/test_site.py` (9 contract tests). Test baseline is 337
  (336 passed, 1 skipped) and doc counts are synced.

### Fixed

- `scripts/build_site.py`: quoted YAML frontmatter descriptions no longer
  break `meta` attributes or JSON-LD; multi-line ordered list items stay in
  their `<li>`; relative repository links in skill docs resolve to GitHub.
- Removed unused imports and local variables flagged by `ruff` across
  `tools/gsvi` and `scripts/`.

## [0.2.0] - 2026-12-05

V2 broadens GSVI from a cute-style plotting toolkit into scientific
visualization infrastructure without removing any existing preset, palette,
example or skill. Scientific QA and Visual QA are now separate systems with
separate reports and verdicts.

### Added

- **Scientific QA** (`gsvi.qa.scientific`, 42 check IDs): tabular shape,
  required columns, types, missingness, duplicates, constant columns, IQR
  outliers, time order and units; array finiteness, missingness, range and
  constancy; vector CRS, WGS84 lon/lat range, geometry validity and emptiness,
  expected CRS, planar-metric misuse and boundary provenance; raster CRS,
  nodata, orientation, resolution, grid regularity, missingness and values;
  vector–raster and grid–grid alignment; sample size, p-value, effect size,
  confidence-interval order, causal claims from observational designs,
  multiple comparisons, interpolation declarations, log-scale nonpositive
  values and colour-range coverage.
- **Visual QA** (`gsvi.qa.visual`, 18 check IDs): font-size and font-family
  variety, type hierarchy, legend occlusion, panel spacing, whitespace
  balance, canvas ratio, dominant colours, greyscale L* separation,
  deuteranopia ΔE76 separation, text contrast, ink balance and journal
  conformance (Nature / Science / AGU width, DPI and format).
- Split QA sidecars: `<stem>.scientific-qa.json` (only when scientific checks
  are supplied), `<stem>.visual-qa.json` (visual + output checks) and the
  historical combined `<stem>.qa.json`. `qa.aggregate_split()` and
  `qa.filter_category()` expose the split; the combined report keeps the worst
  verdict for backward compatibility.
- **Figure Plan** (`gsvi.plan`): a structured `FigurePlan` with goal, chart
  type, data mapping, statistics, axes, colours, typography, legend, panels,
  engine, output, QA, assumptions and open questions. `gsvi plan` emits JSON.
- **Four visual systems** (`design-presets/systems.yaml`): `cute`,
  `academic`, `nature-editorial` and `modern-data`, routed to the existing
  twelve presets without duplicating fonts or palettes. Unassigned presets are
  rejected instead of silently falling back.
- **Geographic data providers** (`gsvi.geodata`): vector reading for SHP,
  GeoJSON, GPKG, GeoParquet and FlatGeobuf with CRS reprojection, bbox
  clipping, invalid-geometry repair, empty-geometry handling, SHA-256
  provenance and issue reporting; raster reading for GeoTIFF/COG, VRT, NetCDF,
  GRIB, HDF5 and Zarr with CRS, transform, nodata, reprojection, clipping and
  resampling. `inspect_alignment` / `inspect_grid_alignment` check CRS,
  extent, shape, resolution and origin offsets.
- **Hydrography and infrastructure helpers** (`gsvi.geofeatures`): attribute
  classification, Strahler-order widths, order filtering, derived coastlines
  (explicitly labelled as non-official) and road-class widths/selection.
- **Data-source registry** (`data/data-sources.yaml`, `gsvi.datasources`):
  ten sources with access, formats, provenance fields, licence metadata and
  verification state. URL status is `NOT_RUN`; no automatic downloads.
- **GeoBoundary adapter** (`gsvi.geoboundary_adapter`): audited against
  GeoBoundary v0.6.0, optional import, network disabled by default, explicit
  zero/multiple candidate errors, provenance normalisation and fake-SDK tests.
  Real integration was verified against Bhutan ADM1 (20 features, EPSG:4326,
  SHA-256 match, native validate 14/14) with a reproducible
  `scripts/verify_geoboundary.py`. GSVI works without GeoBoundary installed;
  the SDK is not a dependency and is not on PyPI.
- **Climate workflows** (`gsvi.climate`): CF diagnostics for units,
  `standard_name`, time, latitude, longitude, level and missingness; time
  selection, monthly climatology, seasonal cycle, anomaly, linear trend with
  p-value, Hovmöller extraction, pressure-level selection and latitude-weighted
  spatial means.
- **Statistical chart expansion** (`gsvi.statcharts`): ECDF, ridgeline, strip
  plot, ROC, precision–recall, calibration, residual plot, Bland–Altman,
  bootstrap CI, forest plot, Kaplan–Meier, PCA biplot, parallel coordinates,
  correlation matrix and radar chart, with a machine-readable chart spec.
- **Gradient and terrain extras**: gradient heatmap, hexbin, KDE and contour;
  hypsometric curve with area–elevation integral.
- **Engine status chain** (`gsvi.engines`): registered → installed →
  executable → verified → applicable. `probe_render()` generates real
  artefacts for Matplotlib, Seaborn, Plotly, PyVista, Cartopy and GeoPandas;
  unsupported probes stay `NOT_RUN`. `select_engine()` ranks by task,
  language and availability.
- **CLI**: `gsvi plan`, `gsvi systems`, `gsvi sources` and
  `gsvi verify-engine`.
- **CI**: Windows added to the GitHub Actions matrix.
- **Documentation**: `ARCHITECTURE.md`, `SCIENTIFIC_QA.md`, `VISUAL_QA.md`,
  `DATA_SOURCES.md`, `GEOGRAPHIC_DATA.md`, `GEOBOUNDARY_INTEGRATION.md`,
  `ROADMAP.md` and `V2_UPGRADE_REPORT.md`.
- Fourteen new test files covering the new modules, QA split, plan, geodata,
  datasources, GeoBoundary adapter, climate, systems, engine status, CLI,
  statcharts, gradient extras, hypsometric curve and geofeatures.

### Changed

- `render.save_figure`, `save_image` and `save_pyvista` write split QA
  reports and record Python and dependency versions in `environment`.
- `render.save_figure` accepts `scientific_checks`, `scientific_context` and
  `journal`; scientific checks are never fabricated when not supplied.
- `presets.list_presets()` enumerates `design-presets/manifest.yaml` instead
  of scanning the directory, so ignored local YAML files cannot change the
  public preset count.
- `ENGINEERING_REPORT.md`, `DESIGN_SYSTEM.md`, `ENGINE_SELECTION.md`,
  `SKILL_INDEX.md`, `skills/rendering-qa/SKILL.md` and
  `skills/visual-director/SKILL.md` describe the split QA and Figure Plan.
- Version raised to 0.2.0.

### Fixed

- `inspect_dataframe` now uses pandas `is_numeric_dtype`, fixing a crash on
  pandas 3 `StringDtype`.
- Dominant-colour extraction no longer assumes the PIL quantised palette has
  at least `n_colors` entries.
- Image text-contrast checks use 1st/99th percentile luminance foreground and
  dominant background instead of averaging small dark text into the
  background; four real maps now report `CONDITIONAL_PASS` rather than a false
  contrast `FAIL`.
- Climate fixture and result assignment preserve the selected time subset
  instead of silently restoring the full time axis.

### Verification

- `pytest`: 240 passed, 1 skipped (pyarrow is installed, so the
  missing-dependency branch is not applicable; the GeoBoundary SDK test now
  passes).
- Full gate: `GATE_EXIT=0`; 34 QA sidecars (9 `PASS`, 25
  `CONDITIONAL_PASS`, 0 `FAIL`), 62 exported files within 1 mm of their
  declared canvas, 29 example and 5 template regression images `PASS`.
  The nine real-data examples were regenerated separately: all nine visual
  QA reports are `CONDITIONAL_PASS` with zero `FAIL`; their scientific QA is
  `NOT_RUN` because no scientific checks are supplied.
- Not verified: boundary officiality and legal compliance for the fetched
  Bhutan layer; real ERA5/CF files; Windows CI execution; automatic agent
  execution loop; dedicated examples for every
  visual system and new statistical chart.

[0.2.0]: https://github.com/Neiyako/GeoScience-Visual-Skills/releases/tag/v0.2.0

## [0.1.0] - 2026-12-05

First public release of the cute-style scientific visualization skills toolkit.
The default look is warm and playful, but the numbers, colour checks and
export gates stay strict; every figure in the README is generated from the code
in this repository.

### Added

- Cute-by-default visual language: Comic Sans MS + Xiaolai in every preset,
  plus the `comic` preset (cream paper `#fffaf0`, 2 pt strokes, dotted grid and
  the `gsvi-pastel` palette) for teaching, outreach and informal reports.
- Nine Claude Code skills: `visual-director`, `color-intelligence`,
  `typography`, `statistical-charts`, `scientific-cartography`,
  `terrain-relief`, `multidimensional-visualization`, `scientific-layout`
  and `rendering-qa`. Each has a `SKILL.md` and a one-level `references/`
  directory.
- Twelve executable design presets (`nature`, `science`, `agu`, `minimal`,
  `gradient`, `cartography`, `terrain`, `3d`, `comic`, `chinese-academic`,
  `editorial`, `journal-reference`) with `extends` deep merging and export
  adapters for Matplotlib rcParams, Plotly templates, ggplot2 themes, CSS
  variables and JSON tokens.
- Thirty-three semantic palettes with provenance in `palettes/catalog.yaml`,
  classified as sequential, diverging, qualitative, cyclic, terrain or
  density; previews under `palettes/preview/`.
- A 40-engine descriptive registry with capability, licence and installation
  metadata. `gsvi engines` probes availability at runtime and reports missing
  engines honestly.
- Twenty-eight deterministic synthetic examples across statistical,
  cartographic, terrain, multidimensional, excellent-panel and
  bad-practice suites, plus five starter templates (`statistical`,
  `geographic`, `terrain`, `2.5d`, `3d`) with committed outputs and QA
  sidecars.
- Nine real-data examples under `examples/real/`: East China temperature map,
  four-panel climate structure, GISTEMP global anomalies, Mauna Loa CO₂,
  2.5D terrain, hillshade/slope/aspect, PyVista 3D surface, and East China /
  global gradient-statistics panels. The cache is produced by
  `scripts/fetch_real_data.py`; provenance and licences live in
  `data/real/SOURCES.json`.
- Structural QA with five verdicts: `PASS`, `CONDITIONAL_PASS`, `FAIL`,
  `INSUFFICIENT_EVIDENCE` and `NOT_RUN`, covering text overflow, minimum font
  size, DPI, font embedding, export dimensions and image structure.
- PyVista offscreen rendering for 3D DEM, isosurface, volume and animation
  outputs. `save_pyvista` checks declared text sizes (< 4.5 pt fails, < 6 pt
  warns) and raster ink margins (0.5 / 1.5 mm).
- Full local gate `tests/run_all.sh`: pytest, every synthetic example, all five
  templates, QA sidecars, physical export-size checks and dHash + SSIM
  regression against `baselines/`.
- GitHub Actions CI: pytest runs on Ubuntu and macOS with Python 3.12; the
  Linux job installs Noto CJK fonts. The full local gate, including dHash +
  SSIM regression, stays local because its baselines depend on locally
  installed fonts.
- README real-data gallery with nine web-sized figures in `docs/images/`,
  generated from committed example outputs.
- MIT licence.

### Changed

- Metadata sidecars now store repository-relative script paths instead of
  machine-specific absolute paths.
- `README.md` and `SKILLS_INSTALL.md` use clone-and-cd instructions rather than
  a local absolute path.

### Fixed

- Visual-review fixes across the example suite: label placement, inset and
  info-box overlap, whitespace, palette monotonicity and 3D axis ticks.
- PyVista exports record `figure_mm` and `files_mm` in `.meta.json`, so 3D PNGs
  participate in the export-size gate like Matplotlib output.

### Removed

- Internal research artefacts (LaTeX build products, unpublished plates and a
  venue-specific preset) are not part of the public repository.

### Verification

- `pytest`: 138 passed.
- Full gate: 35 QA sidecars (34 `PASS`, 1 `CONDITIONAL_PASS`), 62 exported
  files within 1 mm of their declared canvas, 29 example and 5 template
  regression images `PASS`.

[0.1.0]: https://github.com/Neiyako/GeoScience-Visual-Skills/releases/tag/v0.1.0
